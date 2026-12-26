"""Route a question to a catalog guide and explain its scope."""
import re
import pycountry
from .reference import OLD_SERVICES, URDU_GUIDES
from .catalog import CATALOG, BY_ID
from .sources import sources_for
from .intent import question_focus, rank_services, terms, contains_phrase
from .locations import REGIONS, CITY_SUGGESTIONS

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
ALIASES.update({
    "Passport Issuance / Renewal": ["passport", "renew my passport", "passport renewal", "new passport", "پاسپورٹ", "passport banwana"],
    "Student Visas": ["student visa", "study permit", "study abroad visa", "طالب علم ویزا", "اسٹوڈنٹ ویزا", "student visa lagana"],
    "Work Visas / Work Permits": ["work visa", "work permit", "permission to work abroad", "skilled worker"],
    "Family / Spouse / Dependent Visas": ["spouse visa", "family visa", "dependent visa", "join my spouse"],
    "Permanent Residency": ["permanent residence", "permanent resident", "pr status"],
    "Citizenship / Naturalisation": ["citizenship", "naturalization", "naturalisation"],
    "Visa Application Tracking": ["track my visa", "visa status", "visa tracking"],
    "Birth Certificates": ["birth certificate", "birth registration", "register a birth", "proof of birth", "birth record", "پیدائش", "paidaish", "birth ka certificate"],
    "Driving Licence": ["driving license", "driver license", "driving licence", "learn to drive"],
    "Tax Registration / Tax Return Guidance": ["tax return", "tax filing", "file taxes", "tax registration"],
    "University Scholarships": ["university scholarship", "college scholarship"],
    "Fully Funded Scholarships": ["fully funded scholarship", "full funding for study"],
    "Need-Based Scholarships": ["need based scholarship", "financial need scholarship"],
    "Student Loans": ["student loan", "borrow for tuition"],
    "Medical Reports / Records Requests": ["medical records", "medical report", "patient records"],
    "Doctor / Specialist Appointments": ["specialist appointment", "doctor appointment", "see a specialist"],
    "Health Insurance": ["health insurance", "medical insurance"],
    "Travel Insurance": ["travel insurance", "trip insurance"],
    "Vehicle Insurance": ["car insurance", "vehicle insurance"],
    "Insurance Claims": ["insurance claim", "file a claim", "travel insurance claim", "health insurance claim", "car insurance claim"],
    "Claim Rejection Explanations": ["claim rejected", "claim denied", "claim was denied", "claim was rejected", "insurance claim was denied", "insurance rejection"],
    "Transcript Requests": ["academic transcript", "request transcripts"],
    "CV / Resume Analysis": ["review my cv", "review my resume", "analyse my cv"],
    "Cover Letter Generation": ["cover letter"],
    "Bank Account Opening Requirements": ["open a bank account", "bank account", "banking account"],
    "Address Change Registration": ["change my address", "update my address"],
    "Name Correction Procedures": ["correct my name", "change my name"],
    "Utility Bill Guidance": ["utility bill", "electricity bill", "water bill"],
    "Lost Document Replacement": ["replace a lost document", "lost document replacement"],
    "Appointment Scheduling": ["schedule an appointment", "book an appointment"],
    "Vehicle Registration": ["register my car", "register a vehicle", "car registration"],
    "Voter Registration": ["register to vote", "voter register"],
    "Unemployment Benefits": ["unemployment benefit", "lost my job benefits"],
    "Pension Services": ["claim my pension", "pension application"],
    "Vaccination Records": ["vaccine record", "vaccination certificate", "immunization record"],
    "Medical Referral Letters": ["medical referral", "referral letter from doctor"],
    "Hospital / Clinic Search": ["find a hospital", "find a clinic"],
    "Marriage Certificates": ["marriage certificate", "proof of marriage"],
    "Death Certificates": ["death certificate", "proof of death"],
    "Student Loans": ["student loan", "borrow for tuition"],
    "Job Search": ["find a job", "job openings", "job vacancies", "نوکری", "naukri", "job chahiye"],
    "Interview Preparation": ["prepare for an interview", "interview tips"],
    "Language Courses": ["learn a language", "language classes"],
    "Government Scholarships": ["government scholarship", "public scholarship"],
    "Document Translation": ["translate a document", "document translation"],
})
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
        if alias == "us" and not re.search(r"\bUS\b|\bU\.S\.?(?:\s|$)", text):
            continue
        if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", lowered):
            return country
    return ""

def route(question, previous_id=None):
    q = question.casefold().strip()
    if re.fullmatch(r"(hi|hello|hey|salam|assalamualaikum|السلام علیکم)[! .]*", q):
        return {"intent": "greeting"}
    focus = question_focus(question)
    if previous_id in BY_ID:
        # These questions refer to the current task without naming a new service.
        generic_followup = re.fullmatch(
            r"(?:what documents (?:do i need|are (?:needed|required))|"
            r"(?:how (?:can|do) i )?(?:track|check)(?: the status of)? my application|"
            r"what should i do next|what do i do next)[\s?!.,]*", q)
        component_followup = ("what if" in q and "passport" in q and "expir" in q
                              and BY_ID[previous_id].category == "Visa & Immigration")
        if generic_followup or component_followup:
            return {"intent": "followup", "service_id": previous_id}
    followup = (focus != "general" or any(x in q for x in
                ("what if", "what about", "previous", "next step", "and for", "how do i get it", "کیا ہوگا")))
    ranked = rank_services(question, CATALOG, ALIASES)
    best = ranked[0] if ranked else None
    if followup and previous_id in BY_ID:
        # A missing item can name another service without changing the subject.
        confident_new_topic = (best and best[1] == 0 and best[2] >= 3.2 and
                               (len(ranked) < 2 or best[2] - ranked[1][2] >= 0.65))
        if not best or best[0] == previous_id or focus == "missing" or (best[1] == 0 and not confident_new_topic):
            return {"intent": "followup", "service_id": previous_id}
    if not best:
        return {"intent": "clarify"}
    sid, exact, weight = best
    runner = ranked[1] if len(ranked) > 1 else None
    if (not exact and (weight < 2.8 or (runner and weight - runner[2] < 0.65))) or (
            exact == 1 and runner and runner[1] == 1 and abs(weight - runner[2]) < 0.3):
        return {"intent": "clarify", "choices": [x[0] for x in ranked[:3]]}
    return {"intent": "guide", "service_id": sid}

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

def resolve_location(question, country, region, city):
    explicit = country_in_text(question)
    if explicit and explicit != country:
        country, region, city = explicit, "", ""
    words = terms(question)
    for (nation, area), cities in CITY_SUGGESTIONS.items():
        if nation == country:
            for place in cities:
                if contains_phrase(words, terms(place)):
                    return country, area, place
    for area in REGIONS.get(country, []):
        if contains_phrase(words, terms(area)):
            return country, area, city if area == region else ""
    return country, region, city


def focused_answer(guide, focus):
    if focus == "missing":
        return guide["missing"]
    if focus == "documents":
        return "Preparation checklist (confirm with the authority):\n" + "\n".join("- " + d for d in guide["documents"])
    if focus == "sources":
        links = [f'{s["kind"]} · {s["title"]}: {s["url"]}' for s in guide["sources"] if s["scope_confirmed"]]
        return "Registered official links (confirm current instructions):\n" + "\n".join(links) if links else "Verification Needed. No matching official link is registered for this jurisdiction."
    if focus in ("fees", "time", "tracking", "eligibility", "visit"):
        return guide[focus]
    if focus == "steps":
        return "\n".join(f"{i}. {step}" for i, step in enumerate(guide["steps"], 1))
    return guide["first_action"] + "\n\nPreparation items: " + ", ".join(guide["documents"]) + ". Confirm the current requirements with the authority."


def respond(question, country, region="", city="", previous_id=None, language="English", previous_country=None,
            previous_region="", previous_city="", detect_language=True):
    if detect_language and re.search(r"[\u0600-\u06ff]", question):
        language = "Urdu"
    elif detect_language and len(set(re.findall(r"\b(?:mujhe|ke liye|chahiye|kaise|kon se|kaghazat|banwana)\b", question.casefold()))) >= 2:
        language = "Roman Urdu"
    intent = route(question, previous_id)
    if intent["intent"] == "greeting":
        message = "السلام علیکم! ملک منتخب کریں اور اپنی مطلوبہ خدمت بتائیں۔" if language == "Urdu" else "Hello! Choose a country and tell me which service you need."
        return {"message": message, "intent": "greeting"}
    if intent["intent"] == "clarify":
        choices = [BY_ID[s].name for s in intent.get("choices", []) if s in BY_ID]
        message = ("Which service do you mean? " + ", ".join(choices) + "?") if choices else "Which service do you need? Try a passport, student visa, scholarship or appointment."
        if language == "Urdu":
            message = "براہ کرم بتائیں کہ آپ کو کس خدمت کے بارے میں معلومات چاہیے۔" + (" " + ", ".join(choices) if choices else "")
        return {"message": message, "intent": "clarify", "choices": choices}
    if intent["intent"] == "followup" and previous_country:
        country, region, city = previous_country, previous_region, previous_city
    effective, region, city = resolve_location(question, country, region, city)
    if not effective:
        return {"message": "Select a country to see location-aware guidance.", "intent": "location"}
    service = BY_ID[intent["service_id"]]
    guide = make_guide(service, effective, region, city)
    focus = question_focus(question)
    message = focused_answer(guide, focus)
    if language == "Urdu":
        translated = display_guide(guide, service, language)
        if focus == "missing":
            message = "گم شدہ دستاویز کے لیے جاری کرنے والے ادارے سے متبادل طریقہ معلوم کریں۔"
        elif focus == "documents":
            message = "ابتدائی دستاویزات کی فہرست\n" + "\n".join("- " + d for d in translated["documents"])
        elif focus == "steps":
            message = "درخواست کے ابتدائی مراحل\n" + "\n".join(f"{i}. {step}" for i, step in enumerate(translated["steps"], 1))
        elif focus in ("fees", "time", "eligibility", "visit", "tracking"):
            message = "موجودہ شرائط کی تصدیق متعلقہ ادارے سے کریں۔\n" + translated.get(focus, guide[focus])
        elif focus == "sources":
            message = "سرکاری معلومات کے روابط رہنمائی میں دیکھیں۔\n" + message
        else:
            message = "متعلقہ ادارے سے موجودہ شرائط کی تصدیق کریں۔\n" + guide["first_action"]
    return {"message": message, "intent": intent["intent"], "service_id": service.id, "guide": guide,
            "country": effective, "region": region, "city": city, "language": language, "focus": focus}
