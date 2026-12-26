import unittest
from unittest.mock import patch

import httpx

from onedesk import discovery as d


class DiscoveryTests(unittest.TestCase):
    def tearDown(self):
        d._search.cache_clear()
        d.resolve_city.cache_clear()

    def test_scenarios_and_followup(self):
        cases = [
            ("I live in Wazirabad. Find a German language institute in my city.", "german", "Wazirabad"),
            ("I am from Lahore. Recommend a good IELTS centre.", "ielts", "Lahore"),
            ("Find a dermatologist in Wazirabad.", "dermatology", "Wazirabad"),
            ("Find a government hospital in Lahore.", "government_hospital", "Lahore"),
            ("Mujhe apne city mein English language course karna hai.", "english", "Lahore"),
            ("Ich suche eine Sprachschule in Lahore.", "language_school", "Lahore"),
            ("Je cherche un centre IELTS à Lahore.", "ielts", "Lahore"),
        ]
        for question, kind, city in cases:
            with self.subTest(question=question):
                result = d.extract_intent(question, "Pakistan", "Lahore")
                self.assertEqual((result["kind"], result["city"]), (kind, city))
        previous = d.extract_intent(cases[0][0], "Pakistan", "Lahore")
        follow = d.extract_intent("Find more nearby", "Pakistan", "Lahore", previous=previous)
        self.assertEqual((follow["kind"], follow["city"]), ("german", "Wazirabad"))
        next_service = d.extract_intent("Find a hospital", "Pakistan", "Lahore", previous=previous)
        self.assertEqual(next_service["city"], "Wazirabad")
        context = d.conversation_context([{"question": "I live in Wazirabad."}])
        self.assertEqual(d.extract_intent("Find a dermatologist", "Pakistan", "Lahore",
                                          previous=context)["city"], "Wazirabad")
        context = d.conversation_context([{"discovery": {"intent": previous}},
                                          {"question": "I live in Lahore."}])
        self.assertEqual(context["city"], "Lahore")

    def test_real_record_fields_are_preserved_and_false_matches_excluded(self):
        city = [{"type": "node", "id": 1, "lat": 31.5, "lon": 74.3,
                 "tags": {"name": "Lahore", "place": "city"}}]
        records = [
            {"type": "node", "id": 2, "lat": 31.51, "lon": 74.31,
             "tags": {"name": "English Academy", "amenity": "language_school",
                      "addr:street": "Test Street", "website": "https://example.org"}},
            {"type": "node", "id": 3, "lat": 31.52, "lon": 74.32,
             "tags": {"name": "English Tea House", "amenity": "cafe"}},
        ]
        with patch.object(d, "_query", side_effect=[city, records]) as query:
            result = d.search_providers(d.extract_intent("Find English language classes in Lahore", "Pakistan"))
        self.assertEqual(query.call_count, 2)
        self.assertEqual([p["name"] for p in result], ["English Academy"])
        self.assertEqual(result[0]["address"], "Test Street")
        self.assertEqual(result[0]["source"], "https://www.openstreetmap.org/node/2")
        self.assertEqual(result[0]["phone"], "")

    def test_missing_data_and_error_are_not_invented(self):
        self.assertFalse(d._match("government_hospital", {"name": "Private Hospital"}))
        self.assertFalse(d._match("dermatology", {"name": "General Clinic"}))
        self.assertFalse(d._match("ielts", {"name": "IELTS Cafe", "amenity": "cafe"}))
        self.assertEqual(d._safe_url("javascript:alert(1)"), "")
        with patch.object(d.httpx, "post", side_effect=httpx.ConnectError("offline")):
            with self.assertRaises(d.DiscoveryError):
                d._query("test")

    def test_named_city_in_french_overrides_saved_city(self):
        intent = d.extract_intent("Je cherche un centre IELTS à Bordeaux.", "France", "Paris")
        self.assertEqual(intent["city"], "Bordeaux")

    def test_local_search_translations_cover_every_option(self):
        from onedesk.discovery_translations import discovery_translations
        from onedesk.discovery_ui import SERVICE_TYPES
        from onedesk.i18n import LANGUAGES
        translations = discovery_translations()
        self.assertEqual(set(translations), set(LANGUAGES) - {"English"})
        for entries in translations.values():
            self.assertTrue(all(label in entries for label in SERVICE_TYPES))

    def test_places_response_and_failure(self):
        from onedesk.places import search_places
        response = httpx.Response(200, json={"places": [{
            "id": "example-id", "displayName": {"text": "Example IELTS Centre"},
            "formattedAddress": "Example Street, Lahore", "googleMapsUri": "https://maps.google.com/example",
            "rating": 4.2, "userRatingCount": 12, "websiteUri": "https://example.org"
        }]}, request=httpx.Request("POST", "https://places.googleapis.com/v1/places:searchText"))
        intent = {"kind": "ielts", "city": "Lahore", "country": "Pakistan"}
        with patch("onedesk.places.setting", return_value="test-only"), patch("onedesk.places.httpx.post", return_value=response) as post:
            results = search_places(intent)
        self.assertEqual(results[0]["rating"], 4.2)
        self.assertEqual(results[0]["review_count"], 12)
        self.assertIn("IELTS", post.call_args.kwargs["json"]["textQuery"])
        with patch("onedesk.places.setting", return_value="test-only"), patch("onedesk.places.httpx.post", side_effect=httpx.ConnectError("offline")):
            with self.assertRaises(d.DiscoveryError):
                search_places(intent)

    def test_places_are_not_written_to_workspace(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
from onedesk.discovery_ui import remember_discovery, restore_discovery
result = {"provider": "google", "intent": {"city": "Lahore"}, "providers": [{"name": "Private test listing"}]}
stored = remember_discovery(result)
assert "providers" not in stored
assert restore_discovery(stored) == result
""", default_timeout=45).run()
        self.assertFalse(app.exception)

    def test_places_cards_render_without_non_google_map(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
from onedesk.discovery_ui import show_discovery
p = {"id": "place-1", "name": "Example listing", "address": "Example Street",
     "phone": "", "website": "", "booking": "", "services": "hospital",
     "source": "https://maps.google.com/example", "directions": "https://maps.google.com/example",
     "rating": 4.2, "review_count": 12, "attributions": []}
show_discovery({"provider": "google", "intent": {"city": "Lahore", "country": "Pakistan"},
                "providers": [p], "reasons": {}}, "test")
""", default_timeout=45).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.subheader[0].value, "Example listing")

    def test_explanation_cannot_change_facts(self):
        provider = {"id": "node/1", "name": "Mapped Clinic", "distance_km": 1,
                    "website": "", "phone": ""}
        response = httpx.Response(200, json={"choices": [{"message": {"content":
            '{"reasons":{"node/1":["website_listed","mapped_location","invented"]}}'}}]},
            request=httpx.Request("POST", "https://example.test"))
        with patch("onedesk.config.setting", return_value="test-only"), patch.object(d.httpx, "post", return_value=response):
            reasons = d.explain_providers({"kind": "clinic"}, [provider], "English")
        self.assertEqual(reasons, {"node/1": ["mapped_location"]})
        self.assertEqual(provider["name"], "Mapped Clinic")

    def test_result_cards_and_map_render(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
from onedesk.discovery_ui import show_discovery
providers = [{"id": "node/" + str(i), "name": "Mapped test " + str(i),
              "address": "", "phone": "", "website": "", "booking": "",
              "source": "https://www.openstreetmap.org/node/" + str(i),
              "directions": "https://www.openstreetmap.org/", "services": "",
              "lat": 31.5 + i / 100, "lon": 74.3, "distance_km": i}
             for i in range(1, 4)]
show_discovery({"intent": {"city": "Lahore", "country": "Pakistan"},
                "providers": providers, "reasons": {}}, "test")
""", default_timeout=45).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.subheader), 3)
