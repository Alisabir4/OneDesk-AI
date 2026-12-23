"""Country-scoped official starting points and page retrieval."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import httpx
from .reference import OLD_SOURCES

def source(title, organization, url, kind="Official Information Page", region=""):
    return dict(title=title, organization=organization, url=url, kind=kind, region=region)

REGISTRY = {
    ("Pakistan", "Birth Certificates"): [
        source("Local government FAQ", "Punjab Local Government and Community Development",
               OLD_SOURCES["birth"]["url"], region="Punjab")],
    ("Pakistan", "Birth / Death Registration"): [
        source("Local government FAQ", "Punjab Local Government and Community Development",
               OLD_SOURCES["birth"]["url"], region="Punjab")],
    ("Pakistan", "Death Certificates"): [
        source("Local government FAQ", "Punjab Local Government and Community Development",
               OLD_SOURCES["birth"]["url"], region="Punjab")],
    ("Pakistan", "Identity Documents"): [
        source("National Identity Card", "NADRA", OLD_SOURCES["cnic"]["url"])],
    ("Pakistan", "National Identity Registration"): [
        source("National Identity Card", "NADRA", OLD_SOURCES["cnic"]["url"])],
    ("Pakistan", "Passport-Related Documents"): [
        source("General Requirements for Passport", "Directorate General of Immigration & Passports", OLD_SOURCES["passport"]["url"]),
        source("Passport Application Procedure", "Directorate General of Immigration & Passports", OLD_SOURCES["passport_online"]["url"])],
    ("Pakistan", "Passport Issuance / Renewal"): [
        source("General Requirements for Passport", "Directorate General of Immigration & Passports", OLD_SOURCES["passport"]["url"]),
        source("Passport Application Procedure", "Directorate General of Immigration & Passports", OLD_SOURCES["passport_online"]["url"])],
    ("Pakistan", "Driving Licence"): [
        source("DLIMS 2.0", "Government of Punjab", OLD_SOURCES["driving"]["url"], "Official Application Portal", "Punjab")],
    ("Pakistan", "Tax Registration / Tax Return Guidance"): [
        source("IRIS 2.0", "Federal Board of Revenue", OLD_SOURCES["tax"]["url"], "Official Application Portal")],
    ("Pakistan", "Job Search"): [
        source("National Jobs Portal", "Government of Pakistan", OLD_SOURCES["jobs"]["url"], "Official Application Portal")],
    ("Pakistan", "University Discovery"): [
        source("Recognised Universities", "Higher Education Commission Pakistan", OLD_SOURCES["hec"]["url"])],
    ("Pakistan", "Government Scholarships"): [
        source("Active Scholarship Programs", "Higher Education Commission Pakistan", OLD_SOURCES["scholarship"]["url"])],
    ("United Kingdom", "Student Visas"): [
        source("Student visa overview", "GOV.UK", "https://www.gov.uk/student-visa"),
        source("Student visa apply online", "GOV.UK", "https://www.gov.uk/student-visa/apply-online", "Official Application Portal")],
    ("United Kingdom", "Work Visas / Work Permits"): [
        source("Skilled Worker visa overview", "GOV.UK", OLD_SOURCES["work"]["url"])],
    ("United Kingdom", "Passport Issuance / Renewal"): [
        source("Renew or replace an adult passport", "HM Passport Office", "https://www.gov.uk/renew-adult-passport"),
        source("Urgent passport appointments", "HM Passport Office", "https://www.passport.service.gov.uk/urgent", "Official Appointment Portal"),
        source("Track an eligible online passport application", "HM Passport Office", "https://www.passport.service.gov.uk/track/", "Official Tracking Portal")],
    ("United States", "Passport-Related Documents"): [
        source("Apply for an Adult Passport", "U.S. Department of State", "https://travel.state.gov/en/passports/apply/adults.html")],
    ("United States", "Passport Issuance / Renewal"): [
        source("Apply for an Adult Passport", "U.S. Department of State", "https://travel.state.gov/en/passports/apply/adults.html")],
    ("United States", "Birth Certificates"): [
        source("Obtaining Certified Copies of Birth Records", "California Department of Public Health",
               "https://cdph.ca.gov/chsi/vital-records-obtaining-certified-copies-of-birth-records/", region="California"),
        source("Birth Records Request", "Los Angeles County Registrar-Recorder",
               "https://www.lavote.gov/home/records/birth-records/birth-records-request", "Issuing Authority", "California / Los Angeles")],
    ("Canada", "Student Visas"): [
        source("Study permit: How to apply", "Immigration, Refugees and Citizenship Canada",
               "https://www.canada.ca/en/immigration-refugees-citizenship/services/study-canada/study-permit/apply.html")],
    ("Australia", "Student Visas"): [
        source("Visa list", "Australian Department of Home Affairs",
               "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing")],
    ("Germany", "International Scholarships"): [
        source("Scholarship Database", "DAAD",
               "https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database/?m=site&sid=479")],
    ("Germany", "University Discovery"): [
        source("Degree programmes in Germany", "DAAD", "https://www.daad.de/en/studying-in-germany/universities/all-degree-programmes/")],
    ("United States", "University Discovery"): [
        source("College Navigator", "National Center for Education Statistics", "https://nces.ed.gov/collegenavigator/")],
    ("United Kingdom", "Doctor / Specialist Appointments"): [
        source("Find a GP", "NHS", "https://www.nhs.uk/service-search/find-a-gp/", region="England")],
}

def sources_for(service, country, region="", city=""):
    result = []
    for item in REGISTRY.get((country, service.name), []):
        if not item["url"]:
            continue
        scope = item["region"]
        location = (region + " " + city).casefold()
        matches = not scope or all(part.strip().casefold() in location for part in scope.split("/"))
        result.append({**item, "scope_confirmed": matches})
    return result

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav"):
            self.skip += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav") and self.skip:
            self.skip -= 1
    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())

def retrieve(source_item):
    response = httpx.get(source_item["url"], timeout=10, follow_redirects=True)
    response.raise_for_status()
    parser = TextExtractor()
    parser.feed(response.text)
    text = " ".join(parser.parts)[:18000]
    if not text:
        raise ValueError("The page did not provide readable text.")
    return {"checked": datetime.now(timezone.utc).isoformat(timespec="seconds"), "text": text}
