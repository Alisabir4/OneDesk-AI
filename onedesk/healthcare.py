"""Local healthcare intent and source terminology shared by discovery providers."""
import re

# Specific specialties precede facilities and general practitioners.
SPECIALTIES = {
    "dermatology": (r"dermatolog|skin\s+(?:doctor|specialist|clinic|hospital)|haut(?:arzt|ärzt)|"
                    r"ماہر\s*جلد|جلد\s*(?:کے|کا|کی)?\s*(?:ڈاکٹر|ماہر)|امراض\s*جلد|"
                    r"ڈرماٹولوج|jild\s*(?:ka|ke|ki|ke\s*doctor|specialist)|skin\s*ka\s*doctor",
                    "Dermatologist", r"dermatolog|skin (?:doctor|specialist|clinic|hospital)|haut(?:arzt|ärzt)|جلد"),
    "cardiology": (r"cardiolog|heart\s+(?:doctor|specialist)|ماہر\s*امراض\s*قلب|دل\s*کے\s*ڈاکٹر|"
                   r"\bdil\s*ka\s*doctor|heart\s*ka\s*doctor",
                   "Cardiologist", r"cardiolog|heart (?:doctor|specialist)|امراض قلب"),
    "dentist": (r"dentist|dental\s+(?:doctor|clinic)|zahnarzt|dentiste|دندان|"
                r"دانت(?:وں)?\s*(?:کا|کے)?\s*ڈاکٹر|\bdaant\s*ka\s*doctor",
                "Dentist", r"dentist|dental|zahnarzt|dentiste|دندان|دانت"),
    "gynecology": (r"gynecolog|gynaecolog|gynae?\b|gynec\b|ماہر\s*امراض\s*زنانہ|"
                   r"خواتین\s*کے\s*ڈاکٹر|\bgyne\b",
                   "Gynecologist", r"gynecolog|gynaecolog|obstetric|امراض زنانہ"),
    "pediatrics": (r"pediatric|paediatric|child\s+(?:doctor|specialist)|بچوں\s*کے\s*ڈاکٹر|"
                   r"\bbachon\s*ka\s*doctor",
                   "Pediatrician", r"pediatric|paediatric|child (?:doctor|specialist)|بچوں"),
    "ophthalmology": (r"ophthalmolog|eye\s+(?:doctor|specialist)|آنکھوں\s*کے\s*ڈاکٹر|"
                      r"\b(aankhon|ankhon)\s*ka\s*doctor",
                      "Eye specialist", r"ophthalmolog|eye (?:doctor|specialist|clinic)|آنکھ"),
    "ent": (r"\bent\b|ear\s*(?:nose\s*(?:and|&)\s*throat|specialist|doctor)|"
            r"کان\s*ناک\s*گلا|ناک\s*کان\s*گلا",
            "ENT specialist", r"\bent\b|otolaryngolog|ear.*nose.*throat"),
    "hospital": (r"hospital|krankenhaus|hôpital|ہسپتال|اسپتال|\baspatal\b|\bhos[p]?tal\b",
                 "Hospital", r"hospital|krankenhaus|hôpital|ہسپتال|اسپتال"),
    "clinic": (r"\bclinic\b|\bklinik\b|clinique|کلینک",
               "Clinic", r"clinic|klinik|clinique|کلینک"),
    "specialist": (r"\b(?:medical\s+)?specialist\b|ماہر\s*ڈاکٹر|\bspecialist\s+(?:doctor|chahiye|batao)",
                   "Specialist", r"specialist|speciality|specialty|consultant|ماہر"),
    "general_physician": (r"general\s+(?:physician|practitioner|doctor)|family\s+(?:doctor|physician)|\bgp\b|"
                          r"عام\s*ڈاکٹر|family\s*doctor",
                          "General physician", r"general (?:physician|practitioner|doctor)|family (?:doctor|physician|medicine)|gp|عام ڈاکٹر"),
    "doctor": (r"\bdoctor\b|physician|general practitioner|\bgp\b|arzt|médecin|ڈاکٹر|ڈاکٹرز|"
               r"طبیب|\bdaaktar\b",
               "Doctor", r"general (?:physician|practitioner)|family (?:doctor|physician|medicine)|"
               r"\bgp\b|physician|\bdoctor\b|ڈاکٹر"),
}

BOOKING = re.compile(r"\b(?:book|booking|schedule|make|arrange)\b.{0,45}\b(?:appointment|consultation)\b|"
                     r"\b(?:book|booking|schedule)\s+(?:with|one of)\b|"
                     r"\bappointment\s+(?:with|for|chahiye|lena|book)|"
                     r"ملاقات|اپائنٹمنٹ|وقت\s*لینا|\bappointment\s+chah", re.I)

# Overpass uses POSIX regular expressions.
MAP_TERMS = {
    "dermatology": "dermatolog|skin doctor|skin specialist|skin clinic|skin hospital|haut(arzt|ärzt)",
    "cardiology": "cardiolog|heart doctor|heart specialist",
    "dentist": "dentist|dental",
    "gynecology": "gynecolog|gynaecolog|obstetric",
    "pediatrics": "pediatric|paediatric|child doctor|child specialist",
    "ophthalmology": "ophthalmolog|eye doctor|eye specialist|eye clinic",
    "ent": "ent|otolaryngolog|ear nose throat",
    "specialist": "specialist|consultant",
    "general_physician": "general physician|general practitioner|family doctor|family physician",
}


def healthcare_kind(question):
    order = [k for k in SPECIALTIES if k not in ("hospital", "clinic", "doctor")]
    order += ["doctor", "hospital", "clinic"]
    for kind in order:
        pattern = SPECIALTIES[kind][0]
        if re.search(pattern, question, re.I):
            return kind
    return None


def is_booking_request(question):
    return bool(BOOKING.search(question))

def is_booking_followup(question):
    return is_booking_request(question) and bool(re.search(
        r"\b(?:them|these|those|this|that|one of|how can i book)\b", question, re.I))

def needs_booking_clarification(question):
    return is_booking_request(question) and not re.search(
        r"visa|passport|university|admission|immigration|attest|notary|ویزا|پاسپورٹ|داخلہ", question, re.I)

def needs_provider_clarification(question):
    return bool(re.search(r"\b(?:find|locate|recommend|search for)\s+(?:a\s+|an\s+)?"
                          r"(?:nearby\s+|local\s+)(?:service\s+)?(?:provider|professional)s?\b|"
                          r"مقامی\s*فراہم\s*کنندہ", question, re.I))


def healthcare_evidence(kind, name, tags):
    """Require a specialty in the source record, including clinic listings."""
    if kind not in SPECIALTIES:
        return False
    if kind in ("hospital", "clinic", "doctor"):
        return True
    if re.search(r"\b(?:salon|spa|shop|supplies|academy|school|training)\b", name, re.I):
        return False
    if kind == "specialist":
        clinical = (tags.get("healthcare") in ("doctor", "clinic", "hospital")
                    or tags.get("amenity") in ("doctors", "clinic", "hospital")
                    or bool(re.search(r"\b(?:dr\.?|doctor|medical|physician|clinic|hospital)\b", name, re.I)))
        if not clinical:
            return False
    evidence = " ".join(str(tags.get(k, "")) for k in
                        ("name", "name:en", "official_name", "description", "healthcare:speciality",
                         "speciality", "healthcare:specialty", "specialty"))
    return bool(re.search(SPECIALTIES[kind][2], name + " " + evidence, re.I))
