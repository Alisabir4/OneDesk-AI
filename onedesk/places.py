"""Optional Google Places Text Search. Results must not be persisted."""
from .discovery import DiscoveryError, _safe_url, distance_km
from .config import setting
from .healthcare import MAP_TERMS, SPECIALTIES, healthcare_evidence
from urllib.parse import urlencode
import httpx
import re

QUERY_NAMES = {
    "german": "German language institute", "english": "English language school",
    "french": "French language institute",
    "ielts": "IELTS preparation centre", "dermatology": "dermatologist",
    "dentist": "dentist", "doctor": "doctor", "pharmacy": "pharmacy",
    "government_hospital": "government hospital", "hospital": "hospital",
    "clinic": "clinic", "university": "university", "language_school": "language school",
    "training": "training centre", "government": "government office",
    "attestation": "document attestation office", "visa": "visa application centre",
    "career": "employment centre",
    "passport_office": "passport office", "notary": "notary",
    "translator": "translation service", "bank": "bank", "insurance": "insurance broker",
}
FIELD_MASK = ",".join("places." + f for f in (
    "id", "displayName", "formattedAddress", "location", "googleMapsUri",
    "nationalPhoneNumber", "websiteUri", "rating", "userRatingCount",
    "businessStatus", "attributions", "types", "addressComponents"))

ALTERNATIVES = {
    "german": ("German language courses", "Deutsch Sprachschule"),
    "english": ("English language courses", "English speaking academy"),
    "french": ("French language courses", "Alliance Française"),
    "ielts": ("IELTS registration centre", "IELTS preparation academy"),
    "dermatology": ("skin specialist", "dermatology clinic"),
    "government_hospital": ("public hospital", "government teaching hospital"),
}
EVIDENCE = {
    "german": r"german|deutsch|goethe|sprachschule",
    "english": r"english|angrezi|انگریزی",
    "french": r"french|français|francais|französisch|alliance française",
    "ielts": r"ielts",
    "dermatology": r"dermatolog|skin|haut(?:arzt|ärzt)",
    "government_hospital": r"government|public|district headquarters|tehsil headquarters|\bDHQ\b|\bTHQ\b|Mayo Hospital|Jinnah Hospital",
}
for specialty, terms in MAP_TERMS.items():
    QUERY_NAMES.setdefault(specialty, SPECIALTIES[specialty][1])
    EVIDENCE[specialty] = SPECIALTIES[specialty][2]

def relevant(kind, name, types):
    text = name.casefold()
    if kind in MAP_TERMS:
        tags = {"healthcare": "doctor" if "doctor" in types else
                "clinic" if "medical_clinic" in types else "hospital" if "hospital" in types else ""}
        return healthcare_evidence(kind, name, tags)
    if kind == "doctor":
        return (not any(t in types for t in ("hospital", "medical_clinic", "pharmacy"))
                and not re.search(r"hospital|clinic|pharmacy|laborator", text)
                and ("doctor" in types or bool(re.search(r"\bdr\.?\s|doctor|physician", text))))
    if kind == "government":
        return (not re.search(r"hospital|school|university|clinic|museum|library|pharmacy|bank", text)
                and bool(re.search(r"government|municipal|council|commission|secretariat|"
                                   r"district office|administration|ministry|department|authority|town hall", text))
                and ("local_government_office" in types or "government_office" in types))
    if kind in ("german", "english", "french", "ielts"):
        education = (any(t in types for t in ("school", "university", "educational_institution", "language_school"))
                     or bool(re.search(r"school|academy|institute|centre|center|language|goethe", text)))
        return education and not re.search(r"cafe|restaurant|hotel|spa", text)
    if kind == "dermatology":
        return not re.search(r"beauty salon|spa|hair salon", text) and (
            any(t in types for t in ("doctor", "hospital", "health", "medical_clinic")) or
            bool(re.search(r"dermatolog|skin clinic|skin hospital|skin specialist", text)))
    if kind == "government_hospital":
        return "hospital" in text or bool(re.search(r"\b(?:dhq|thq)\b", text))
    expected = {"hospital": "hospital", "clinic": "doctor", "doctor": "doctor", "dentist": "dentist",
                "pharmacy": "pharmacy", "university": "university", "bank": "bank"}
    return kind not in expected or expected[kind] in types or expected[kind] in text


def search_places(intent, language_code="en", center=None):
    key = setting("GOOGLE_PLACES_API_KEY")
    if not key:
        raise DiscoveryError("Google Places is not configured.")
    if not intent.get("city") or not intent.get("country"):
        raise DiscoveryError("Select a country and city to search.")
    location = ", ".join(filter(None, (intent.get("locality"), intent["city"], intent["country"])))
    kind = intent["kind"]
    terms = (QUERY_NAMES[kind], *ALTERNATIVES.get(kind, ()))
    try:
        results, seen = [], set()
        for term in terms:
            body = {"textQuery": term + " in " + location, "languageCode": language_code,
                    "pageSize": 20, "rankPreference": "RELEVANCE"}
            if center:
                body["locationBias"] = {"circle": {"center": {"latitude": center[0], "longitude": center[1]},
                    "radius": min(intent.get("radius", 30000), 50000)}}
            response = httpx.post("https://places.googleapis.com/v1/places:searchText",
                headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELD_MASK}, json=body, timeout=25)
            response.raise_for_status()
            places = response.json().get("places", [])
            if not isinstance(places, list):
                raise ValueError("Invalid response")
            for p in places:
                name = p.get("displayName", {}).get("text")
                maps = _safe_url(p.get("googleMapsUri", ""))
                if not name or not maps or not p.get("id") or p["id"] in seen or p.get("businessStatus") in ("CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"):
                    continue
                if kind in EVIDENCE and not re.search(EVIDENCE[kind], name, re.I):
                    continue
                if not relevant(kind, name, p.get("types", [])):
                    continue
                address = p.get("formattedAddress", "")
                components = p.get("addressComponents", [])
                cities = [c.get("longText", "") for c in components if "locality" in c.get("types", [])]
                point = p.get("location", {})
                lat, lon = point.get("latitude"), point.get("longitude")
                distance = distance_km(*center, lat, lon) if center and lat is not None and lon is not None else None
                if distance is not None and distance > intent.get("radius", 30000) / 1000:
                    continue
                if distance is None and not re.search(r"\b" + re.escape(intent["city"]) + r"\b", address, re.I):
                    continue
                seen.add(p["id"])
                results.append({
                "id": p["id"], "name": name, "address": p.get("formattedAddress", ""),
                "phone": p.get("nationalPhoneNumber", ""), "website": _safe_url(p.get("websiteUri", "")),
                "booking": "", "source": maps,
                "directions": "https://www.google.com/maps/dir/?" + urlencode({
                    "api": 1, "destination": name, "destination_place_id": p["id"]}),
                "services": ", ".join(p.get("types", [])), "rating": p.get("rating"),
                "review_count": p.get("userRatingCount"), "attributions": p.get("attributions", []),
                "source_type": "google", "source_name": "Google Places",
                "city": cities[0] if cities else "",
                "location_label": cities[0] if cities else (intent["city"] if distance is None else "Near " + intent["city"]),
                "distance_km": round(distance, 2) if distance is not None else None,
                })
            if len(results) >= 3:
                break
        return results[:12]
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError) as error:
        raise DiscoveryError("Google Places could not complete the search. Check its API configuration or choose OpenStreetMap.") from error
