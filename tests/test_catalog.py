import unittest
from onedesk.catalog import CATALOG, CATEGORIES, BY_ID
from onedesk.assistant import make_guide
from onedesk.pages import search_services

class CatalogTests(unittest.TestCase):
    def test_catalog_counts_and_routes(self):
        expected = [13, 12, 11, 16, 21, 11, 11, 12, 11, 13]
        self.assertEqual(len(CATEGORIES), 10)
        self.assertEqual(len(CATALOG), 131)
        self.assertEqual(len(BY_ID), 131)
        for category, count in zip(CATEGORIES, expected):
            self.assertEqual(len(search_services("", category)), count)

    def test_every_guide_has_required_dimensions(self):
        fields = {"description", "purpose", "who", "eligibility", "documents", "document_help",
                  "steps", "sources", "online", "visit", "fees", "time", "tracking",
                  "mistakes", "missing", "help", "jurisdiction", "status"}
        for service in CATALOG:
            with self.subTest(service=service.name):
                guide = make_guide(service, "Pakistan", "Punjab", "Lahore")
                self.assertTrue(fields.issubset(guide))
                self.assertTrue(guide["documents"])
                self.assertTrue(guide["steps"])
                self.assertEqual(guide["status"], "Verification Needed")

if __name__ == "__main__":
    unittest.main()
