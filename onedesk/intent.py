"""Local question interpretation for catalog guidance."""
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache

WORDS = {
    "visas": "visa", "passports": "passport", "certificates": "certificate",
    "documents": "document", "licence": "license", "licences": "license",
    "licenses": "license", "renewal": "renew", "renewing": "renew",
    "renewed": "renew", "scholarships": "scholarship", "jobs": "job",
    "applications": "application", "certifications": "certification",
    "permits": "permit", "records": "record", "requirements": "requirement",
    "degrees": "degree", "transcripts": "transcript", "appointments": "appointment",
    "claims": "claim", "policies": "policy", "courses": "course",
}
STOP = set("a an the i me my mine you your we our it its this that these those do does did can could would should is are was be to for of in on at from with and or about how what where when why want need get help please some any have has am apply applying obtain find know tell information guide service services".split())


def terms(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return tuple(WORDS.get(word, word) for word in re.findall(r"[^\W_]+", normalized))


def contains_phrase(question_words, phrase_words):
    size = len(phrase_words)
    return bool(size) and any(question_words[i:i + size] == phrase_words
                              for i in range(len(question_words) - size + 1))


@lru_cache(maxsize=1)
def catalog_index(catalog, alias_items):
    aliases = dict(alias_items)
    entries = []
    counts = Counter()
    for service in catalog:
        phrases = tuple(terms(p) for p in (service.name, *aliases.get(service.name, ())))
        vocabulary = set().union(*(set(p) for p in phrases)) - STOP
        counts.update(vocabulary)
        entries.append((service.id, phrases, vocabulary))
    return entries, counts


def rank_services(question, catalog, aliases):
    entries, counts = catalog_index(tuple(catalog), tuple((k, tuple(v)) for k, v in aliases.items()))
    words = terms(question)
    query = set(words) - STOP
    ranked = []
    for sid, phrases, vocabulary in entries:
        exact = max((len(p) for p in phrases if contains_phrase(words, p)), default=0)
        overlap = query & vocabulary
        weight = sum(math.log(1 + len(entries) / counts[w]) for w in overlap)
        if exact or weight:
            ranked.append((sid, exact, weight))
    return sorted(ranked, key=lambda item: (item[1], item[2]), reverse=True)


def question_focus(question):
    q = question.casefold()
    groups = (
        ("missing", ("missing", "don't have", "do not have", "lost my", "not have", "gum ho", "nahi hai", "گم", "نہیں ہے")),
        ("fees", ("fee", "cost", "charge", "how much", "kitne", "فیس", "قیمت")),
        ("time", ("how long", "processing time", "kitna waqt", "کتنا وقت")),
        ("tracking", ("track", "status", "progress", "حالت")),
        ("eligibility", ("eligible", "eligibility", "qualify", "who can", "اہلیت")),
        ("documents", ("document", "checklist", "paperwork", "papers", "kon se", "kaun se", "kaghazat", "dastavez", "کاغذات", "دستاویز")),
        ("sources", ("official website", "official link", "portal", "website", "لنک")),
        ("visit", ("appointment", "physical visit", "in person", "book a visit")),
        ("steps", ("how do", "how can", "how to", "apply", "application process", "procedure", "kaise", "کیسے")),
    )
    return next((focus for focus, phrases in groups if any(p in q for p in phrases)), "general")
