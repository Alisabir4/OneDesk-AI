import io
import unittest
from datetime import date
import pymupdf
from docx import Document
from onedesk.documents import analyze, compare, expiry_candidates

class DocumentTests(unittest.TestCase):
    def test_pdf(self):
        with pymupdf.open() as pdf:
            page = pdf.new_page()
            page.insert_text((72, 72), "Passport expiry: 2020-01-01")
            content = pdf.tobytes()
        result = analyze("sample.pdf", content, ["Passport", "Identity document"])
        self.assertTrue(result["readable"])
        self.assertEqual(result["comparison"][1]["status"], "Not detected")
        self.assertTrue(result["expiry"][0]["possibly_expired"])

    def test_docx(self):
        doc = Document()
        doc.add_paragraph("Academic transcript")
        buffer = io.BytesIO()
        doc.save(buffer)
        result = analyze("sample.docx", buffer.getvalue(), ["Academic records", "Passport"])
        self.assertEqual(result["comparison"][0]["status"], "Needs review")
        self.assertEqual(result["comparison"][1]["status"], "Not detected")

    def test_expiry_and_empty(self):
        self.assertEqual(compare("", ["Passport"])[0]["status"], "Not detected")
        self.assertFalse(expiry_candidates("Valid until: 2030-01-01", date(2026, 1, 1))[0]["possibly_expired"])

if __name__ == "__main__":
    unittest.main()
