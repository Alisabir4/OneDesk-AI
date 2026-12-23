import unittest
from datetime import date, timedelta
from unittest.mock import patch
import httpx
from onedesk.sources import retrieve
from onedesk.workflows import compare_role, deadline_candidates, draft

class WorkflowTests(unittest.TestCase):
    def test_deadlines_and_drafts(self):
        future = (date.today() + timedelta(days=10)).isoformat()
        self.assertEqual(deadline_candidates(f"Deadline: {future}. Closing date: 2000-01-01"), [future])
        self.assertIn("Example role", draft("Cover Letter Generation", "Example role", "Project experience"))
        shared, missing = compare_role("Python projects", "Python research")
        self.assertIn("python", shared)
        self.assertIn("research", missing)

    def test_retrieved_page_timestamp(self):
        response = httpx.Response(200, text="<html><nav>Menu</nav><main>Application details</main></html>",
                                  request=httpx.Request("GET", "https://example.test"))
        with patch("onedesk.sources.httpx.get", return_value=response):
            result = retrieve({"url": "https://example.test"})
        self.assertIn("Application details", result["text"])
        self.assertNotIn("Menu", result["text"])
        self.assertTrue(result["checked"])

if __name__ == "__main__":
    unittest.main()
