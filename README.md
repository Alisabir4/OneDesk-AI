# OneDesk AI

Your World, Your Services, One AI Assistant.

OneDesk AI is an independent Streamlit workspace for researching service requirements, preparing documents and keeping personal application plans. It does not issue documents, submit applications or make decisions for authorities.

## Features

- A dark dashboard and searchable catalog of 131 services in 10 categories
- Country, region and city selection, with location-aware guidance and official links for selected services
- Structured preparation guides, checklists, source retrieval and explicit verification labels
- A conversational catalog assistant with follow-up context, English and partial Urdu support, including common Roman Urdu queries
- Optional Groq summaries with catalog fallback
- PDF, DOCX and image text extraction, checklist comparison and possible expiry detection
- Manual application tracking, saved guides, reminders and deadline review
- Drafting and wording comparison tools for selected employment and letter services

## Technology

Python 3.11, Streamlit, pandas, PyMuPDF, python-docx, Pillow, Tesseract via pytesseract, HTTPX and pycountry. SQLite is the default local store. PostgreSQL is optional.

## Run locally

From the project directory in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the URL printed by Streamlit, usually http://localhost:8501. Image OCR also requires the Tesseract executable installed on your operating system. Text PDFs and DOCX files work without it.

## Optional configuration

Set environment variables before launching, or put them in `.streamlit/secrets.toml` locally. Keep that file out of your repository.

```toml
GROQ_API_KEY = "your-groq-key"
GROQ_MODEL = "llama-3.3-70b-versatile"
DATABASE_URL = "your-postgresql-connection-string"
```

All three settings are optional. Without Groq, responses use the catalog. Configure a model available to your Groq account. If Groq is unavailable, the assistant falls back to catalog guidance. Questions and selected guide context are sent to Groq when enabled.

For Supabase, create a project and obtain its PostgreSQL connection string from the database connection panel. Set `DATABASE_URL` to the connection string for a connection mode supported by your host. The app creates its workspace table on first use. Live Groq and PostgreSQL connections were not tested in this workspace.

`ONEDESK_DATA_PATH` optionally changes the local SQLite file path. The default is `.onedesk/workspace.sqlite3`.

## Streamlit Community Cloud

1. Put the standalone project in a GitHub repository. Include `app.py`, `onedesk/`, `requirements.txt`, `packages.txt` and `.streamlit/config.toml`.
2. In Streamlit Community Cloud, choose **Create app**, connect the repository and branch, and set the main file path to `app.py`.
3. In advanced settings choose Python 3.11 if available. Add optional Groq and database settings in the app's Secrets field using the TOML format above.
4. Deploy and open the URL assigned by Streamlit. Share that URL with your audience according to your app's visibility settings.

The `packages.txt` file requests Tesseract for image OCR. Community Cloud local storage can be temporary. Configure PostgreSQL if durable workspace records are needed. A public deployment and shareable cloud URL have not been created from this workspace.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q app.py onedesk tests
```

The tests cover catalog counts and guide fields, routing, location handling, PDF and DOCX extraction, comparisons, persistence, AI fallbacks, source retrieval with mocked responses and Streamlit navigation.

The local run passed 16 tests, including selecting all 131 service guides. Python compilation, module imports and the Streamlit health endpoint also passed. The working virtual environment includes system packages, so `pip check` reported unrelated version conflicts in those packages. A separate clean-environment installation did not finish during validation.

The tested environment used Streamlit 1.64.0, pandas 2.3.3, PyMuPDF 1.28.2, python-docx 1.2.0, Pillow 12.3.0, pytesseract 0.3.13, HTTPX 0.28.1, pycountry 26.2.16, python-dateutil 2.9.0.post0 and psycopg 3.3.6. The requirements file specifies supported version ranges.

## Data handling and limitations

- This is a shared demo workspace without user accounts or per-user isolation. Use fictional sample data, particularly on a publicly shared deployment.
- Uploaded files are processed in memory. The workspace stores comparison results, file names, types and sizes. Remove the file from the upload widget to clear it from the current session. Removing a comparison deletes its stored record. Settings can clear all shared workspace records.
- Document text matching is heuristic. An item marked for review has not been authenticated. Scanned PDFs need separate OCR before text extraction.
- Official sources are curated for selected country and service combinations. A retrieved page timestamp records retrieval only. Requirements, eligibility, fees and processing times still need confirmation with the authority.
- Urdu translation covers navigation, some guide text and common queries. Much of the interface and many guides remain in English.
- Application statuses are user-reported. Reminders are shown in the app and do not send background notifications. No government, employer or insurer submission or tracking integration is connected.
- Preparation guides provide starting points and vary in detail. They do not establish eligibility or guarantee outcomes.
- Healthcare, legal and financial content is administrative guidance. Consult an appropriate qualified professional when needed.

## Project layout

- `app.py` — Streamlit entry point and navigation
- `onedesk/catalog.py` — service catalog
- `onedesk/assistant.py` — routing and guide generation
- `onedesk/sources.py` — source registry and retrieval
- `onedesk/locations.py` — regional suggestions
- `onedesk/pages.py` and `onedesk/ui.py` — screens and presentation
- `onedesk/documents.py` and `onedesk/workflows.py` — extraction and preparation tools
- `onedesk/storage.py`, `onedesk/config.py` and `onedesk/ai.py` — persistence, settings and Groq
- `onedesk/reference.py` and `onedesk/reference_data.json` — reused reference material
- `tests/` — automated tests

The original React and FastAPI folders remain in the working directory for reference. The Streamlit app runs independently and the standalone source archive excludes those legacy folders.

The upgrade updated `README.md`, `requirements.txt` and `.gitignore`. The prior README is preserved as `LEGACY_README.md` in the working directory. The new entry point, `onedesk/` modules, tests, Streamlit configuration, `packages.txt` and `STREAMLIT_PLAN.md` are listed above or included in the standalone archive.
