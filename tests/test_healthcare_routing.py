import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from streamlit.testing.v1 import AppTest

from onedesk import discovery as d
from onedesk.healthcare import needs_booking_clarification, needs_provider_clarification

EXACT = ("I want to book an appointment with a dermatologist. Please tell me a professional "
         "and experienced dermatologist in Wazirabad.")


class HealthcareRoutingTests(unittest.TestCase):
    def test_dermatology_variants_route_before_catalog(self):
        questions = [
            EXACT, "Find a dermatologist in Wazirabad.", "Find a skin specialist in Wazirabad.",
            "Mujhe Wazirabad mein skin specialist chahiye.",
            "Wazirabad mein acha dermatologist batao.",
            "وزیرآباد میں جلد کے ڈاکٹر سے ملاقات چاہیے",
            "مجھے وزیرآباد میں ماہر جلد چاہیے",
        ]
        for question in questions:
            with self.subTest(question=question):
                intent = d.extract_intent(question, "Pakistan")
                self.assertEqual((intent["category"], intent["kind"], intent["provider_type"], intent["city"]),
                                 ("healthcare", "dermatology", "Dermatologist", "Wazirabad"))
                self.assertEqual(intent["route"], "LOCAL_SERVICE_DISCOVERY")
        booking = d.extract_intent("I want to book an appointment with a skin doctor.", "Pakistan", "Lahore")
        self.assertTrue(booking["booking_requested"])
        self.assertEqual(booking["kind"], "dermatology")

    def test_specialties_and_followup(self):
        cases = {"cardiologist": "cardiology", "dentist": "dentist", "gynecologist": "gynecology",
                 "pediatrician": "pediatrics", "eye specialist": "ophthalmology",
                 "ENT specialist": "ent", "general physician": "general_physician",
                 "hospital": "hospital", "clinic": "clinic", "medical specialist": "specialist"}
        for name, kind in cases.items():
            with self.subTest(name=name):
                self.assertEqual(d.extract_intent("Find a " + name + " in Lahore", "Pakistan")["kind"], kind)
        previous = d.extract_intent(EXACT, "Pakistan")
        for question in ("How can I book an appointment?", "How can I book with one of them?"):
            if question.startswith("How can I book with"):
                question = "What about booking with them?"
            result = d.extract_intent(question, "Pakistan", previous=previous)
            self.assertEqual((result["kind"], result["city"]), ("dermatology", "Wazirabad"))
        self.assertTrue(needs_booking_clarification("I want to book an appointment"))
        self.assertFalse(needs_booking_clarification("Book a visa appointment"))
        self.assertTrue(needs_provider_clarification("Find a local service provider"))

    def test_missing_location_then_city(self):
        intent = d.extract_intent("I want to book an appointment with a skin doctor.", "Pakistan")
        self.assertEqual(intent["city"], "")
        follow = d.extract_intent("Wazirabad", "Pakistan", previous=intent)
        self.assertEqual((follow["kind"], follow["city"]), ("dermatology", "Wazirabad"))

    def test_specialty_requires_source_evidence(self):
        self.assertTrue(d._match("dermatology", {"name": "Example Clinic", "healthcare:specialty": "dermatology"}))
        self.assertFalse(d._match("dermatology", {"name": "General Hospital"}))
        self.assertFalse(d._match("cardiology", {"name": "General Clinic"}))
        self.assertFalse(d._match("specialist", {"name": "Car Specialist"}))
        self.assertFalse(d._match("dermatology", {"name": "Dermatology Training Academy"}))
        self.assertTrue(d._match("specialist", {"name": "Medical Specialist Clinic", "healthcare": "clinic"}))

    def test_chat_routes_to_cards_and_no_catalog_guide(self):
        # Synthetic results exercise rendering only. Live sources are tested separately.
        provider = {"id": "node/fixture", "name": "Example Skin Clinic", "address": "Example Road",
                    "phone": "+92 42 1234567", "website": "", "booking": "https://example.org/book",
                    "source": "https://example.org/source", "directions": "https://example.org/directions",
                    "source_type": "osm", "services": "dermatology"}
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "workspace.sqlite3")
            script = f"""
from onedesk.pages import chat
from onedesk.storage import Workspace
w = Workspace({path!r}, database_url="")
chat(w, w.load(), {{"country":"Pakistan","city":"","region":"","language":"English"}})
"""
            with patch("onedesk.pages.run_discovery", side_effect=lambda intent, language:
                       {"intent": intent, "providers": [provider], "provider": "combined"}) as search, \
                 patch("onedesk.pages.respond", side_effect=AssertionError("Catalog route must not run")), \
                 patch("onedesk.pages.summarize_with_status", side_effect=AssertionError("Guide summary must not run")):
                app = AppTest.from_string(script, default_timeout=45).run()
                app.chat_input[0].set_value(EXACT).run()
                self.assertFalse(app.exception)
                self.assertTrue(any(x.value == "Example Skin Clinic" for x in app.subheader))
                self.assertTrue(any(x.proto.label == "Book Appointment" for x in app.get("link_button")))
                self.assertFalse(any("Required Documents" in x.value for x in app.subheader))
                app.chat_input[0].set_value("How can I book an appointment with one of them?").run()
                self.assertFalse(app.exception)
                self.assertEqual(search.call_count, 1)
                self.assertTrue(any("No appointment has been booked" in x.value for x in app.markdown))

    def test_no_results_and_ambiguous_booking_do_not_generate_guides(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "workspace.sqlite3")
            script = f"""
from onedesk.pages import chat
from onedesk.storage import Workspace
w = Workspace({path!r}, database_url="")
chat(w, w.load(), {{"country":"Pakistan","city":"","region":"","language":"English"}})
"""
            with patch("onedesk.pages.run_discovery", side_effect=lambda intent, language:
                       {"intent": intent, "providers": [], "provider": "combined"}), \
                 patch("onedesk.pages.respond", side_effect=AssertionError("Unexpected catalog guide")), \
                 patch("onedesk.pages.interpret_question", side_effect=AssertionError("Unexpected translation")):
                app = AppTest.from_string(script, default_timeout=45).run()
                app.chat_input[0].set_value("I want to book an appointment").run()
                self.assertFalse(app.exception)
                app.chat_input[0].set_value(EXACT).run()
                self.assertFalse(app.exception)
                self.assertTrue(any("No verified matching" in x.value for x in app.info))

    def test_groq_cannot_add_providers_or_facts(self):
        providers = [{"id": "node/1", "name": "Example Clinic", "source_type": "osm",
                      "source": "https://example.org/source", "services": "dermatology",
                      "phone": "", "website": ""}]
        response = httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"reasons": {"node/1": ["specialty_listed", "invented"], "fake": ["mapped_location"]}})}}]},
            request=httpx.Request("POST", "https://example.org"))
        with patch("onedesk.config.setting", return_value="test-only"), patch.object(d.httpx, "post", return_value=response) as post:
            reasons = d.explain_providers({"kind": "dermatology"}, providers, "English", source="combined")
        self.assertEqual(reasons, {"node/1": ["specialty_listed"]})
        payload = json.loads(post.call_args.kwargs["json"]["messages"][1]["content"])
        self.assertEqual(payload["providers"][0]["services"], "dermatology")
        self.assertEqual(len(providers), 1)
