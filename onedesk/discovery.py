"""Local provider discovery from OpenStreetMap's Overpass API.

Only mapped fields are presented as facts. Public Overpass is best effort and
may have incomplete or outdated coverage.
"""
from functools import lru_cache
import json
import math
import re
import time
from urllib.parse import urlencode, urlparse

import httpx
import pycountry
from .healthcare import MAP_TERMS, SPECIALTIES, healthcare_evidence, healthcare_kind, is_booking_request

OVERPASS = "https://overpass-api.de/api/interpreter"
SOURCE = "https://www.openstreetmap.org"

# Match specific services before general provider types.
RULES = (
    ("ielts", r"\bielts\b", ("language_school", "training")),
    ("german", r"\bgerman\b|deutsch|جرمن|جرمنی", ("language_school", "training")),
    ("english", r"\benglish\b|انگریزی|انگلش", ("language_school", "training")),
    ("french", r"\bfrench\b|français|francais|französisch|فرانسیسی", ("language_school", "training")),
    ("dermatology", r"dermatolog|skin (?:doctor|specialist|clinic)|haut(?:arzt|ärzt)|dermatologue|جلد کے|ماہر جلد", ("dermatology",)),
    ("dentist", r"dentist|dental clinic|zahnarzt|dentiste|دندان", ("dentist",)),
    ("pharmacy", r"pharmacy|pharmacie|apotheke|دواخانہ", ("pharmacy",)),
    ("attestation", r"attest|apostille|تصدیق|تصدیقات", ("attestation",)),
    ("passport_office", r"passport (?:office|centre|center)|passamt|bureau des passeports|پاسپورٹ دفتر", ("passport_office",)),
    ("notary", r"notary|notaire|notar(?:iat|arzt)|نوٹری", ("notary",)),
    ("translator", r"translation (?:office|service|centre|center)|translator|traducteur|übersetzungsbüro", ("translator",)),
    ("visa", r"visa (?:centre|center|office)|visazentrum|centre (?:de )?visa|ویزا مرکز", ("visa",)),
    ("government_hospital", r"government hospital|public hospital|govt\.? hospital|staatlich.*krankenhaus|hôpital public|سرکاری ہسپتال", ("government_hospital",)),
    ("hospital", r"hospital|krankenhaus|hôpital|hospitales|ہسپتال|اسپتال", ("hospital",)),
    ("clinic", r"\bclinic\b|\bklinik\b|clinique|کلینک", ("clinic",)),
    ("doctor", r"\bdoctor\b|physician|arzt|médecin|ڈاکٹر", ("doctor",)),
    ("university", r"universit|universität|université|یونیورسٹی", ("university",)),
    ("language_school", r"language (?:school|cent(?:re|er)|institute|course)|sprachschule|école de langues|institut de langues|زبان.*(?:ادارہ|کورس)|zaban|language course", ("language_school",)),
    ("training", r"training (?:cent(?:re|er)|institute)|training course|bildungszentrum|centre de formation", ("training",)),
    ("government", r"government office|public office|government services|behörd|bureau administratif|سرکاری دفتر", ("government",)),
    ("career", r"career (?:cent(?:re|er)|service)|job cent(?:re|er)|employment office|arbeitsagentur", ("career",)),
    ("bank", r"\bbank\b|banque|بینک", ("bank",)),
    ("insurance", r"insurance (?:office|agent|broker)|versicherung|agence d.assurance", ("insurance",)),
)

TAGS = {
    "language_school": ('["amenity"="language_school"]', '["school"="language"]'),
    "training": ('["office"="educational_institution"]', '["amenity"="training"]'),
    "hospital": ('["amenity"="hospital"]', '["healthcare"="hospital"]'),
    "government_hospital": ('["amenity"="hospital"]', '["healthcare"="hospital"]'),
    "dermatology": ('["healthcare:speciality"~"dermatology|dermatologist",i]', '["healthcare"="doctor"]["speciality"~"dermatology",i]'),
    "dentist": ('["amenity"="dentist"]', '["healthcare"="dentist"]'),
    "pharmacy": ('["amenity"="pharmacy"]', '["healthcare"="pharmacy"]'),
    "doctor": ('["amenity"="doctors"]', '["healthcare"="doctor"]'),
    "clinic": ('["amenity"="clinic"]', '["healthcare"="clinic"]'),
    "university": ('["amenity"="university"]',),
    "government": ('["office"="government"]', '["amenity"="townhall"]'),
    "attestation": ('["office"="government"]', '["amenity"="courthouse"]'),
    "visa": ('["office"="government"]', '["office"="visa"]'),
    "career": ('["office"="employment_agency"]', '["amenity"="employment_centre"]'),
    "passport_office": ('["office"="government"]',),
    "notary": ('["office"="notary"]',),
    "translator": ('["office"="translator"]',),
    "bank": ('["amenity"="bank"]',),
    "insurance": ('["office"="insurance"]',),
}
for specialty, terms in MAP_TERMS.items():
    if specialty != "dermatology":
        TAGS[specialty] = (f'["healthcare:speciality"~"{terms}",i]',
                           f'["speciality"~"{terms}",i]')
    TAGS[specialty] += (f'["healthcare:specialty"~"{terms}",i]', f'["specialty"~"{terms}",i]')

NAME_PATTERNS = {
    "ielts": r"ielts", "german": r"german|deutsch|goethe",
    "english": r"\benglish\b|angrezi|انگریزی|انگلش", "attestation": r"attest|apostille|hec|foreign affairs",
    "french": r"french|français|francais|französisch|francophone",
    "visa": r"visa|vfs|consulat|embassy",
    "passport_office": r"passport|passamt",
}
COUNTRY_HINTS = {"pakistan": "Pakistan", "پاکستان": "Pakistan", "uk": "United Kingdom",
                 "usa": "United States"}
CITY_HINTS = {"wazirabad": "Wazirabad", "wazir abad": "Wazirabad", "لاہور": "Lahore",
              "lahore": "Lahore",
              "وزیرآباد": "Wazirabad", "وزیر آباد": "Wazirabad"}


def location_from_text(question):
    q = question.casefold()
    explicit_city = next((name for alias, name in CITY_HINTS.items() if alias in q), "")
    explicit_country = next((name for alias, name in COUNTRY_HINTS.items()
                             if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", q)), "")
    if not explicit_country:
        from .assistant import country_in_text
        explicit_country = country_in_text(question)
    if not explicit_city:
        # Capture a named location after common prepositions, stopping at punctuation.
        match = re.search(r"(?:\b(?:in der stadt|in|near|from|bei|en|cerca de|près de|what about)|(?<!\w)à)\s+([A-ZÀ-ÖØ-Þ][\w .'-]{1,55}?)(?=[,.?!;]|\s+(?:for|with|under|that|and|city|please|pour|mein|mein[e]?)\b|$)", question)
        if match:
            candidate = match.group(1).strip()
            if candidate.casefold() not in {"my city", "the city", "pakistan", "germany", "france"} and candidate != explicit_country:
                explicit_city = candidate
    if explicit_city in CITY_HINTS.values() and not explicit_country:
        explicit_country = "Pakistan"
    return explicit_city, explicit_country


def conversation_context(history):
    """Recover the last search and any more recent explicit home location."""
    location = {}
    for turn in reversed(history):
        if turn.get("discovery"):
            intent = dict(turn["discovery"]["intent"])
            if intent.get("requested_city"):
                intent["city"] = intent["requested_city"]
                intent.pop("requested_city", None)
            return {**intent, **location}
        question = turn.get("question", "")
        if not location and re.search(r"\b(?:i live in|i am from|i'm from|my city is|mein rehta|main rehta)\b|میں رہتا|میں رہتی", question, re.I):
            city, country = location_from_text(question)
            if city:
                location = {"city": city, "locality": ""}
                if country:
                    location["country"] = country
    return location or None


def extract_intent(question, country="", city="", locality="", previous=None):
    q = question.casefold()
    matches = [(kind, pattern) for kind, pattern, _ in RULES if re.search(pattern, q, re.I)
               and (kind not in ("english", "german", "french") or
                    re.search(r"language|course|class|institute|cent(?:re|er)|school|lernen|sprach|cours|زبان|کورس|ادار|seekh|sikh", q))]
    # Specific hospital ownership must take precedence over a general hospital match.
    health_kind = healthcare_kind(question)
    if re.search(r"government hospital|public hospital|govt\.? hospital|hôpital public|سرکاری ہسپتال", q):
        kind = "government_hospital"
    elif health_kind:
        kind = health_kind
    elif is_booking_request(question) and (previous or {}).get("category") == "healthcare":
        kind = previous.get("kind")
    elif matches:
        kind = matches[0][0]
    else:
        kind = None
    explicit_city, explicit_country = location_from_text(question)
    prev = previous or {}
    follow = bool(re.search(r"\b(nearby|closer|there|those|these|more|same city|another|them|their|wider|expand|what about|and in)\b|وہاں|مزید|اور قریب", q))
    if explicit_city and (previous or {}).get("category") == "healthcare" and not matches and not health_kind:
        follow = True
    if re.search(r"\b(documents?|requirements?|eligibility|fees?|costs?|process|passport|application|timelines?)\b", q) and not kind:
        follow = False
    seeking = bool(re.search(r"\b(find|near|nearby|recommend|where|need|looking|search|mujhe|chahiye|suche|cherche|trouver)\b|بتائیں|چاہیے|تلاش", q))
    if kind and not (health_kind or seeking or explicit_city or follow or
                     (is_booking_request(question) and (previous or {}).get("category") == "healthcare") or
                     re.search(r"cent(?:re|er)|institute|school|course|sprachschule|institut|کورس|ادار", q)):
        return None
    if not kind and follow:
        kind = prev.get("kind")
    if not kind:
        return None
    if kind in SPECIALTIES:
        tags = (kind,)
    elif kind in ("ielts", "german", "english"):
        tags = ("language_school", "training")
    else:
        tags = next(t for k, _, t in RULES if k == kind)
    if explicit_city and explicit_city != city and not explicit_country:
        # A newly named city should not inherit a previous city's locality.
        locality = ""
    resolved_city = explicit_city or prev.get("city") or city
    resolved_country = explicit_country or prev.get("country") or country
    if resolved_city in CITY_HINTS.values():
        resolved_country = explicit_country or "Pakistan"
    budget = re.search(r"(?:budget|under|below|up to|بجٹ)\s*(?:of\s*)?([\w$€£,]+(?:\s*[\d,]+)?)", question, re.I)
    area = re.search(r"\b(?:area of|locality of|near the area of|in the area of)\s+([\w -]{2,60})(?:[,.?!]|$)", question, re.I)
    return {"route": "LOCAL_SERVICE_DISCOVERY", "kind": kind, "tags": list(tags), "country": resolved_country,
            "category": "healthcare" if kind in SPECIALTIES or kind == "government_hospital" else "local_services",
            "provider_type": SPECIALTIES[kind][1] if kind in SPECIALTIES else kind,
            "booking_requested": is_booking_request(question),
            "city": resolved_city, "locality": area.group(1).strip() if area else (locality or (prev.get("locality", "") if not explicit_city else "")),
            "budget": budget.group(1) if budget else prev.get("budget", ""),
            "preferences": question[:300], "radius": 50000 if re.search(r"expand|wider|larger radius", q) else 30000}


class DiscoveryError(Exception):
    pass


def country_code(name):
    if not name:
        return ""
    aliases = {"United Kingdom": "GB", "United States": "US"}
    if name in aliases:
        return aliases[name]
    try:
        return pycountry.countries.lookup(name).alpha_2
    except LookupError:
        return ""


def _query(query):
    try:
        response = httpx.post(OVERPASS, data={"data": query},
                              headers={"User-Agent": "OneDeskAI/1.0 local-service-discovery"},
                              timeout=httpx.Timeout(22, connect=6))
        response.raise_for_status()
        data = response.json()
        if data.get("remark"):
            raise DiscoveryError("The map search timed out or returned incomplete data. Please try again.")
        return data.get("elements", [])
    except (httpx.HTTPError, ValueError, TypeError) as error:
        raise DiscoveryError("The map search is unavailable. Please try again later.") from error


def _quote(value):
    return json.dumps(value, ensure_ascii=False)


def _point(element):
    point = element.get("center", element)
    return point.get("lat"), point.get("lon")


def distance_km(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    dlat, dlon = b - a, math.radians(lon2 - lon1)
    h = math.sin(dlat / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(dlon / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


def _safe_url(value):
    try:
        p = urlparse(value)
        return value if p.scheme in ("http", "https") and p.hostname and not p.username else ""
    except ValueError:
        return ""


@lru_cache(maxsize=256)
def resolve_city(city, country, cache_bucket):
    code = country_code(country)
    if not city or not code or len(city) > 80:
        raise DiscoveryError("Select a country and city to search.")
    value = _quote(city)
    query = (f'[out:json][timeout:15];area["ISO3166-1"="{code}"]->.country;'
             f'(nwr(area.country)["name"={value}]["place"];'
             f'nwr(area.country)["name:en"={value}]["place"];);out center tags 60;')
    candidates = []
    for element in _query(query):
        tags = element.get("tags", {})
        lat, lon = _point(element)
        if lat is not None and lon is not None:
            priority = {"city": 0, "town": 1, "village": 2, "suburb": 3, "locality": 4}.get(tags.get("place"), 9)
            candidates.append((priority, -(int(tags.get("population", "0")) if tags.get("population", "0").isdigit() else 0), lat, lon))
    if not candidates:
        raise DiscoveryError("The city could not be located in the selected country. Check its spelling or choose another city.")
    candidates.sort()
    # Do not silently choose between equally ranked, distinct places.
    best = candidates[0]
    if any(c[:2] == best[:2] and distance_km(best[2], best[3], c[2], c[3]) > 15 for c in candidates[1:]):
        raise DiscoveryError("Several places share this city name. Please specify a more precise locality.")
    return best[2], best[3]


def _match(kind, tags):
    name = " ".join(str(tags.get(k, "")) for k in ("name", "name:en", "official_name"))
    evidence = name + " " + " ".join(str(tags.get(k, "")) for k in ("description", "course", "education"))
    if kind in MAP_TERMS:
        return healthcare_evidence(kind, name, tags)
    if kind == "doctor":
        institution = re.search(r"hospital|clinic|pharmacy|laborator|hospital|کلینک|ہسپتال", name, re.I)
        person = re.search(r"\bdr\.?\s|\bdoctor\b|\bphysician\b|arzt|médecin|ڈاکٹر", name, re.I)
        return bool(person and not institution and tags.get("amenity") not in ("hospital", "clinic")
                    and tags.get("healthcare") not in ("hospital", "clinic"))
    if kind == "government":
        unrelated = re.search(r"hospital|school|university|clinic|museum|library|park|pharmacy|bank", name, re.I)
        administrative = re.search(r"government|municipal|town hall|council|commission|secretariat|secretariat|"
                                   r"district office|deputy commissioner|administration|government office|"
                                   r"government department|ministry|department|bureau|authority|"
                                   r"سرکاری دفتر|محکمہ|وزارت", name, re.I)
        return bool(not unrelated and administrative and
                    (tags.get("office") == "government" or tags.get("amenity") == "townhall"))
    if kind in NAME_PATTERNS and not re.search(NAME_PATTERNS[kind], evidence, re.I):
        return False
    if kind in ("english", "german", "french", "ielts"):
        # A name such as "English Tea House" is not an education provider.
        education = (tags.get("amenity") in ("language_school", "training", "school", "university")
                     or tags.get("school") == "language" or tags.get("office") == "educational_institution"
                     or bool(re.search(r"school|institute|academy|cent(?:re|er)|college|university|language|training|ielts|goethe", name, re.I)))
        if not education or re.search(r"restaurant|cafe|tea house|hotel", name, re.I):
            return False
    if kind == "government_hospital":
        designation = bool(re.search(r"government|public|district headquarters|tehsil headquarters|\bDHQ\b|\bTHQ\b", name, re.I))
        hospital_name = bool(re.search(r"hospital|health cent(?:re|er)|\bDHQ\b|\bTHQ\b", name, re.I))
        return designation or (hospital_name and (tags.get("operator:type") in ("government", "public")
                                                   or tags.get("ownership") == "public"))
    if kind == "dermatology":
        return bool(re.search(r"dermatolog|skin (?:clinic|hospital|centre|center)|haut(?:arzt|ärzt)|جلد", name, re.I)
                    or re.search(r"dermatolog", tags.get("healthcare:speciality", "") + tags.get("speciality", ""), re.I))
    if kind == "attestation":
        return bool(re.search(NAME_PATTERNS[kind], name, re.I))
    if kind == "visa":
        return bool(re.search(NAME_PATTERNS[kind], name, re.I))
    return True


@lru_cache(maxsize=256)
def _search(kind, city, country, radius, locality, cache_bucket):
    lat, lon = resolve_city(city, country, cache_bucket)
    if locality:
        local_lat, local_lon = resolve_city(locality, country, cache_bucket)
        if distance_km(lat, lon, local_lat, local_lon) > 40:
            raise DiscoveryError("The locality does not appear to be near the selected city.")
        lat, lon = local_lat, local_lon
    types = ((kind,) if kind in MAP_TERMS else
             ("language_school", "training") if kind in ("ielts", "german", "english", "french")
             else next(t for k, _, t in RULES if k == kind))
    filters = tuple(dict.fromkeys(f for t in types for f in TAGS[t]))
    specific_language = kind in ("ielts", "german", "english", "french")
    patterns = {
        "german": "german|deutsch|goethe|sprachschule",
        "english": "english|angrezi|انگریزی|انگلش",
        "french": "french|français|francais|französisch",
        "ielts": "ielts",
    }
    clauses = ""
    for f in filters:
        if specific_language:
            pattern = _quote(patterns[kind])
            for field in ("name", "name:en", "description"):
                clauses += f'nwr(around:{radius},{lat:.6f},{lon:.6f}){f}["{field}"~{pattern},i];'
        else:
            clauses += f'nwr(around:{radius},{lat:.6f},{lon:.6f}){f};'
    if kind in NAME_PATTERNS or kind in MAP_TERMS:
        expanded = {
            "german": "german|deutsch|goethe|sprachschule|language academy|language centre|language center",
            "english": "english|language academy|language centre|language center",
            "french": "french|français|francais|französisch|alliance française|language academy|language centre",
            "ielts": "ielts|language academy|language centre|language center",
            "dermatology": "dermatolog|skin clinic|skin hospital|skin specialist|hautartzt",
        }
        pattern = patterns.get(kind) or MAP_TERMS.get(kind) or expanded.get(kind, NAME_PATTERNS.get(kind, ""))
        for tag in ("name", "name:en", "description"):
            clauses += f'nwr(around:{radius},{lat:.6f},{lon:.6f})["{tag}"~{_quote(pattern)},i];'
    elements = _query(f'[out:json][timeout:15];({clauses});out center tags 500;')
    results = []
    for e in elements:
        tags = e.get("tags", {})
        name = tags.get("name:en") or tags.get("name")
        a, b = _point(e)
        if not name or a is None or b is None or not _match(kind, tags):
            continue
        if e.get("type") not in ("node", "way", "relation"):
            continue
        address = ", ".join(str(tags[k]) for k in ("addr:housenumber", "addr:street", "addr:suburb", "addr:city", "addr:postcode") if tags.get(k))
        website = _safe_url(tags.get("contact:website") or tags.get("website") or "")
        booking = _safe_url(tags.get("booking:website") or "")
        source = f"{SOURCE}/{e['type']}/{e['id']}"
        results.append({"id": f"{e['type']}/{e['id']}", "name": name, "address": address,
                        "city": tags.get("addr:city", ""), "phone": tags.get("contact:phone") or tags.get("phone", ""),
                        "website": website, "booking": booking, "source": source,
                        "lat": a, "lon": b, "distance_km": round(distance_km(lat, lon, a, b), 2),
                        "services": (tags.get("healthcare:speciality") or tags.get("speciality")
                                     or tags.get("healthcare:specialty") or tags.get("specialty") or ""),
                        "clinic": tags.get("healthcare:clinic") or "",
                        "qualifications": tags.get("qualification") or tags.get("doctor:qualification") or "",
                        "opening_hours": tags.get("opening_hours") or "",
                        "directions": "https://www.openstreetmap.org/directions?" + urlencode({"to": f"{a},{b}"}),
                        "public_evidence": kind == "government_hospital", "source_type": "osm",
                        "location_label": tags.get("addr:city") or "Near " + city + " (city boundary unconfirmed)"})
    # Deduplicate nearby mapped nodes and building outlines representing one place.
    results.sort(key=lambda r: (0 if r["city"].casefold() == city.casefold() else 1,
                                r["distance_km"] + 0.25 * sum(not r[k] for k in ("address", "phone", "website")),
                                r["distance_km"]))
    unique = []
    for r in results:
        if any(r["name"].casefold() == x["name"].casefold() and
               distance_km(r["lat"], r["lon"], x["lat"], x["lon"]) < 0.5 for x in unique):
            continue
        unique.append(r)
    return unique[:12]


def search_providers(intent):
    bucket = int(time.time() // 1800)
    return list(_search(intent["kind"], intent["city"], intent["country"], intent.get("radius", 30000),
                        intent.get("locality", ""), bucket))


def explain_providers(intent, providers, language, source="osm"):
    """Ask Groq to select evidence-backed reason codes. Facts stay source supplied."""
    from .config import setting
    reasons = {}
    for p in providers[:12]:
        source_type = p.get("source_type", source) if source == "combined" else source
        allowed = (["search_relevance"] if source_type == "google" else
                   ["directory_listed"] if source_type == "directory" else ["mapped_location", "service_match"])
        if source_type == "osm" and p.get("services") and intent["kind"] == "dermatology":
            allowed.append("specialty_listed")
        if source_type == "osm" and p.get("public_evidence"):
            allowed.append("public_designation")
        pattern = NAME_PATTERNS.get(intent["kind"])
        if pattern and re.search(pattern, p["name"], re.I):
            allowed.append("name_match")
        if p["website"]:
            allowed.append("website_listed")
        if p["phone"]:
            allowed.append("phone_listed")
        reasons[p["id"]] = allowed
    key = setting("GROQ_API_KEY")
    if key and providers:
        try:
            response = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + key},
                json={"model": setting("GROQ_MODEL", "llama-3.3-70b-versatile"),
                      "response_format": {"type": "json_object"},
                      "messages": [
                        {"role": "system", "content": "Select the most relevant allowed reason codes for each provider. Return JSON {\"reasons\": {\"provider_id\": [\"code\"]}}. Use only codes supplied for that ID. Do not add names or facts."},
                        {"role": "user", "content": json.dumps({"service": intent["kind"], "language": language,
                          "providers": [{**{k: p[k] for k in ("id", "name", "source", "services", "clinic",
                              "qualifications", "experience_years", "consultation_hours", "opening_hours",
                              "distance_km") if p.get(k) is not None},
                                         "allowed": reasons[p["id"]]} for p in providers[:12]]}, ensure_ascii=False)}]},
                timeout=20)
            response.raise_for_status()
            selected = json.loads(response.json()["choices"][0]["message"]["content"])["reasons"]
            if isinstance(selected, dict):
                for pid, codes in selected.items():
                    if pid in reasons and isinstance(codes, list):
                        valid = [c for c in codes if isinstance(c, str) and c in reasons[pid]]
                        if valid:
                            reasons[pid] = valid
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            pass
    return reasons
