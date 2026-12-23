import unittest
from onedesk.assistant import respond, route, make_guide
from onedesk.catalog import CATALOG
from onedesk.sources import sources_for

class RoutingTests(unittest.TestCase):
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

if __name__ == "__main__":
    unittest.main()
