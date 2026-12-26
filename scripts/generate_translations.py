"""Refresh machine translations of static application text using configured Groq.

Run explicitly from the project root. No user records or credentials are sent as text.
"""
import ast
import json
import logging
import os
from pathlib import Path
import re
import time

from dotenv import load_dotenv
import httpx

from onedesk.catalog import CATALOG, CATEGORIES
from onedesk.i18n import LANGUAGES

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "onedesk" / "translations.json"


def source_strings():
    strings = set()
    calls = {"button", "download_button", "link_button", "selectbox", "radio",
             "text_input", "text_area", "date_input", "checkbox", "file_uploader",
             "chat_input", "form_submit_button", "expander", "write", "markdown",
             "caption", "subheader", "header", "title", "text", "info", "warning",
             "error", "success", "spinner", "hero", "section_title", "stat"}
    for path in (ROOT / "app.py", ROOT / "onedesk/pages.py", ROOT / "onedesk/ui.py",
                 ROOT / "onedesk/visuals.py", ROOT / "onedesk/feedback.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else (
                node.func.id if isinstance(node.func, ast.Name) else "")
            if name not in calls:
                continue
            args = node.args if name in ("hero", "section_title") else node.args[:1]
            args += [kw.value for kw in node.keywords if kw.arg in ("placeholder", "help")]
            for arg in args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    value = arg.value
                    if len(value) < 450 and not any(x in value for x in ("<", ">", "\n")):
                        strings.add(value.strip("*"))
    strings.update(("Home", "Services", "About", "Global Hub", "Resources", "Contact",
                    "Dashboard", "AI Assistant", "Explore Services", "My Documents",
                    "My Applications", "Reminders & Deadlines", "Saved Services", "Settings",
                    "About OneDesk AI", "Menu", "Try OneDesk AI Free", "Run AI",
                    "Your All-in-One AI Assistant", "Premier AI-Powered Workspace",
                    "Documents · Visas · Global Education · Government Services · Careers",
                    "Explore Our Services", "Global Visa Assistance", "Study Abroad & University Finder",
                    "Government Services", "Job & Career Finder", "Certificates & Applications",
                    "AI Document Assistant", "AI Personal Assistant", "Global Visa", "Find University",
                    "Document AI", "Gov Services", "Careers", "Explore →", "All categories",
                    "Not Started", "Documents Pending", "Ready to Apply", "Submitted", "Under Review",
                    "Additional Documents Required", "Approved", "Rejected", "Completed",
                    "Deadline", "Appointment", "Document expiry", "Personal", "New application",
                    "New reminder", "Select a country", "Select or enter a region",
                    "Select or enter a city", "Location & language", "Navigation", "Language"))
    strings.update(CATEGORIES)
    strings.update(s.name for s in CATALOG)
    strings.update(d for s in CATALOG for d in s.documents)
    strings.update(s.purpose for s in CATALOG)
    strings.update(s.first_action for s in CATALOG)
    strings.update(s for _, s in CATEGORIES.values())
    return sorted(s for s in strings if s and s not in LANGUAGES)


def main():
    load_dotenv(ROOT / ".env")
    key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    if not key:
        raise SystemExit("Groq is not configured.")
    logging.disable(logging.CRITICAL)
    data = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else {}
    priority = ["Home", "Services", "About", "Global Hub", "Resources", "Contact",
                "Dashboard", "AI Assistant", "Explore Services", "My Documents",
                "My Applications", "Reminders & Deadlines", "Saved Services", "Settings",
                "About OneDesk AI", "Language", "Navigation", "Location & language",
                "Country", "City", "Region", "Save preferences", "Workspace data",
                "Your All-in-One AI Assistant", "Premier AI-Powered Workspace",
                "Documents · Visas · Global Education · Government Services · Careers",
                "Explore Our Services", "Service categories", "Find a service",
                "Search all services", "Ask OneDesk AI", "Run AI", "Menu",
                "Try OneDesk AI Free", "Category", "Service guide", "Preparation checklist",
                "Application steps", "Ask about a service", "Save guide"]
    strings = list(dict.fromkeys([*priority, *[s.name for s in CATALOG],
                                  *[d for s in CATALOG for d in s.documents], *source_strings()]))
    with httpx.Client(timeout=120) as client:
        for offset in range(0, len(strings), 40):
            for language in LANGUAGES:
                if language == "English":
                    continue
                dest = data.setdefault(language, {})
                batch = [s for s in strings[offset:offset + 40] if s not in dest]
                if not batch:
                    continue
                source = {str(i): s for i, s in enumerate(batch)}
                for attempt in range(8):
                    try:
                        response = client.post("https://api.groq.com/openai/v1/chat/completions",
                            headers={"Authorization": "Bearer " + key},
                            json={"model": model, "response_format": {"type": "json_object"},
                                  "messages": [
                                      {"role": "system", "content": f"Translate each value of the JSON object into {language} for a public-service application UI. Return a JSON object with exactly the same keys and translated string values. Preserve proper names, acronyms, placeholders, punctuation and meaning. Use natural concise interface language. Do not add explanations."},
                                      {"role": "user", "content": json.dumps(source, ensure_ascii=False)}],
                                  "max_completion_tokens": 2000})
                        if response.status_code == 429:
                            print(f"{language}: waiting for rate limit", flush=True)
                            if attempt == 7:
                                raise SystemExit(f"Rate limit persisted for {language}; rerun to resume.")
                            try:
                                delay = float(response.headers.get("retry-after", "30"))
                            except ValueError:
                                delay = 30
                            time.sleep(min(90, max(10, delay + 2)))
                            continue
                        response.raise_for_status()
                        values = json.loads(response.json()["choices"][0]["message"]["content"])
                        translated = {s: values[str(i)].strip() for i, s in enumerate(batch)
                                      if isinstance(values.get(str(i)), str) and values[str(i)].strip()}
                        if not translated:
                            raise ValueError("Incomplete translation")
                        dest.update(translated)
                        tmp = OUTPUT.with_suffix(".tmp")
                        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                        tmp.replace(OUTPUT)
                        print(f"{language}: {len(dest)}/{len(strings)}", flush=True)
                        break
                    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
                        status = error.response.status_code if isinstance(error, httpx.HTTPStatusError) else type(error).__name__
                        print(f"{language}: retry {attempt + 1} ({status})", flush=True)
                        if attempt == 7:
                            raise SystemExit(f"Translation failed for {language}; rerun to resume.")
                        time.sleep(5)


if __name__ == "__main__":
    main()
