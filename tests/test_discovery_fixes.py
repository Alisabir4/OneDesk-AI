import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from onedesk import discovery as d
from onedesk.discovery_ui import mapped_points, selection_key, telephone_target
from onedesk.discovery_messages import KEYS, discovery_messages
from onedesk.i18n import LANGUAGES, direction, tr
from onedesk.search import merge_results

APP = str(Path(__file__).resolve().parents[1] / "app.py")


class DiscoveryFixTests(unittest.TestCase):
    def test_selection_changes_with_result_identity(self):
        a = [{"id": "a", "name": "First"}, {"id": "b", "name": "Second"}]
        b = [{"id": "c", "name": "Third"}, {"id": "d", "name": "Fourth"}]
        self.assertEqual(selection_key("chat", {"city": "A"}, a),
                         selection_key("chat", {"city": "A"}, a))
        self.assertNotEqual(selection_key("chat", {"city": "A"}, a),
                            selection_key("chat", {"city": "A"}, b))
        app = AppTest.from_string("""
import streamlit as st
from onedesk.discovery_ui import selection_key
st.session_state.setdefault("batch", 0)
if st.button("Next search"):
    st.session_state.batch += 1
items = [{"id": str(st.session_state.batch) + str(i), "name": str(i)} for i in range(2)]
st.selectbox("Provider", [0, 1], key=selection_key("chat", {"city": "Lahore"}, items))
""").run()
        app.selectbox[0].set_value(1).run()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox[0].value, 0)

    def test_navigation_survives_language_switches(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "ONEDESK_DATA_PATH": str(Path(tmp) / "workspace.sqlite3"),
            "DATABASE_URL": "", "GROQ_API_KEY": ""
        }):
            st.cache_resource.clear()
            app = AppTest.from_file(APP, default_timeout=45).run()
            next(x for x in app.selectbox if x.key == "country").set_value("Pakistan").run()
            next(x for x in app.selectbox if x.key == "region").set_value("Punjab").run()
            next(x for x in app.selectbox if x.key == "city").set_value("Lahore").run()
            for page, language in zip(("Find Nearby", "AI Assistant", "Explore Services", "Settings"),
                                      ("German", "French", "Urdu", "Arabic")):
                app.sidebar.radio[0].set_value(page).run()
                header = next(x for x in app.selectbox if x.key == "header_language")
                header.set_value(language).run()
                self.assertFalse(app.exception, page)
                self.assertEqual(app.session_state["nav"], page)
                self.assertEqual(app.session_state["language"], language)
                self.assertEqual(tuple(app.session_state[k] for k in ("country", "region", "city")),
                                 ("Pakistan", "Punjab", "Lahore"))
            st.cache_resource.clear()

    def test_all_discovery_messages_localized(self):
        messages = discovery_messages()
        self.assertEqual(set(messages), set(LANGUAGES) - {"English"})
        for language in messages:
            for key in KEYS:
                self.assertTrue(messages[language].get(key), (language, key))
        for language in LANGUAGES:
            self.assertEqual(direction(language), "rtl" if language in ("Urdu", "Arabic") else "ltr")

    def test_doctor_and_government_relevance(self):
        self.assertTrue(d._match("doctor", {"name": "Dr A Khan", "healthcare": "doctor"}))
        self.assertFalse(d._match("doctor", {"name": "City Hospital", "amenity": "hospital"}))
        self.assertFalse(d._match("doctor", {"name": "City Clinic", "amenity": "clinic"}))
        self.assertTrue(d._match("government", {"name": "District Secretariat", "office": "government"}))
        self.assertFalse(d._match("government", {"name": "Public Hospital", "office": "government"}))
        self.assertFalse(d._match("government", {"name": "Government University", "office": "government"}))
        self.assertFalse(d._match("dermatology", {"name": "General Clinic"}))

    def test_map_coordinates_and_directory_merge(self):
        directory = {"id": "d", "name": "Academy", "address": "12 Main Road",
                     "source": "https://example.org/d", "source_type": "directory"}
        mapped = {"id": "m", "name": "Academy", "address": "12 Main Road",
                  "source": "https://example.org/m", "source_type": "osm", "lat": 31.5, "lon": 74.3}
        result = merge_results([[directory], [mapped]], "Lahore")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["coordinate_source"], mapped["source"])
        self.assertEqual(len(mapped_points(result)), 1)
        self.assertEqual(mapped_points([{"lat": 91, "lon": 1}, {"lat": None, "lon": 2},
                                        {"source_type": "directory", "lat": 31, "lon": 74},
                                        {"source_type": "google", "lat": 31, "lon": 74}]), [])

    def test_phone_links(self):
        self.assertEqual(telephone_target("+92 42 123-4567"), "tel:+92421234567")
        self.assertEqual(telephone_target("not listed"), "")

    def test_card_links_and_phone_render(self):
        app = AppTest.from_string("""
from onedesk.discovery_ui import show_discovery
p = {"id": "directory:1", "name": "Example", "address": "Main Road",
     "source_type": "directory", "source_name": "Directory", "phone": "+92 42 1234567",
     "website": "https://example.org/", "booking": "", "services": "",
     "source": "https://example.org/listing", "directions": "https://example.org/directions"}
show_discovery({"intent": {"city": "Lahore"}, "providers": [p]}, "test")
""").run()
        self.assertFalse(app.exception)
        urls = {x.proto.url for x in app.get("link_button")}
        self.assertEqual(urls, {"https://example.org/", "https://example.org/listing",
                                "https://example.org/directions"})
        self.assertTrue(any("tel:+92421234567" in x.value for x in app.markdown))

    def test_nearby_recovery_preserves_requested_city(self):
        intent = {"kind": "doctor", "city": "Wazirabad", "country": "Pakistan", "radius": 30000}
        with patch("onedesk.search.nearby_city", return_value="Gujranwala"), patch(
            "onedesk.discovery_ui.run_discovery",
            side_effect=lambda i, *args: {"intent": i, "providers": [], "provider": "combined"}
        ) as search:
            app = AppTest.from_string("""
from onedesk.discovery_ui import nearby_page
nearby_page(None, {}, {"city": "", "country": "Pakistan", "language": "English"})
""").run()
            app.session_state["nearby_result"] = {"intent": intent, "providers": [], "provider": "combined"}
            app.run()
            next(b for b in app.button if b.key == "nearby_page_city").click().run()
            self.assertFalse(app.exception)
            expanded = search.call_args.args[0]
            self.assertEqual((expanded["city"], expanded["requested_city"]), ("Gujranwala", "Wazirabad"))
            self.assertEqual(d.conversation_context([{"discovery": {"intent": expanded}}])["city"], "Wazirabad")

    def test_empty_nearby_search_labels_both_cities(self):
        app = AppTest.from_string("""
from onedesk.discovery_ui import show_discovery
show_discovery({"intent": {"city": "Gujranwala", "requested_city": "Wazirabad"},
                "providers": []}, "test")
""").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Gujranwala" in x.value and "Wazirabad" in x.value for x in app.caption))

    def test_radius_recovery_runs_search(self):
        intent = {"kind": "doctor", "city": "Lahore", "country": "Pakistan", "radius": 30000}
        with patch("onedesk.discovery_ui.run_discovery",
                   side_effect=lambda i, *args: {"intent": i, "providers": [], "provider": "combined"}) as search:
            app = AppTest.from_string("""
from onedesk.discovery_ui import nearby_page
nearby_page(None, {}, {"city": "", "country": "Pakistan", "language": "English"})
""").run()
            app.session_state["nearby_result"] = {"intent": intent, "providers": [], "provider": "combined"}
            app.run()
            next(b for b in app.button if b.key == "nearby_page_radius").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(search.call_args.args[0]["radius"], 50000)
