import os
import tempfile
import unittest
import streamlit as st
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from onedesk.catalog import CATEGORIES
from onedesk.catalog import CATALOG
from onedesk.ui import NAV

class StreamlitTests(unittest.TestCase):
    def setUp(self):
        st.cache_resource.clear()

    def tearDown(self):
        st.cache_resource.clear()

    def test_workspace_fallback(self):
        from onedesk.storage import Workspace
        with tempfile.TemporaryDirectory() as tmp:
            def workspace_factory(**kwargs):
                if kwargs.get("database_url") == "":
                    return Workspace(Path(tmp) / "local.sqlite3", database_url="")
                raise OSError("Workspace unavailable")

            with patch("onedesk.storage.Workspace", side_effect=workspace_factory):
                app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45).run()
                self.assertFalse(app.exception)
                self.assertTrue(any("separate local SQLite" in x.value for x in app.warning))
                self.assertTrue((Path(tmp) / "local.sqlite3").exists())

    def test_manual_workspace_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ONEDESK_DATA_PATH": str(Path(tmp) / "test.sqlite3"),
                                        "DATABASE_URL": "", "GROQ_API_KEY": ""}):
                app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45).run()
                app.sidebar.radio[0].set_value("My Applications").run()
                next(x for x in app.text_input if x.label == "Service name").set_value("Sample passport")
                next(x for x in app.button if x.label == "Save application").click().run()
                self.assertFalse(app.exception)
                app.sidebar.radio[0].set_value("Reminders & Deadlines").run()
                next(x for x in app.text_input if x.label == "Title").set_value("Review sample")
                next(x for x in app.button if x.label == "Save reminder").click().run()
                self.assertFalse(app.exception)
                from onedesk.storage import Workspace
                state = Workspace(Path(tmp) / "test.sqlite3", database_url="").load()
                self.assertEqual(state["applications"][0]["service"], "Sample passport")
                self.assertEqual(state["reminders"][0]["title"], "Review sample")

    def test_each_service_is_selectable(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ONEDESK_DATA_PATH": str(Path(tmp) / "test.sqlite3"),
                                        "DATABASE_URL": "", "GROQ_API_KEY": ""}):
                app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45).run()
                app.sidebar.radio[0].set_value("Explore Services").run()
                for service in CATALOG:
                    selector = next(x for x in app.selectbox if x.label == "Service guide")
                    selector.set_value(service.id).run()
                    self.assertFalse(app.exception, service.name)
                    self.assertIn(service.name, [x.value for x in app.subheader])

    def test_navigation_and_category_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ONEDESK_DATA_PATH": str(Path(tmp) / "test.sqlite3"),
                                        "DATABASE_URL": "", "GROQ_API_KEY": ""}):
                app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45).run()
                self.assertFalse(app.exception)
                for page in NAV[1:]:
                    app.sidebar.radio[0].set_value(page).run()
                    self.assertFalse(app.exception, page)
                app.sidebar.radio[0].set_value("Explore Services").run()
                for category, (icon, description) in CATEGORIES.items():
                    selector = next(x for x in app.selectbox if x.label == "Category")
                    selector.set_value(category).run()
                    self.assertFalse(app.exception, category)
                    guides = next(x for x in app.selectbox if x.label == "Service guide")
                    self.assertGreater(len(guides.options), 0)

if __name__ == "__main__":
    unittest.main()
