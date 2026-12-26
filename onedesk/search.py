"""Coordinate independent live sources and widen the search when coverage is sparse."""
from concurrent.futures import ThreadPoolExecutor
import re
import time

from .config import setting
from .directories import search_directories
from .discovery import (DiscoveryError, _query, _point, distance_km, resolve_city,
                        search_providers, explain_providers, country_code)
from .places import search_places


def normalized(value):
    return re.sub(r"[^\w]+", " ", value.casefold()).strip()


def duplicate(a, b):
    if normalized(a["name"]) != normalized(b["name"]):
        return False
    if all(p.get(k) is not None for p in (a, b) for k in ("lat", "lon")):
        return distance_km(a["lat"], a["lon"], b["lat"], b["lon"]) < 0.5
    aa, bb = normalized(a.get("address", "")), normalized(b.get("address", ""))
    if aa and bb:
        sa, sb = set(aa.split()), set(bb.split())
        numbers_a = {x for x in sa if x.isdigit()}
        numbers_b = {x for x in sb if x.isdigit()}
        if numbers_a and numbers_b and numbers_a != numbers_b:
            return False
        return len(sa & sb) / max(len(sa), len(sb)) >= 0.65
    return False


def merge_results(groups, city):
    priority = {"directory": 0, "google": 1, "osm": 2}
    records = [p for group in groups for p in group]
    records.sort(key=lambda p: (
        0 if normalized(p.get("city") or p.get("location_label", "")) == normalized(city) else 1,
        priority.get(p.get("source_type"), 3),
        p.get("distance_km") if p.get("distance_km") is not None else 999,
        -(p.get("rating") or 0), -(p.get("review_count") or 0)))
    merged = []
    for p in records:
        match = next((x for x in merged if duplicate(x, p)), None)
        if match:
            links = match.setdefault("other_sources", [])
            if (not all(match.get(k) is not None for k in ("lat", "lon"))
                    and all(p.get(k) is not None for k in ("lat", "lon"))
                    and p.get("source_type") == "osm"):
                # The matching name and address link the directory entry to
                # the mapped record. Retain the source of its coordinates.
                match.update(lat=p["lat"], lon=p["lon"], coordinate_source=p["source"])
            if p["source"] != match["source"] and p["source"] not in [x["url"] for x in links]:
                links.append({"url": p["source"], "name": p.get("source_name", p.get("source_type", "Source"))})
        else:
            merged.append(dict(p))
    # Show different providers before additional branches of the same organization.
    first, branches, names = [], [], set()
    for p in merged:
        name = normalized(p["name"])
        (branches if name in names else first).append(p)
        names.add(name)
    return first + branches


def stage_results(records, intent):
    """Prefer the requested city, then 15 km, then the selected wider radius."""
    city = normalized(intent["city"])
    stages = [[], [], []]
    for p in records:
        located = normalized(p.get("city") or p.get("location_label", ""))
        distance = p.get("distance_km")
        if located == city:
            stage = 0
        elif distance is not None and distance <= 15000 / 1000:
            stage = 1
        else:
            stage = 2
        stages[stage].append(p)
    selected = []
    for stage, matches in enumerate(stages):
        for p in matches:
            p["search_stage"] = ("Requested city", "Within 15 km", "Wider search area")[stage]
        selected.extend(matches)
        if len(selected) >= 3:
            break
    return selected


def nearby_city(city, country):
    bucket = int(time.time() // 1800)
    lat, lon = resolve_city(city, country, bucket)
    code = country_code(country)
    if not code:
        raise DiscoveryError("Select a country to search.")
    query = (f'[out:json][timeout:20];area["ISO3166-1"="{code}"]->.country;'
             f'nwr(around:60000,{lat:.6f},{lon:.6f})(area.country)["place"="city"];out center tags 100;')
    candidates = []
    for e in _query(query):
        tags = e.get("tags", {})
        a, b = _point(e)
        name = tags.get("name:en") or tags.get("name")
        if not name or a is None or b is None or normalized(name) == normalized(city):
            continue
        d = distance_km(lat, lon, a, b)
        if 1 < d <= 60:
            candidates.append((d, name))
    return min(candidates)[1] if candidates else None


def combined_search(intent, language, language_code="en", use_google=False):
    errors, groups = [], []
    osm_available = False
    if not intent.get("city") or not intent.get("country"):
        return {"intent": intent, "providers": [], "provider": "combined", "reasons": {},
                "error": "Select a country and city to search."}

    def osm():
        return search_providers(intent)

    def google():
        try:
            center = resolve_city(intent["city"], intent["country"], int(time.time() // 1800))
        except DiscoveryError:
            center = None
        return search_places(intent, language_code, center)

    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {"osm": pool.submit(osm), "directory": pool.submit(search_directories, intent)}
        if use_google:
            jobs["google"] = pool.submit(google)
        for source, future in jobs.items():
            try:
                result = future.result()
                if source == "directory":
                    result, failures = result
                    errors.extend(failures)
                if source == "osm":
                    osm_available = True
                groups.append(result)
            except (DiscoveryError, ValueError, TypeError):
                errors.append(source + " search unavailable")
    records = stage_results(merge_results(groups, intent["city"]), intent)
    if (len(records) < 3 and osm_available and not intent.get("requested_city")
            and intent.get("allow_nearby_city", True)):
        try:
            city = nearby_city(intent["city"], intent["country"])
            if city:
                expanded, failures = search_directories({**intent, "city": city})
                errors.extend(failures)
                try:
                    expanded.extend(search_providers({**intent, "city": city, "locality": "", "radius": 15000}))
                except DiscoveryError:
                    errors.append("Nearby-city map search unavailable")
                for p in expanded:
                    p["location_label"] = city + " (nearby city)"
                records = merge_results([records, expanded], intent["city"])
        except DiscoveryError:
            errors.append("Nearby-city lookup unavailable")
    if intent.get("requested_city") and intent["requested_city"] != intent["city"]:
        for p in records:
            p["search_stage"] = intent["city"] + " (near " + intent["requested_city"] + ")"
    reasons = explain_providers(intent, records[:12], language, source="combined") if records else {}
    return {"intent": intent, "providers": records[:12], "reasons": reasons,
            "provider": "combined", "contains_google": use_google, "source_warnings": errors,
            "google_configured": bool(setting("GOOGLE_PLACES_API_KEY"))}
