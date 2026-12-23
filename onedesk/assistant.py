"""Route a question to a catalog guide and explain its scope."""
import re
from difflib import SequenceMatcher
import pycountry
from .reference import OLD_SERVICES, URDU_GUIDES
from .catalog import CATALOG, BY_ID
from .sources import sources_for

COUNTRY_ALIASES = {"uk": "United Kingdom", "britain": "United Kingdom", "usa": "United States",
                   "us": "United States", "pakistan": "Pakistan", "پاکستان": "Pakistan"}
COUNTRIES = sorted({c.name for c in pycountry.countries} - {"United States", "United Kingdom"} |
                   {"United States", "United Kingdom", "Germany", "Pakistan", "Canada", "Australia", "India"})
ALIASES = {
    "Birth Certificates": ["birth certificate", "birth registration", "پیدائش", "paidaish"],
    "Passport Issuance / Renewal": ["passport", "پاسپورٹ", "passport banwana", "passport renew"],
    "Passport-Related Documents": ["passport documents"],
    "Student Visas": ["student visa", "study permit", "طالب علم ویزا", "student visa lagana"],
    "Work Visas / Work Permits": ["work visa", "work permit", "skilled worker"],
    "Tourist / Visitor Visas": ["tourist visa", "visitor visa"],
    "National Identity Registration": ["cnic", "national id", "شناختی کارڈ"],
    "Family Registration Certificates": ["family registration", "frc"],
    "Identity Documents": ["identity card", "cnic card"],
    "Police Clearance / Character Certificates": ["police clearance", "character certificate"],
    "Government Scholarships": ["government scholarship"],
    "International Scholarships": ["scholarship", "scholarships", "وظیفہ", "wazifa"],
    "University Discovery": ["find university", "universities"],
    "Admission Requirements": ["admission requirements", "university admission"],
    "Job Search": ["find a job", "job abroad", "jobs", "نوکری", "naukri"],
    "Medical Appointment Booking Guidance": ["book doctor", "medical appointment", "appointment booking"],
    "Driving Licence": ["driving license", "driving licence"],
    "Tax Registration / Tax Return Guidance": ["tax filing", "tax return"],
    "Marriage Certificates": ["marriage certificate"],
    "Death Certificates": ["death certificate"],
}
OLD_MAP = {
    "Birth Certificates": "birth", "Passport Issuance / Renewal": "passport",
    "Passport-Related Documents": "passport", "National Identity Registration": "cnic",
    "Identity Documents": "cnic", "Driving Licence": "driving", "Marriage Certificates": "marriage",
    "Death Certificates": "death", "Domicile / Residence Certificates": "domicile",
    "Police Clearance / Character Certificates": "character", "Student Visas": "visa",
    "Work Visas / Work Permits": "work", "University Discovery": "admission",
    "Admission Requirements": "admission", "Government Scholarships": "scholarship",
    "International Scholarships": "scholarship", "Job Search": "jobs",
    "Tax Registration / Tax Return Guidance": "tax", "Medical Appointment Booking Guidance": "health",
}
PLAYBOOKS = {
    "Visa & Immigration": ("Confirm the destination and route.", "Review the route's eligibility and evidence list.", "Follow the authority's application and appointment instructions."),
    "University & Education": ("Choose the institution and program.", "Compare entry criteria and submission dates.", "Prepare the requested materials and submit through the institution."),
    "Jobs & Employment": ("Review the employer's current role description.", "Compare your experience with the stated criteria.", "Prepare the requested materials and record the outcome yourself."),
    "Certificates & Documents": ("Identify the issuer and record location.", "Ask the issuer which copy or amendment you need.", "Request the record through the issuer's published process."),
    "Government & Public Services": ("Identify the responsible authority for the location.", "Confirm eligibility, evidence and available channels.", "Follow the published process and keep any receipt."),
    "Scholarships & Financial Assistance": ("Identify a current funding call.", "Check eligibility, covered costs and the closing date.", "Prepare the requested evidence and apply through the provider."),
    "Healthcare & Hospitals": ("Identify the relevant healthcare provider.", "Confirm administrative requirements with the provider.", "Use the provider's booking or records process."),
    "Insurance Services": ("Identify the insurer and policy or claim type.", "Review the policy and the insurer's evidence request.", "Use the insurer's published process and retain correspondence."),
    "Training & Certifications": ("Identify the course or credential issuer.", "Compare prerequisites, assessment and recognition.", "Follow the provider's enrollment instructions."),
    "Personal & Digital Services": ("Identify the recipient and requested outcome.", "Review the instructions and gather the requested details.", "Use the recipient's published channel and retain a copy."),
}

def obtain_document(item):
    text = item.casefold()
    if any(x in text for x in ("transcript", "academic", "degree", "student")):
        return "Ask the institution's registrar for its record request procedure."
    if any(x in text for x in ("passport", "identity", "civil", "birth", "marriage", "court")):
        return "Contact the original issuing authority about a copy, renewal or replacement."
    if any(x in text for x in ("cv", "statement", "proposal", "letter")):
        return "Prepare a truthful draft using the recipient's instructions or request it from the named author."
    if any(x in text for x in ("income", "funding", "financial", "budget")):
        return "Confirm the recipient's evidence requirements and request records from the relevant provider."
    return "Ask the requesting organization what evidence it accepts and where to obtain it."

def country_in_text(text):
    lowered = text.casefold()
    for name in sorted(COUNTRIES, key=len, reverse=True):
        if re.search(r"(?<!\w)" + re.escape(name.casefold()) + r"(?!\w)", lowered):
            return name
    for alias, country in COUNTRY_ALIASES.items():
        if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", lowered):
            return country
    return ""

def route(question, previous_id=None):
    q = question.casefold().strip()
    if re.fullmatch(r"(hi|hello|hey|salam|assalamualaikum|السلام علیکم)[! .]*", q):
        return {"intent": "greeting"}
    followup = any(x in q for x in ("what if", "what documents", "missing", "how do i get it",
                                      "next step", "previous", "kon se documents", "کیا ہوگا"))
    scores = []
    for service in CATALOG:
        phrases = [service.name.casefold(), *ALIASES.get(service.name, [])]
        score = max((len(p.split()) * 5 + len(p) / 100 for p in phrases if p.casefold() in q), default=0)
        if score:
            scores.append((score, service.id))
    if followup and previous_id in BY_ID:
        previous = BY_ID[previous_id]
        if not scores or any(word in q for word in ("previous", "missing", "what if")):
            return {"intent": "followup", "service_id": previous.id}
    if scores:
        return {"intent": "guide", "service_id": max(scores)[1]}
    return {"intent": "clarify"}

def make_guide(service, country, region="", city=""):
    sources = sources_for(service, country, region, city) if country else []
    previous = next((s for s in OLD_SERVICES if s["id"] == OLD_MAP.get(service.name)), None)
    usable = previous and previous["country"] == country and (
        "Punjab" not in previous["jurisdiction"] or "punjab" in region.casefold())
    docs = previous["documents"] if usable else list(service.documents)
    steps = previous["steps"] if usable else [service.first_action, *PLAYBOOKS[service.category]]
    return {
        "service": service.name, "jurisdiction": ", ".join(x for x in (city, region, country) if x) or "Not selected",
        "description": service.purpose, "purpose": service.purpose,
        "who": "Applicants or representatives permitted by the responsible authority.",
        "eligibility": previous["eligibility"] if usable else "Confirm eligibility with the responsible authority for your location and circumstances.",
        "documents": docs, "steps": steps, "sources": sources,
        "document_help": {d: obtain_document(d) for d in docs},
        "status": "Verification Needed",
        "online": "Confirm the available application channels with the responsible authority.",
        "visit": "An appointment or visit may be required. Check the official instructions.",
        "fees": "Please confirm the latest information with the responsible authority.",
        "time": "Please confirm the latest information with the responsible authority.",
        "tracking": "Keep any official reference and use the authority's published tracking channel if available.",
        "mistakes": "Check jurisdiction, document versions and stated deadlines before applying.",
        "missing": "Ask the issuing body how to obtain the missing record. Confirm whether alternatives are accepted.",
        "help": "Save this guide, compare preparation documents and create a personal reminder.",
        "first_action": service.first_action,
        "authority": previous["authority"] if usable else "Confirm the responsible authority for this service.",
        "note": previous.get("note", "") if usable else "Preparation items are illustrative. Confirm the official requirements.",
    }

def display_guide(guide, service, language):
    translated = URDU_GUIDES.get(OLD_MAP.get(service.name, ""))
    if language != "Urdu" or not translated:
        return guide
    # Translate only when the displayed checklist came from the corresponding reference guide.
    original = next((s for s in OLD_SERVICES if s["id"] == OLD_MAP.get(service.name)), None)
    if not original or guide["documents"] != original["documents"]:
        return guide
    result = {**guide, **{k: v for k, v in translated.items() if k in ("documents", "steps", "eligibility", "note")}}
    result["document_help"] = {d: "متعلقہ ادارے سے دستاویز حاصل کرنے کا طریقہ معلوم کریں۔" for d in result["documents"]}
    result["translated"] = True
    return result

def respond(question, country, region="", city="", previous_id=None, language="English", previous_country=None):
    intent = route(question, previous_id)
    if intent["intent"] == "greeting":
        message = "السلام علیکم! ملک منتخب کریں اور اپنی مطلوبہ خدمت بتائیں۔" if language == "Urdu" else "Hello! Choose a country and tell me which service you need."
        return {"message": message, "intent": "greeting"}
    if intent["intent"] == "clarify":
        return {"message": "Which service do you need? Try a passport, student visa, scholarship or appointment.", "intent": "clarify"}
    effective = country_in_text(question) or (previous_country if intent["intent"] == "followup" else "") or country
    if not effective:
        return {"message": "Select a country to see location-aware guidance.", "intent": "location"}
    if effective != country:
        region, city = "", ""
    service = BY_ID[intent["service_id"]]
    guide = make_guide(service, effective, region, city)
    message = guide["first_action"]
    if intent["intent"] == "followup" or any(x in question.casefold() for x in ("don't have", "do not have", "missing", "what if")):
        message = guide["missing"] if any(w in question.casefold() for w in ("missing", "previous", "what if")) else "Here is the preparation checklist for your previous service."
        if "don't have" in question.casefold() or "do not have" in question.casefold():
            message = guide["missing"]
    if language == "Urdu":
        message = "متعلقہ ادارے سے موجودہ شرائط کی تصدیق کریں۔ ذیل میں ابتدائی فہرست دیکھیں۔" if intent["intent"] != "followup" else "گم شدہ دستاویز کے لیے جاری کرنے والے ادارے سے متبادل طریقہ معلوم کریں۔"
    return {"message": message, "intent": intent["intent"], "service_id": service.id, "guide": guide, "country": effective}
