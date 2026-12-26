"""Run real local searches. Network access is required and Google calls may be billed."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from onedesk.config import setting
from onedesk.directories import search_directories
from onedesk.discovery import DiscoveryError, extract_intent, search_providers
from onedesk.places import search_places
from onedesk.search import combined_search

CASES = (
    "Find German language institutes in Wazirabad",
    "Find IELTS centres in Lahore",
    "Find dermatologists in Wazirabad",
    "Find government hospitals in Lahore",
    "Find English language centres in Wazirabad",
    "Find French language institutes in Lahore",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("osm", "directory", "google", "combined"), default="combined")
    args = parser.parse_args()
    configured = bool(setting("GOOGLE_PLACES_API_KEY"))
    print("Google Places:", "configured" if configured else "NOT CONFIGURED", flush=True)
    if args.source == "google" and not configured:
        return
    for question in CASES:
        intent = extract_intent(question, "Pakistan")
        try:
            if args.source == "osm":
                records, warnings = search_providers(intent), []
            elif args.source == "directory":
                records, warnings = search_directories(intent)
            elif args.source == "google":
                records, warnings = search_places(intent), []
            else:
                result = combined_search(intent, "English", use_google=configured)
                records, warnings = result["providers"], result["source_warnings"]
            print(question, "|", args.source, "|", len(records), "|",
                  [(r["name"], r.get("source_type", args.source)) for r in records[:3]],
                  "| warnings", warnings, flush=True)
        except DiscoveryError as error:
            print(question, "| FAILED:", str(error), flush=True)


if __name__ == "__main__":
    main()
