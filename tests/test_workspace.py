import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import patch
import httpx
from onedesk.storage import Workspace, WorkspaceConflict, WorkspaceWriteError
from onedesk.ai import summarize, summarize_with_status

class WorkspaceTests(unittest.TestCase):
    def test_unverified_time_period_uses_catalog(self):
        response = httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"message": "Your passport must be valid for 6 months."})}}]},
            request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", return_value=response):
            message, mode, detail = summarize_with_status("What documents?", {"message": "Catalog answer", "guide": {}}, "English")
        self.assertEqual((message, mode), ("Catalog answer", "Catalog fallback"))
        self.assertIn("unverified", detail)

    def test_ai_receives_question_context_and_uses_one_request(self):
        result = {"message": "Catalog answer", "focus": "documents", "country": "Canada",
                  "region": "Ontario", "city": "Toronto", "guide": {"service": "Student Visas"}}
        response = httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"message": "Review the checklist. https://invented.example/"})}}]},
            request=httpx.Request("POST", "https://example.test"))
        history = [{"question": "Earlier question", "answer": "Earlier answer"}]
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", return_value=response) as post:
            message, mode, _ = summarize_with_status("What documents?", result, "English", history=history)
        self.assertEqual(mode, "Groq summary")
        self.assertNotIn("invented.example", message)
        post.assert_called_once()
        payload = json.loads(post.call_args.kwargs["json"]["messages"][1]["content"])
        self.assertEqual(payload["jurisdiction"]["city"], "Toronto")
        self.assertEqual(payload["recent_context"], history)

    def test_unverified_fees_do_not_trigger_an_ai_request(self):
        result = {"message": "Please confirm the latest information.", "focus": "fees", "guide": {}}
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post") as post:
            self.assertEqual(summarize_with_status("How much?", result, "English")[1], "Catalog guidance")
            post.assert_not_called()

    def test_concurrent_changes_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Workspace(Path(tmp) / "workspace.sqlite3", database_url="")
            first, stale = workspace.load(), workspace.load()
            first["saved"].append("first")
            workspace.save(first)
            stale["saved"].append("stale")
            with self.assertRaises(WorkspaceConflict):
                workspace.save(stale)
            newer, stale = workspace.load(), workspace.load()
            newer["saved"].append("newer")
            workspace.save(newer)
            with self.assertRaises(WorkspaceConflict):
                workspace.save(stale)
            self.assertEqual(workspace.load()["saved"], ["first", "newer"])

    def test_write_failure_preserves_stored_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Workspace(Path(tmp) / "workspace.sqlite3", database_url="")
            state = workspace.load()
            state["saved"].append("original")
            workspace.save(state)
            state["saved"].append("unsaved")
            with patch.object(workspace, "connection", side_effect=OSError("unavailable")):
                with self.assertRaises(WorkspaceWriteError):
                    workspace.save(state)
            self.assertEqual(workspace.load()["saved"], ["original"])

    def test_ai_failure_details(self):
        result = {"message": "Catalog answer", "guide": {"service": "Passport"}}
        with patch("onedesk.ai.setting", return_value=""):
            self.assertEqual(summarize_with_status("passport", result, "English"),
                             ("Catalog answer", "Catalog guidance", ""))
        response = httpx.Response(429, request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", return_value=response):
            self.assertIn("busy", summarize_with_status("passport", result, "English")[2])
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", side_effect=httpx.ConnectError("offline")):
            self.assertIn("reached", summarize_with_status("passport", result, "English")[2])
        invalid = httpx.Response(200, json={"choices": []}, request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", return_value=invalid):
            self.assertIn("unusable", summarize_with_status("passport", result, "English")[2])

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "workspace.sqlite3"
            workspace = Workspace(path, database_url="")
            state = workspace.load()
            state["reminders"].append({"id": "test", "title": "Review", "due": "2027-01-01", "completed": False})
            state["saved"].append("service-001")
            state["applications"].append({"id": "app", "status": "Under Review"})
            workspace.save(state)
            loaded = Workspace(path, database_url="").load()
            self.assertEqual(loaded["reminders"][0]["title"], "Review")
            self.assertEqual(loaded["saved"], ["service-001"])
            self.assertEqual(loaded["applications"][0]["status"], "Under Review")

    def test_ai_fallbacks(self):
        result = {"message": "Catalog answer", "guide": {"service": "Passport"}}
        with patch("onedesk.ai.setting", return_value=""):
            self.assertEqual(summarize("passport", result, "English")[1], "Catalog guidance")
        with patch("onedesk.ai.setting", return_value="example"), patch("onedesk.ai.httpx.post", side_effect=httpx.ConnectError("offline")):
            self.assertEqual(summarize("passport", result, "English")[1], "Catalog fallback")
        response = httpx.Response(429, request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="example"), patch("onedesk.ai.httpx.post", return_value=response):
            self.assertEqual(summarize("passport", result, "English")[1], "Catalog fallback")
        unauthorized = httpx.Response(401, request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="example"), patch("onedesk.ai.httpx.post", return_value=unauthorized):
            self.assertEqual(summarize("passport", result, "English")[1], "Catalog fallback")
        invalid = httpx.Response(200, json={"choices": []}, request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="example"), patch("onedesk.ai.httpx.post", return_value=invalid):
            self.assertEqual(summarize("passport", result, "English")[1], "Catalog fallback")

if __name__ == "__main__":
    unittest.main()
