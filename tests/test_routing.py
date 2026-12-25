import unittest
from onedesk.assistant import respond, route, make_guide
from onedesk.catalog import CATALOG
from onedesk.sources import sources_for

class RoutingTests(unittest.TestCase):
    def test_natural_questions_across_categories(self):
        examples = {
            "Can I join my spouse in the UK?": "Family / Spouse / Dependent Visas",
            "Where can I find university scholarships?": "University Scholarships",
            "How do I prepare for an interview?": "Interview Preparation",
            "My child needs proof of birth in California, United States": "Birth Certificates",
            "How do I file taxes?": "Tax Registration / Tax Return Guidance",
            "I need a fully funded scholarship": "Fully Funded Scholarships",
            "I need to see a specialist": "Doctor / Specialist Appointments",
            "My insurance claim was denied": "Claim Rejection Explanations",
            "Where can I find a programming course?": "Programming Courses",
            "How can I open a bank account?": "Bank Account Opening Requirements",
        }
        from onedesk.catalog import BY_ID
        for question, expected in examples.items():
            with self.subTest(question=question):
                result = respond(question, "Pakistan")
                self.assertEqual(BY_ID[result["service_id"]].name, expected)

    def test_focus_location_and_topic_switch(self):
        first = respond("How much does a student visa cost in Canada?", "Pakistan")
        self.assertEqual(first["focus"], "fees")
        self.assertIn("confirm", first["message"].lower())
        birth = respond("My child needs proof of birth in California, United States", "Pakistan")
        self.assertEqual((birth["country"], birth["region"]), ("United States", "California"))
        follow = respond("What documents do I need?", "Pakistan", previous_id=birth["service_id"],
                         previous_country=birth["country"], previous_region=birth["region"])
        self.assertEqual(follow["service_id"], birth["service_id"])
        self.assertEqual(follow["region"], "California")
        switched = respond("How much does a student visa cost?", "Pakistan", previous_id=birth["service_id"])
        self.assertNotEqual(switched["service_id"], birth["service_id"])

    def test_greetings_and_location(self):
        self.assertEqual(respond("Hi", "Pakistan")["intent"], "greeting")
        self.assertEqual(respond("I need a passport", "")["intent"], "location")
        self.assertEqual(respond("unrelated question", "Pakistan")["intent"], "clarify")

    def test_roman_urdu_and_followup(self):
        first = respond("Mujhe passport banwana hai, kon se documents chahiye?", "Pakistan")
        self.assertIn("Passport", first["guide"]["service"])
        followup = respond("What if I don't have my previous passport?", "Pakistan",
                           previous_id=first["service_id"], previous_country="Pakistan")
        self.assertEqual(followup["service_id"], first["service_id"])
        self.assertEqual(followup["message"], followup["guide"]["missing"])

    def test_country_and_scope(self):
        result = respond("How do I apply for a student visa in Canada?", "Pakistan")
        self.assertEqual(result["country"], "Canada")
        self.assertIn("canada.ca", result["guide"]["sources"][0]["url"])
        birth = next(s for s in CATALOG if s.name == "Birth Certificates")
        sources = sources_for(birth, "United States", "California", "Los Angeles")
        self.assertTrue(all(s["scope_confirmed"] for s in sources))
        self.assertFalse(sources_for(birth, "United States", "New York")[0]["scope_confirmed"])
        self.assertEqual(make_guide(birth, "Germany")["sources"], [])

    def test_followup_keeps_destination(self):
        first = respond("I need a student visa in the United Kingdom", "Pakistan")
        followup = respond("What documents do I need?", "Pakistan", previous_id=first["service_id"],
                           previous_country=first["country"])
        self.assertEqual(followup["country"], "United Kingdom")

    def test_student_visa_context_for_prerequisite_and_tracking(self):
        first = respond("How can I apply for a student visa?", "Pakistan")
        for question in ("What documents do I need?", "What if my passport is expired?",
                         "How can I track my application?", "What should I do next?"):
            with self.subTest(question=question):
                result = respond(question, "Pakistan", previous_id=first["service_id"],
                                 previous_country=first["country"])
                self.assertEqual(result["service_id"], first["service_id"])
        roman = respond("Mujhe student visa ke liye kya documents chahiye?", "Pakistan")
        self.assertEqual(roman["service_id"], first["service_id"])
        self.assertEqual(roman["language"], "Roman Urdu")

if __name__ == "__main__":
    unittest.main()
