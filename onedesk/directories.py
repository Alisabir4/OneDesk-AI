"""Live, source-specific directory lookups. No listing is returned if evidence cannot be fetched."""
from functools import lru_cache
from html.parser import HTMLParser
import re
import time
from urllib.parse import urlencode

import httpx

BC = "https://www.britishcouncil.pk/partnerships/ielts-partnership-programme"
AEC = "https://aectrainings.com/campuses"
AEC_COURSES = "https://aectrainings.com/spoken-courses/"
AFL = "https://aflahore.org/contact/"
AFL_COURSES = "https://aflahore.org/french-courses/"
CHEEMA = "https://www.apkamuaalij.com/hospitals/wazirabad/cheema-hospital"
PLUS = "https://plus-hospital.com/skin-care-in-wazirabad/"
MAYO = "https://www.mayohospital.gop.pk/"
JINNAH = "https://aimc.edu.pk/jinnah-hospital-lahore/"
SOURCE_NAMES = {AEC: "AEC Trainings", AFL: "Alliance Française de Lahore",
                CHEEMA: "Apka Muaalij directory", PLUS: "Plus Hospital",
                MAYO: "Mayo Hospital", JINNAH: "Allama Iqbal Medical College"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.words, self.rows = [], []
        self.row = self.cell = None
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if tag == "tr":
            self.row = []
        if tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.words.append(data.strip())
            if self.cell is not None:
                self.cell.append(data.strip())


@lru_cache(maxsize=128)
def fetch(url, bucket):
    deadline = time.monotonic() + 20
    for attempt in range(2):
        try:
            with httpx.stream("GET", url, follow_redirects=True, timeout=httpx.Timeout(10, connect=5),
                              headers={"User-Agent": "Mozilla/5.0 OneDeskAI/1.0"}) as response:
                response.raise_for_status()
                chunks, size = [], 0
                for chunk in response.iter_bytes(chunk_size=32768):
                    size += len(chunk)
                    if time.monotonic() > deadline or size > 4_000_000:
                        raise httpx.ReadTimeout("Directory response exceeded the search limit")
                    chunks.append(chunk)
                content = b"".join(chunks).decode(response.encoding or "utf-8", errors="replace")
            break
        except (httpx.ConnectTimeout, httpx.ConnectError):
            if attempt or time.monotonic() >= deadline:
                raise
            time.sleep(0.3)
    page = Page()
    page.feed(content)
    return " ".join(" ".join(page.words).split()).casefold(), page.rows


def _listing(name, address, city, source, label, phone="", website="", service=""):
    query = ", ".join((name, address, city, "Pakistan"))
    return {"id": "directory:" + name.casefold() + ":" + address.casefold(), "name": name,
            "address": address, "city": city, "phone": phone, "website": website,
            "booking": "", "source": source, "source_type": "directory", "source_name": label,
            "services": service, "directions": "https://www.google.com/maps/dir/?" +
            urlencode({"api": 1, "destination": query}), "location_label": city,
            "evidence": label + " lists " + service + "."}


# Curated entry points are checked against the live source before being returned.
# Addresses and contacts are only shown when the corresponding text is present.
RECORDS = (
    (("german", "english"), "Wazirabad", "AEC Trainings", "G.T Road, Allah Wala Chowk, Upper Askari Bank, Wazirabad",
     "0311 1482222", "https://aectrainings.com/", "language courses",
     ((AEC, ("aec trainings", "g.t road, allah wala chowk", "0311 1482222", "english", "german")),)),
    (("french",), "Lahore", "Alliance Française de Lahore", "155 Scotch Corner, Street 3, Upper Mall Scheme, Lahore",
     "+92 301 8237201", "https://aflahore.org/", "French courses",
     ((AFL, ("scotch corner", "301 8237201", "french courses")),)),
    (("dermatology",), "Wazirabad", "Cheema Hospital", "Ranikey Cheema, Wazirabad",
     "", "", "dermatology and skin care",
     ((CHEEMA, ("cheema hospital", "ranikey cheema", "dermatology")),)),
    (("dermatology",), "Wazirabad", "Plus Hospital", "Wazirabad",
     "", "https://plus-hospital.com/", "skin care",
     ((PLUS, ("plus hospital", "wazirabad", "dermatologist")),)),
    (("government_hospital", "hospital"), "Lahore", "Mayo Hospital", "Hospital Rd, Anarkali Bazaar, Lahore",
     "042 99211127", "https://www.mayohospital.gop.pk/", "public hospital services",
     ((MAYO, ("mayo hospital", "hospital rd, anarkali bazaar lahore", "government", "99211127")),)),
    (("government_hospital", "hospital"), "Lahore", "Jinnah Hospital", "Allama Shabbir Ahmed Usmani Road, Lahore",
     "", "https://aimc.edu.pk/jinnah-hospital-lahore/", "teaching hospital services",
     ((JINNAH, ("jinnah hospital", "allama shabbir ahmed usmani road", "government")),)),
)


def search_directories(intent):
    """Return live evidence and source failures for the requested city."""
    if intent.get("country", "").casefold() not in ("pakistan", "pk"):
        return [], []
    city = intent.get("city", "").strip()
    kind = intent["kind"]
    if not city:
        return [], []
    bucket = int(time.time() // 3600)
    results, failures = [], []
    if kind == "ielts":
        try:
            _, rows = fetch(BC, bucket)
            registration_table = False
            for row in rows:
                if row and row[0].casefold() in ("ielts registration centre", "ielts affiliate partner"):
                    registration_table = row[0].casefold() == "ielts registration centre"
                    continue
                if not registration_table or len(row) < 4 or not re.search(r"\b" + re.escape(city) + r"\b", row[1], re.I):
                    continue
                name, address, phone = row[:3]
                if not name or not re.search(r"\d{7}", re.sub(r"\D", "", phone)):
                    continue
                results.append(_listing(name, address, city, BC, "British Council registration directory",
                                        phone=phone, service="IELTS registration"))
        except (httpx.HTTPError, ValueError):
            failures.append("British Council directory unavailable")
    for kinds, place, name, address, phone, website, service, checks in RECORDS:
        if kind not in kinds or city.casefold() != place.casefold():
            continue
        try:
            if all(all(term.casefold() in fetch(url, bucket)[0] for term in terms) for url, terms in checks):
                if name == "AEC Trainings":
                    service = "German language courses" if kind == "german" else "English language courses"
                results.append(_listing(name, address, city, checks[0][0], SOURCE_NAMES[checks[0][0]],
                                        phone, website, service))
        except (httpx.HTTPError, ValueError):
            failures.append(name + " source unavailable")
    return results, failures
