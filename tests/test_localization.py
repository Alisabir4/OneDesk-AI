import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from onedesk.i18n import LANGUAGES, direction, set_language, tr, valid_language
from onedesk.storage import Workspace

APP = str(Path(__file__).resolve().parents[1] / "app.py")


class LocalizationTests(unittest.TestCase):
    def tearDown(self):
        set_language("English")
        st.cache_resource.clear()

    def test_language_list_and_direction(self):
        self.assertEqual(len(LANGUAGES), 12)
        for language in LANGUAGES:
            self.assertEqual(direction(language), "rtl" if language in ("Urdu", "Arabic") else "ltr")
            self.assertEqual(valid_language(language), language)
            if language != "English":
                self.assertNotEqual(tr("Settings", language), "Settings")
                self.assertNotEqual(tr("Visa & Immigration", language), "Visa & Immigration")
        self.assertEqual(tr("Untranslated text", "German"), "Untranslated text")
        self.assertEqual(valid_language("unknown"), "English")

    def test_selectors_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "workspace.sqlite3")
            env = {"ONEDESK_DATA_PATH": path, "DATABASE_URL": "", "GROQ_API_KEY": ""}
            with patch.dict(os.environ, env):
                st.cache_resource.clear()
                app = AppTest.from_file(APP, default_timeout=45).run()
                self.assertFalse(app.exception)
                language = next(x for x in app.selectbox if x.label == "Language")
                self.assertEqual(len(language.options), 12)
                language.set_value("German").run()
                self.assertFalse(app.exception)
                self.assertEqual(Workspace(path, database_url="").load()["preferences"]["language"], "German")
                app.sidebar.radio[0].set_value("Settings").run()
                setting = next(x for x in app.selectbox if x.key == "settings_language")
                self.assertEqual(setting.label, "Sprache")
                self.assertEqual(len(setting.options), 12)
                setting.set_value("French")
                next(x for x in app.button if x.label == "Einstellungen speichern").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(Workspace(path, database_url="").load()["preferences"]["language"], "French")
                st.cache_resource.clear()
                refreshed = AppTest.from_file(APP, default_timeout=45).run()
                self.assertFalse(refreshed.exception)
                self.assertEqual(next(x for x in refreshed.selectbox if x.label == "Langue").value, "French")

    def test_header_uses_native_language_selector(self):
        from onedesk.visuals import nav_header
        with patch("onedesk.visuals.st.html") as render:
            nav_header("Dashboard", "English")
        markup = render.call_args.args[0]
        self.assertNotIn('class="od-language"', markup)
        with tempfile.TemporaryDirectory() as tmp:
            env = {"ONEDESK_DATA_PATH": str(Path(tmp) / "workspace.sqlite3"),
                   "DATABASE_URL": "", "GROQ_API_KEY": ""}
            with patch.dict(os.environ, env):
                st.cache_resource.clear()
                app = AppTest.from_file(APP, default_timeout=45).run()
                header = next(x for x in app.selectbox if x.key == "header_language")
                self.assertEqual(len(header.options), len(LANGUAGES))
                header.set_value("Urdu").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["language"], "Urdu")
                self.assertTrue(any("ہمہ گیر" in x.value for x in app.markdown))
                self.assertIn("ڈیش بورڈ", app.sidebar.radio[0].options[0])
                self.assertEqual(Workspace(Path(tmp) / "workspace.sqlite3", database_url="").load()["preferences"]["language"], "Urdu")

    def test_header_language_action_and_rtl_style(self):
        from onedesk.i18n import apply_direction
        for language in ("Arabic", "Urdu", "German"):
            with patch("onedesk.i18n._st.html") as render:
                apply_direction(language)
            if language in ("Arabic", "Urdu"):
                self.assertIn("direction: rtl", render.call_args.args[0])
            else:
                render.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp:
            env = {"ONEDESK_DATA_PATH": str(Path(tmp) / "workspace.sqlite3"),
                   "DATABASE_URL": "", "GROQ_API_KEY": ""}
            with patch.dict(os.environ, env):
                st.cache_resource.clear()
                app = AppTest.from_file(APP, default_timeout=45)
                app.query_params["lang"] = "Arabic"
                app.run()
                self.assertFalse(app.exception)
                self.assertNotIn("lang", app.query_params)
                self.assertEqual(app.session_state["language"], "Arabic")
                app.sidebar.radio[0].set_value("Settings").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["language"], "Arabic")

    def test_all_languages_render_navigation_and_service_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"ONEDESK_DATA_PATH": str(Path(tmp) / "workspace.sqlite3"),
                   "DATABASE_URL": "", "GROQ_API_KEY": ""}
            with patch.dict(os.environ, env):
                st.cache_resource.clear()
                app = AppTest.from_file(APP, default_timeout=45).run()
                app.sidebar.radio[0].set_value("Explore Services").run()
                current = "English"
                for language in LANGUAGES:
                    selector = next(x for x in app.selectbox if x.label == tr("Language", current))
                    selector.set_value(language).run()
                    self.assertFalse(app.exception, language)
                    self.assertIn(tr("Explore Services", language), app.sidebar.radio[0].options[2])
                    self.assertTrue(any(x.label == tr("Service guide", language) for x in app.selectbox))
                    self.assertEqual(app.session_state["language"], language)
                    current = language

    def test_ai_normalization_uses_selected_language(self):
        import json
        import httpx
        from onedesk.ai import interpret_question, summarize_with_status
        response = httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"question": "How can I apply for a student visa?"})}}]},
            request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", return_value=response) as post:
            self.assertIn("student visa", interpret_question("Wie beantrage ich ein Studentenvisum?", "German"))
            payload = json.loads(post.call_args.kwargs["json"]["messages"][1]["content"])
            self.assertEqual(payload["language"], "German")
        answer = httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"message": "Préparez votre dossier."})}}]},
            request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post", return_value=answer) as post:
            message, mode, _ = summarize_with_status("Quels documents ?", {"message": "Fallback", "guide": {}}, "French")
            self.assertEqual(mode, "Groq summary")
            self.assertEqual(message, "Préparez votre dossier.")
            self.assertEqual(__import__("json").loads(post.call_args.kwargs["json"]["messages"][1]["content"])["language"], "French")

    def test_assistant_language_and_followup_for_every_language(self):
        import json
        import httpx
        from onedesk.ai import interpret_question, summarize_with_status
        from onedesk.assistant import respond

        def completion(data):
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(data)}}]},
                                  request=httpx.Request("POST", "https://example.test"))

        for language in LANGUAGES:
            with self.subTest(language=language):
                replies = [completion({"message": "Localized response"})]
                if language != "English":
                    replies.insert(0, completion({"question": "How can I apply for a student visa?"}))
                with patch("onedesk.ai.setting", return_value="test-only"), patch("onedesk.ai.httpx.post",
                        side_effect=replies) as post:
                    question = interpret_question("How can I apply for a student visa?", language)
                    first = respond(question, "Pakistan", language=language, detect_language=False)
                    history = [{"question": "Earlier question", "answer": "Earlier answer"}]
                    _, mode, _ = summarize_with_status("A follow-up", first, language, history=history)
                    payload = json.loads(post.call_args.kwargs["json"]["messages"][1]["content"])
                    self.assertEqual(mode, "Groq summary")
                    self.assertEqual(payload["language"], language)
                    self.assertEqual(payload["recent_context"], history)
                    self.assertEqual(first["country"], "Pakistan")
