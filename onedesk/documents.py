"""Extract text in memory and compare preparation categories."""
import io
import re
from datetime import date
from pathlib import Path
import pymupdf
from docx import Document
from PIL import Image
from dateutil import parser

ALIASES = {
    "identity document": ("identity", "cnic", "national id"),
    "passport": ("passport",),
    "birth record": ("birth", "born"),
    "transcripts": ("transcript", "academic record"),
    "cv": ("curriculum vitae", "resume", "résumé", "experience"),
    "academic records": ("transcript", "degree", "academic"),
}

def extract(name, content):
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            return "\n".join(page.get_text() for page in doc)
    if ext == ".docx":
        doc = Document(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs)
    if ext in (".png", ".jpg", ".jpeg"):
        import pytesseract
        with Image.open(io.BytesIO(content)) as image:
            return pytesseract.image_to_string(image)
    raise ValueError("Choose a PDF, DOCX, PNG or JPEG file.")

def compare(text, requirements):
    lowered = text.casefold()
    result = []
    for item in requirements:
        term = item.casefold()
        words = next((values for key, values in ALIASES.items() if key in term), (term,))
        result.append({"item": item, "status": "Needs review" if any(w in lowered for w in words) else "Not detected"})
    return result

def expiry_candidates(text, today=None):
    today = today or date.today()
    matches = re.findall(r"(?:expiry|expires|valid until)\s*(?:date)?\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{1,2}[/\-]\d{1,2}[/\-]\d{4}|\d{1,2} [A-Za-z]+ \d{4})", text, re.I)
    result = []
    for value in matches:
        try:
            parsed = date.fromisoformat(value) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else parser.parse(value, dayfirst=True).date()
            result.append({"date": parsed.isoformat(), "possibly_expired": parsed < today})
        except (ValueError, OverflowError):
            continue
    return result

def analyze(name, content, requirements):
    text = extract(name, content)
    return {"readable": bool(text.strip()), "comparison": compare(text, requirements),
            "expiry": expiry_candidates(text)}
