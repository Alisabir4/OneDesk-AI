"""Streamlit presentation of mapped local providers."""
import pandas as pd
import hashlib
import json
import re
from .i18n import localized_streamlit as st
from pathlib import Path
from uuid import uuid4

from .discovery import DiscoveryError, explain_providers, search_providers
from .i18n import tr
from .i18n import LANGUAGES
from .config import setting
from .places import search_places
from .healthcare import SPECIALTIES

SERVICE_TYPES = {
    "German language institute": "german", "English language centre": "english",
    "French language institute": "french",
    "IELTS centre": "ielts", "Dermatologist": "dermatology",
    "Dentist": "dentist", "Doctor": "doctor", "Pharmacy": "pharmacy",
    "Government hospital": "government_hospital", "Hospital": "hospital",
    "Clinic": "clinic", "University": "university", "Language school": "language_school",
    "Training centre": "training", "Government office": "government",
    "Document attestation office": "attestation", "Visa centre": "visa",
    "Career or employment centre": "career",
    "Passport office": "passport_office", "Notary": "notary", "Translation service": "translator",
    "Bank": "bank", "Insurance office": "insurance",
}
SERVICE_TYPES.update({label: kind for kind, (_, label, _) in SPECIALTIES.items()
                      if kind not in ("doctor", "hospital", "clinic", "dermatology", "dentist")})

REASONS = {
    "mapped_location": "Mapped near the requested location.",
    "service_match": "The map tags or name match the requested provider type.",
    "search_relevance": "The search provider returned this listing for your requested service and location. Confirm availability directly.",
    "directory_listed": "The linked directory lists this provider for the requested service.",
    "specialty_listed": "The map record lists a relevant specialty. Confirm current availability directly.",
    "public_designation": "The map record identifies this as a public or government hospital.",
    "name_match": "The provider name matches the requested service keyword. Confirm the specific service directly.",
    "website_listed": "A website is listed by the source.",
    "phone_listed": "A phone number is listed by the source.",
}

def selection_key(key, intent, providers):
    """Give each ordered result set its own widget state."""
    identity = [intent, [p["id"] for p in providers]]
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]
    return "provider_select_" + key + "_" + digest

def mapped_points(providers):
    points = []
    for i, p in enumerate(providers):
        # Google listings require a Google map when mapped.
        if p.get("source_type") == "google":
            continue
        if p.get("source_type") == "directory" and not p.get("coordinate_source"):
            continue
        lat, lon = p.get("lat"), p.get("lon")
        if (isinstance(lat, (int, float)) and isinstance(lon, (int, float))
                and -90 <= lat <= 90 and -180 <= lon <= 180):
            points.append((i, p))
    return points

def telephone_target(phone):
    number = re.sub(r"[^0-9+]", "", phone)
    return "tel:" + number if re.fullmatch(r"\+?[0-9]{5,15}", number) else ""

def location_text(value):
    match = re.fullmatch(r"Near (.+) \(city boundary unconfirmed\)", value or "")
    if match:
        return tr("Near") + " " + match[1] + " · " + tr("City boundary unconfirmed")
    match = re.fullmatch(r"(.+) \(nearby city\)", value or "")
    return match[1] + " · " + tr("Nearby city") if match else value

def warning_text(value):
    if value.endswith(" source unavailable"):
        return value.removesuffix(" source unavailable") + " · " + tr("Source unavailable")
    return tr(value)

def remember_discovery(result):
    """Keep Google content in the current session only, never in workspace storage."""
    if result.get("provider") != "google" and not result.get("contains_google"):
        return result
    token = uuid4().hex
    st.session_state["places_" + token] = result
    return {"intent": result["intent"], "provider": result["provider"], "session_token": token,
            "contains_google": True}


def restore_discovery(stored):
    if stored.get("session_token"):
        return st.session_state.get("places_" + stored.get("session_token", ""))
    return stored


def run_discovery(intent, language, provider=None):
    provider = provider or "combined"
    try:
        if provider == "combined":
            from .search import combined_search
            code = LANGUAGES.get(language, ("EN", ""))[0].lower()
            return combined_search(intent, language, "zh-CN" if code == "zh" else code,
                                   use_google=bool(setting("GOOGLE_PLACES_API_KEY")))
        if provider == "directory":
            from .directories import search_directories
            providers, failures = search_directories(intent)
            return {"intent": intent, "providers": providers, "provider": "directory",
                    "reasons": {p["id"]: ["directory_listed"] for p in providers}, "source_warnings": failures}
        if provider == "google":
            code = LANGUAGES.get(language, ("EN", ""))[0].lower()
            providers = search_places(intent, "zh-CN" if code == "zh" else code)
            reasons = explain_providers(intent, providers, language, source="google") if providers else {}
            return {"intent": intent, "providers": providers, "reasons": reasons, "provider": "google"}
        providers = search_providers(intent)
        reasons = explain_providers(intent, providers, language) if providers else {}
        return {"intent": intent, "providers": providers, "reasons": reasons, "provider": "osm"}
    except DiscoveryError as error:
        return {"intent": intent, "providers": [], "reasons": {}, "error": str(error), "provider": provider}


def show_discovery(result, key):
    intent = result["intent"]
    providers = result.get("providers", [])
    if result.get("needs_location"):
        st.info(tr("Please provide the city and country for the provider search."))
        return
    if intent.get("requested_city"):
        st.caption(tr("Nearby city search") + " · " + intent.get("city", "") + " · "
                   + tr("Requested city") + " · " + intent["requested_city"])
    google = result.get("provider") == "google"
    if google:
        logo = Path(__file__).with_name("assets") / "google_maps_white.png"
        st.image(str(logo), width=100)
    elif result.get("provider") == "osm":
        st.caption(tr("Source: OpenStreetMap contributors") + " · https://www.openstreetmap.org/copyright")
    if result.get("provider") == "combined" and not result.get("google_configured"):
        st.caption(tr("Google Places is not configured. Searching OpenStreetMap and available provider directories."))
    for warning in result.get("source_warnings", []):
        st.caption(tr("Search limitation") + " · " + warning_text(warning))
    if result.get("error"):
        st.warning(tr(result["error"]))
        return
    if not providers:
        st.info(tr("No verified matching providers were found in this search area. Expand the radius or search a nearby city."))
        return
    if len(providers) < 3:
        st.caption(tr("Fewer than three matching mapped providers were found."))
    st.caption(tr("Source records may be incomplete or outdated. Confirm services and contact details directly."))
    chosen = st.selectbox(tr("Select a provider"), list(range(len(providers))),
                          format_func=lambda i: providers[i]["name"], key=selection_key(key, intent, providers))
    mapped = mapped_points(providers)
    if chosen not in {i for i, _ in mapped}:
        st.caption(tr("The selected provider cannot be shown on this map."))
    if mapped:
        st.caption(tr("Map markers use coordinates supplied by the listed sources."))
        frame = pd.DataFrame([{"lat": p["lat"], "lon": p["lon"],
                           "color": [255, 160, 35] if i == chosen else [70, 160, 220]}
                          for i, p in mapped])
        st.map(frame, latitude="lat", longitude="lon", color="color", zoom=11)
    if any(p.get("source_type") != "google" and i not in {n for n, _ in mapped}
           for i, p in enumerate(providers)):
        st.caption(tr("Some providers have no verified coordinates and cannot be shown on the map."))
    if any(p.get("source_type") == "google" for p in providers):
        st.caption(tr("Google listings can be opened using their directions and source links."))

    def card(p):
        with st.container(border=True):
            st.subheader(p["name"])
            source_type = p.get("source_type", "google" if google else "osm")
            if source_type == "google" and not google:
                st.image(str(Path(__file__).with_name("assets") / "google_maps_white.png"), width=100)
            st.caption(tr("Source") + " · " + p.get("source_name", "OpenStreetMap"))
            if p.get("coordinate_source"):
                st.caption(tr("Map coordinate source") + " · " + p["coordinate_source"])
            st.write(p["address"] or tr("Street address not listed"))
            if intent.get("category") == "healthcare" or intent.get("kind") in SPECIALTIES:
                if (re.search(r"hospital|clinic|cent(?:re|er)", p["name"], re.I)
                        and not re.search(r"\bdr\.?\s|\bdoctor\b", p["name"], re.I)):
                    st.caption(tr("Facility listing. An individual doctor is not identified in this record."))
                for field, label in (("clinic", "Associated clinic or hospital"),
                                     ("qualifications", "Listed qualifications"),
                                     ("experience_years", "Listed years of experience"),
                                     ("consultation_hours", "Listed consultation hours"),
                                     ("opening_hours", "Listed facility opening hours")):
                    if p.get(field):
                        st.write(tr(label) + ": " + str(p[field]))
                if not p.get("qualifications") or not p.get("experience_years"):
                    st.caption(tr("Qualifications or experience are not fully listed. Confirm directly with the provider."))
            if p.get("location_label"):
                st.caption(tr("Search area") + " · " + location_text(p["location_label"]))
            if p.get("search_stage") and not intent.get("requested_city"):
                st.caption(tr(p["search_stage"]))
            if source_type == "osm" and p.get("distance_km") is not None:
                st.caption(f'{p["distance_km"]} km ' + tr("straight-line distance from search centre"))
            if source_type == "google" and p.get("rating") is not None:
                count = f' · {tr("Reviews")}: {p["review_count"]}' if p.get("review_count") is not None else ""
                st.write(f'{tr("Rating")}: {p["rating"]}' + count)
            if p["phone"]:
                target = telephone_target(p["phone"])
                if target:
                    st.markdown(tr("Phone") + ": [" + p["phone"] + "](" + target + ")")
                else:
                    st.write(tr("Phone") + ": " + p["phone"])
            if p["services"] and source_type == "osm":
                st.write(tr("Mapped specialty") + ": " + p["services"])
            if source_type == "google" and p.get("services"):
                st.caption(tr("Listed place types") + ": " + p["services"].replace("_", " "))
            if source_type == "google":
                for attribution in p.get("attributions", []):
                    name = attribution.get("provider", "")
                    url = attribution.get("providerUri", "")
                    if name:
                        st.caption(name + (" · " + url if url.startswith(("https://", "http://")) else ""))
            for reason in result.get("reasons", {}).get(p["id"], []):
                if reason in REASONS:
                    st.caption(tr(REASONS[reason]))
            if p.get("evidence"):
                if source_type == "directory" and p.get("services"):
                    st.caption(tr("Listed service") + " · " + tr(p["services"]))
                else:
                    st.caption(tr(p["evidence"]))
            for link in p.get("other_sources", []):
                st.markdown("[" + link["name"] + "](" + link["url"] + ")")
            if p["website"]:
                st.link_button(tr("Website"), p["website"])
            if p["booking"]:
                st.link_button(tr("Book Appointment") if intent.get("kind") in SPECIALTIES else tr("Booking"), p["booking"])
            elif intent.get("kind") in SPECIALTIES and not p.get("phone"):
                st.caption(tr("No booking link or phone number is listed. Check the source for contact options."))
            st.link_button(tr("Directions"), p["directions"])
            st.link_button(tr("Source details") if source_type == "directory" else tr("Map source"), p["source"])

    ordered = [providers[chosen], *[p for i, p in enumerate(providers) if i != chosen]]
    for p in ordered[:3]:
        card(p)
    if len(ordered) > 3:
        with st.expander(tr("Compare mapped providers")):
            for p in ordered[3:]:
                card(p)


def nearby_page(workspace, state, prefs):
    from .ui import hero
    hero("Find Nearby", "Search mapped local providers and compare their locations.", "LOCAL SERVICE DISCOVERY")
    with st.form("nearby_search"):
        label = st.selectbox(tr("Required service"), list(SERVICE_TYPES))
        city = st.text_input(tr("City"), value=prefs["city"])
        country = st.text_input(tr("Country"), value=prefs["country"])
        locality = st.text_input(tr("Locality (optional)"))
        budget = st.text_input(tr("Budget (optional)"))
        sources = ["Combined search", "OpenStreetMap", "Provider directories"] + (["Google Places"] if setting("GOOGLE_PLACES_API_KEY") else [])
        source = st.selectbox(tr("Search provider"), sources)
        radius = st.selectbox(tr("Search radius"), [15000, 30000, 50000], index=1,
                              format_func=lambda x: f"{x // 1000} km")
        if len(sources) > 1:
            st.caption(tr("Google Places requests may incur charges. Its text search uses the entered location and does not enforce the radius."))
            st.caption("Google Maps [Terms of Service](https://www.google.com/intl/en_us/help/terms_maps/) · "
                       "[Google Privacy Policy](https://policies.google.com/privacy)")
        submit = st.form_submit_button(tr("Search nearby"), type="primary")
    if submit:
        intent = {"kind": SERVICE_TYPES[label], "city": city.strip(), "country": country.strip(),
                  "locality": locality.strip(), "budget": budget.strip(), "radius": radius}
        if intent["kind"] in SPECIALTIES or intent["kind"] == "government_hospital":
            intent["category"] = "healthcare"
            intent["provider_type"] = SPECIALTIES.get(intent["kind"], (None, "Hospital", None))[1]
        with st.spinner(tr("Searching local providers")):
            provider = {"Combined search": "combined", "OpenStreetMap": "osm",
                        "Provider directories": "directory", "Google Places": "google"}[source]
            st.session_state["nearby_result"] = run_discovery(intent, prefs["language"], provider)
    if st.session_state.get("nearby_result"):
        result = st.session_state["nearby_result"]
        if result["intent"].get("budget"):
            st.caption(tr("Prices are not verified. Confirm costs with the provider."))
        show_discovery(result, "nearby")
        intent = result["intent"]
        if intent.get("city") and intent.get("country") and intent.get("radius", 30000) < 50000:
            if st.button(tr("Expand search radius"), key="nearby_page_radius"):
                expanded = {**intent, "radius": 50000}
                with st.spinner(tr("Searching local providers")):
                    st.session_state["nearby_result"] = run_discovery(expanded, prefs["language"], result["provider"])
                st.rerun()
        if not result.get("providers") and intent.get("city") and intent.get("country") and not intent.get("requested_city"):
            if st.button(tr("Search a nearby city"), key="nearby_page_city"):
                from .search import nearby_city
                try:
                    city = nearby_city(intent["city"], intent["country"])
                except DiscoveryError:
                    city = None
                if city:
                    expanded = {**intent, "requested_city": intent["city"], "city": city, "locality": ""}
                    st.session_state["nearby_result"] = run_discovery(expanded, prefs["language"], "combined")
                    st.rerun()
                else:
                    st.info(tr("A nearby city could not be resolved. Enter a city in Find Nearby."))
