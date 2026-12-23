"""Personal preparation tools and reviewable date candidates."""
import re
from datetime import date
from dateutil import parser

def deadline_candidates(text):
    pattern = r"(?:deadline|closing date|apply by|applications close)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{1,2} [A-Za-z]+ \d{4})"
    found = set()
    for match in re.finditer(pattern, text, re.I):
        try:
            value = match.group(1)
            candidate = date.fromisoformat(value) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else parser.parse(value, dayfirst=True).date()
            if candidate >= date.today():
                found.add(candidate.isoformat())
        except (ValueError, OverflowError):
            pass
    return sorted(found)

def compare_role(cv, role):
    words = lambda text: {w for w in re.findall(r"[a-zA-Z]{4,}", text.casefold())
                          if w not in {"with", "from", "that", "this", "your", "have", "will", "work", "role"}}
    cv_words, role_words = words(cv), words(role)
    return sorted(cv_words & role_words), sorted(role_words - cv_words)

def draft(kind, recipient, details):
    if kind == "Cover Letter Generation":
        return f"Dear Hiring Manager,\n\nI am writing about the {recipient} role. {details}\n\nI would welcome the opportunity to discuss my relevant experience.\n\nSincerely,\n[Your name]"
    if kind == "SOP / Personal Statement Guidance":
        return f"I am applying to {recipient}.\n\n{details}\n\n[Explain how this program connects to your goals and what you hope to contribute.]"
    if kind == "Recommendation Letter Guidance":
        return f"Dear {recipient},\n\nWould you be willing to provide a recommendation? {details}\n\nPlease let me know if you need further information.\n\n[Your name]"
    return f"Dear {recipient},\n\n{details}\n\nPlease let me know the next steps.\n\n[Your name]"
