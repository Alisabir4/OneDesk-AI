from datetime import date, datetime
from uuid import uuid4
from .i18n import localized_streamlit as st, localize_result, tr
import html
import pandas as pd
from .catalog import CATALOG, CATEGORIES, BY_ID
from .assistant import respond
from .ai import interpret_question, summarize_with_status
from .config import setting
from .feedback import persist
from .documents import analyze
from .ui import hero, stat, category_cards, guide_view, go, preparation_tools
from .visuals import featured_cards, quick_links, section_title
from .globe import globe_svg
from .assistant import COUNTRIES
from .locations import REGIONS
from .discovery import conversation_context, extract_intent
from .discovery_ui import run_discovery, show_discovery, remember_discovery, restore_discovery
from .healthcare import is_booking_followup, needs_booking_clarification, needs_provider_clarification

STATUSES = ["Not Started", "Documents Pending", "Ready to Apply", "Submitted", "Under Review",
            "Additional Documents Required", "Approved", "Rejected", "Completed"]

def save(workspace, state):
    persist(workspace, state)
    st.rerun()

def search_services(query, category="All categories"):
    words = query.casefold().split()
    return [s for s in CATALOG if (category == "All categories" or s.category == category)
            and all(w in " ".join((s.name, s.category, s.purpose, tr(s.name), tr(s.category),
                                   tr(s.purpose))).casefold() for w in words)]

def ask_from_home():
    question = st.session_state.get("home_question", "").strip()
    if question:
        st.session_state["pending_question"] = question
        go("AI Assistant")

def home_hero():
    with st.container(key="hero_shell"):
        left, right = st.columns([1.05, 1])
        with left:
            st.markdown(f'''<div class="od-home-badge">✦ &nbsp; {html.escape(tr("Premier AI-Powered Workspace"))}</div>
              <h1 class="od-home-title">OneDesk AI</h1>
              <div class="od-home-subtitle">{html.escape(tr("Your All-in-One AI Assistant"))}</div>
              <p class="od-home-description">{html.escape(tr("Documents · Visas · Global Education · Government Services · Careers"))}</p>''',
                        unsafe_allow_html=True)
            with st.container(key="home_ask"):
                with st.form("home_question_form", border=False):
                    field, action = st.columns([8, 1.65])
                    with field:
                        st.text_input("Ask OneDesk AI", key="home_question", label_visibility="collapsed",
                                      placeholder="Ask OneDesk AI anything…")
                    with action:
                        st.form_submit_button("✦ Run AI", on_click=ask_from_home, width="stretch")
            quick_links()
        with right:
            with st.container(key="globe_art"):
                st.image(globe_svg(), width="stretch")

def dashboard(workspace, state, prefs):
    home_hero()
    section_title("Explore Our Services")
    featured_cards()
    st.caption(tr("Selected country") + " · " + (prefs["country"] or tr("Not selected")))
    cols = st.columns(4)
    from .assistant import make_guide
    pending = sum(max(0, len(make_guide(BY_ID[s], prefs["country"], prefs["region"], prefs["city"])["documents"]) - len(done))
                  for s, done in state["checklists"].items() if s in BY_ID)
    values = [("Saved services", len(state["saved"])), ("Applications", len(state["applications"])),
              ("Pending documents", pending),
              ("Upcoming reminders", sum(not r["completed"] for r in state["reminders"]))]
    for col, (name, value) in zip(cols, values):
        with col:
            stat(name, value)
    st.subheader("Find a service")
    query = st.text_input("Search all services", placeholder="Try passport, scholarship or appointment")
    if query:
        found = search_services(query)
        if found:
            sid = st.selectbox("Matching services", [s.id for s in found], format_func=lambda x: BY_ID[x].name)
            st.button("Open service", on_click=go, args=("Explore Services", sid, BY_ID[sid].category))
        else:
            st.info("No matching catalog entries.")
    st.button("Ask OneDesk AI", on_click=go, args=("AI Assistant",), type="primary")
    st.button("Find Nearby", on_click=go, args=("Find Nearby",))
    st.subheader("Service categories")
    category_cards()
    st.subheader("Your workspace")
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.markdown("**Recently viewed**")
        for sid in state["recent"][:5]:
            if sid in BY_ID:
                st.button(BY_ID[sid].name, key="recent_" + sid, on_click=go,
                          args=("Explore Services", sid, BY_ID[sid].category))
        if not state["recent"]:
            st.caption("Viewed service guides will appear here.")
        st.markdown("**Saved services**")
        st.write(", ".join(BY_ID[s].name for s in state["saved"] if s in BY_ID) or "No saved services yet.")
    with right, st.container(border=True):
        st.markdown("**Application progress**")
        if state["applications"]:
            counts = pd.Series([a["status"] for a in state["applications"]]).value_counts()
            st.bar_chart(counts)
        else:
            st.caption("Create a personal application record to track progress.")
        st.markdown("**Upcoming deadlines**")
        for r in sorted((r for r in state["reminders"] if not r["completed"]), key=lambda r: r["due"])[:4]:
            st.write(r["due"], "·", r["title"])

def explore(workspace, state, prefs):
    hero("Explore services", "Browse the complete catalog and select a guide for your location.", "SERVICE DIRECTORY")
    initial = st.session_state.get("selected_category", "All categories")
    with st.expander("Browse all categories", expanded=initial == "All categories"):
        category_cards()
    categories = ["All categories", *CATEGORIES]
    category = st.selectbox("Category", categories, index=categories.index(initial) if initial in categories else 0)
    query = st.text_input("Search by service or keyword")
    found = search_services(query, category)
    st.caption(f"{len(found)} services")
    if not found:
        st.info("No matching services. Try a different search.")
        return
    selected = st.session_state.get("selected_service")
    ids = [s.id for s in found]
    sid = st.selectbox("Service guide", ids, index=ids.index(selected) if selected in ids else 0,
                       format_func=lambda x: BY_ID[x].name)
    service = BY_ID[sid]
    if not state["recent"] or state["recent"][0] != sid:
        state["recent"] = [sid, *[x for x in state["recent"] if x != sid]][:15]
        persist(workspace, state)
    a, b = st.columns(2)
    if a.button("Remove saved guide" if sid in state["saved"] else "Save guide", width='stretch'):
        state["saved"] = [x for x in state["saved"] if x != sid] if sid in state["saved"] else [*state["saved"], sid]
        save(workspace, state)
    b.button("Compare documents", on_click=go, args=("My Documents", sid), width='stretch')
    with st.container(border=True):
        guide_view(service, prefs, workspace, state)
    preparation_tools(service)
    if sid not in state["checklists"]:
        state["checklists"][sid] = []
        persist(workspace, state)
    st.button("Track an application", on_click=start_application, args=(sid,))

def start_application(sid):
    st.session_state["application_service"] = sid
    go("My Applications")

def chat(workspace, state, prefs):
    hero("AI Assistant", "Ask about a service or follow up on your previous guide.", "GUIDANCE ASSISTANT")
    if setting("GROQ_API_KEY"):
        st.caption("Groq summaries are enabled. Questions and selected guide context are sent to Groq.")
    else:
        st.caption("Catalog mode · Groq is not configured.")
    if setting("GOOGLE_PLACES_API_KEY"):
        st.caption("Local searches use Google Places and may incur API charges. Search terms are sent to Google.")
    for turn in state["chat"]:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            st.write(turn["message"])
            st.caption(turn["mode"])
            if turn["mode"] == "Catalog fallback":
                st.caption((turn.get("detail") or "The AI service was unavailable.") + " Catalog guidance remains available.")
    question = st.chat_input("Ask about a service") or st.session_state.pop("pending_question", None)
    if question:
        previous_discovery = conversation_context(state["chat"])
        local = extract_intent(question, prefs["country"], prefs["city"], previous=previous_discovery)
        routing_question = question
        if not local and (needs_booking_clarification(question) or needs_provider_clarification(question)):
            state["chat"].append({"question": question,
                                  "message": "Which type of provider do you need, and in which city?",
                                  "mode": "Local search", "service_id": None})
            state["chat"] = state["chat"][-60:]
            save(workspace, state)
            return
        if not local:
            previous_service = next((t.get("service_id") for t in reversed(state["chat"]) if t.get("service_id")), None)
            routing_question = interpret_question(question, prefs["language"], previous_service)
            local = extract_intent(routing_question, prefs["country"], prefs["city"], previous=previous_discovery)
        if local:
            if not local.get("city") or not local.get("country"):
                discovery = {"intent": local, "providers": [], "provider": "combined", "needs_location": True}
                message = "Please provide the city and country for the provider search."
            else:
                discovery = None
                if is_booking_followup(question) and state["chat"] and state["chat"][-1].get("discovery"):
                    prior = restore_discovery(state["chat"][-1]["discovery"])
                    if (prior and prior.get("providers") and all(
                            prior["intent"].get(k) == local.get(k) for k in ("kind", "city", "country"))):
                        discovery = prior
                if discovery is None:
                    with st.spinner("Searching local providers"):
                        discovery = run_discovery(local, prefs["language"])
                message = ("Mapped local providers are shown below." if discovery["providers"] else
                           "No matching mapped providers were found. You can expand the search in Find Nearby.")
                if discovery["providers"] and local.get("booking_requested"):
                    message = ("Providers are shown below. Use a listed booking link or phone number to contact "
                               "the provider. No appointment has been booked.")
            state["chat"].append({"question": question, "message": message, "mode": "Local search",
                                  "discovery": remember_discovery(discovery), "country": local["country"],
                                  "city": local["city"], "service_id": None})
            state["chat"] = state["chat"][-60:]
            save(workspace, state)
            return
        previous = next((t for t in reversed(state["chat"]) if t.get("service_id")), {})
        result = respond(routing_question, prefs["country"], prefs["region"], prefs["city"], previous.get("service_id"),
                         prefs["language"], previous.get("country"), previous.get("region", ""), previous.get("city", ""),
                         detect_language=False)
        result = localize_result(result, prefs["language"])
        excerpts = []
        for source in result.get("guide", {}).get("sources", []):
            check = st.session_state.get("source_checks", {}).get(source["url"])
            if check and source["scope_confirmed"]:
                excerpts.append({"url": source["url"], "title": source["title"], "kind": source["kind"],
                                 "retrieved_at": check["checked"], "text": check["text"][:2500]})
        history = [{"question": t["question"][:800], "answer": t["message"][:1600]}
                   for t in state["chat"] if result.get("service_id") and t.get("service_id") == result["service_id"]][-3:]
        message, mode, detail = summarize_with_status(question, result, prefs["language"], excerpts, history)
        state["chat"].append({"question": question, "message": message, "mode": mode,
                              "detail": detail,
                              "service_id": result.get("service_id"), "country": result.get("country", prefs["country"]),
                              "region": result.get("region", prefs["region"]), "city": result.get("city", prefs["city"])})
        state["chat"] = state["chat"][-60:]
        save(workspace, state)
    last = state["chat"][-1] if state["chat"] else {}
    if last.get("discovery"):
        restored = restore_discovery(last["discovery"])
        if restored:
            show_discovery(restored, "chat")
        else:
            st.info("Search results are no longer in this session. Run the search again to refresh them.")
            if st.button("Refresh local search", key="refresh_discovery"):
                result = run_discovery(last["discovery"]["intent"], prefs["language"],
                                       last["discovery"].get("provider", "google"))
                last["discovery"] = remember_discovery(result)
                save(workspace, state)
        intent = last["discovery"]["intent"]
        if not (restored or {}).get("providers") and intent.get("city") and intent.get("country") and not intent.get("requested_city"):
            if st.button(tr("Search a nearby city"), key="nearby_city_discovery"):
                from .search import nearby_city
                from .discovery import DiscoveryError
                try:
                    city = nearby_city(intent["city"], intent["country"])
                except DiscoveryError:
                    city = None
                if city:
                    expanded = {**intent, "requested_city": intent["city"], "city": city, "locality": ""}
                    result = run_discovery(expanded, prefs["language"])
                    state["chat"].append({"question": tr("Search a nearby city") + " · " + city,
                        "message": "Nearby city search completed.", "mode": "Local search",
                        "discovery": remember_discovery(result), "country": expanded["country"],
                        "city": city, "service_id": None})
                    save(workspace, state)
                else:
                    st.info(tr("A nearby city could not be resolved. Enter a city in Find Nearby."))
        if (last["discovery"].get("provider") != "google" and intent.get("city") and
                intent.get("country") and intent.get("radius", 30000) < 50000):
            if st.button(tr("Expand search radius"), key="expand_discovery"):
                expanded = {**intent, "radius": 50000}
                with st.spinner(tr("Searching local providers")):
                    result = run_discovery(expanded, prefs["language"])
                state["chat"].append({"question": tr("Expanded local search"),
                                      "message": tr("Search radius expanded."),
                                      "mode": "OpenStreetMap", "discovery": result,
                                      "country": expanded["country"], "city": expanded["city"],
                                      "service_id": None})
                state["chat"] = state["chat"][-60:]
                save(workspace, state)
        st.button("Find Nearby", on_click=go, args=("Find Nearby",))
    if last.get("service_id") in BY_ID:
        from .assistant import make_guide
        service = BY_ID[last["service_id"]]
        location = {**prefs, "country": last.get("country", prefs["country"]),
                    "region": last.get("region", ""), "city": last.get("city", "")}
        with st.container(border=True):
            guide_view(service, location, workspace, state)
        if st.button("Save this guide"):
            state["saved"] = list(dict.fromkeys([*state["saved"], service.id]))
            save(workspace, state)

def documents(workspace, state, prefs):
    hero("My Documents", "Compare a sample document with a service's preparation checklist.", "DOCUMENT WORKSPACE")
    st.info("Files are processed in memory. Only the filename, type, size and comparison results are saved. Avoid real sensitive documents in this shared demo.")
    selected = st.session_state.get("selected_service")
    ids = [s.id for s in CATALOG]
    sid = st.selectbox("Service checklist", ids, index=ids.index(selected) if selected in ids else 0,
                       format_func=lambda x: BY_ID[x].name)
    from .assistant import make_guide
    guide = make_guide(BY_ID[sid], prefs["country"], prefs["region"], prefs["city"])
    st.write("Preparation items", guide["documents"])
    upload = st.file_uploader("Choose a sample PDF, DOCX or image", type=["pdf", "docx", "png", "jpg", "jpeg"])
    if upload:
        st.caption(f"{upload.name} · {upload.type} · {upload.size:,} bytes")
        if upload.size > 10_000_000:
            st.warning("Choose a file under 10 MB.")
        elif st.button("Analyze sample"):
            try:
                with st.spinner("Extracting text"):
                    result = analyze(upload.name, upload.getvalue(), guide["documents"])
                state["documents"].append({"id": str(uuid4()), "name": upload.name, "type": upload.type,
                    "size": upload.size, "service": sid, **result})
                save(workspace, state)
            except Exception:
                st.warning("Text extraction failed. Image OCR requires Tesseract. Try a text PDF or DOCX.")
    st.subheader("Comparison history")
    for doc in reversed(state["documents"]):
        with st.container(border=True):
            st.markdown("**" + doc["name"] + "**")
            st.caption(f'{BY_ID[doc["service"]].name} · {doc["size"]:,} bytes')
            if not doc["readable"]:
                st.warning("No readable text was extracted. Review the original file.")
            st.dataframe(pd.DataFrame(doc["comparison"]), hide_index=True, width='stretch')
            for expiry in doc["expiry"]:
                st.write("Possible expiry:", expiry["date"], "·", "Possibly expired" if expiry["possibly_expired"] else "Review date")
            st.caption("Text matches do not establish authenticity or official acceptance.")
            if st.button("Remove comparison", key="remove_doc_" + doc["id"]):
                state["documents"] = [d for d in state["documents"] if d["id"] != doc["id"]]
                save(workspace, state)

def applications(workspace, state, prefs):
    hero("My Applications", "Track your own application records and next actions.", "PERSONAL TRACKER")
    st.caption("Statuses are user-reported. OneDesk does not access official application tracking systems.")
    records = state["applications"]
    options = ["New application", *[a["id"] for a in records]]
    by_id = {a["id"]: a for a in records}
    chosen = st.selectbox("Record", options, format_func=lambda x: "New application" if x == "New application" else by_id[x]["service"] + " · " + by_id[x]["status"])
    old = by_id.get(chosen, {})
    with st.form("application_form_" + chosen):
        seed = BY_ID.get(st.session_state.get("application_service"))
        service = st.text_input("Service name", value=old.get("service", seed.name if seed and not old else ""))
        country = st.text_input("Country", value=old.get("country", prefs["country"]))
        reference = st.text_input("Application reference (optional)", value=old.get("reference", ""))
        applied = st.date_input("Application date", value=date.fromisoformat(old["date"]) if old.get("date") else date.today())
        status = st.selectbox("Current status", STATUSES, index=STATUSES.index(old.get("status", "Not Started")))
        action = st.text_input("Next action", value=old.get("action", ""))
        notes = st.text_area("Notes", value=old.get("notes", ""))
        deadline = st.date_input("Deadline (optional)", value=date.fromisoformat(old["deadline"]) if old.get("deadline") else None)
        submitted = st.form_submit_button("Save application", type="primary")
    if submitted:
        if not service.strip() or not country.strip():
            st.warning("Enter a service name and country.")
        else:
            record = dict(id=old.get("id", str(uuid4())), service=service, country=country, reference=reference,
                          date=applied.isoformat(), status=status, action=action, notes=notes,
                          deadline=deadline.isoformat() if deadline else "")
            state["applications"] = [a for a in records if a["id"] != record["id"]] + [record]
            st.session_state.pop("application_service", None)
            save(workspace, state)
    if old and st.button("Delete selected application"):
        state["applications"] = [a for a in records if a["id"] != chosen]
        save(workspace, state)
    if records:
        st.dataframe(pd.DataFrame(records).drop(columns=["id"]), hide_index=True, width='stretch')

def reminders(workspace, state, prefs):
    hero("Reminders & Deadlines", "Keep track of appointments, expiries and important dates.", "PERSONAL PLANNER")
    st.caption("Reminders are stored for review. Automatic background notifications are unavailable in this deployment.")
    records = state["reminders"]
    by_id = {r["id"]: r for r in records}
    chosen = st.selectbox("Reminder", ["New reminder", *by_id], format_func=lambda x: "New reminder" if x == "New reminder" else by_id[x]["title"])
    old = by_id.get(chosen, {})
    with st.form("reminder_form_" + chosen):
        title = st.text_input("Title", value=old.get("title", ""))
        kind = st.selectbox("Type", ["Deadline", "Appointment", "Document expiry", "Personal"],
                            index=["Deadline", "Appointment", "Document expiry", "Personal"].index(old.get("kind", "Personal")))
        due = st.date_input("Date", value=date.fromisoformat(old["due"]) if old.get("due") else date.today())
        description = st.text_area("Description", value=old.get("description", ""))
        completed = st.checkbox("Completed", value=old.get("completed", False))
        submitted = st.form_submit_button("Save reminder", type="primary")
    if submitted:
        if not title.strip():
            st.warning("Enter a reminder title.")
        else:
            record = dict(id=old.get("id", str(uuid4())), title=title, kind=kind, due=due.isoformat(),
                          description=description, completed=completed)
            state["reminders"] = [r for r in records if r["id"] != record["id"]] + [record]
            save(workspace, state)
    if old and st.button("Delete selected reminder"):
        state["reminders"] = [r for r in records if r["id"] != chosen]
        save(workspace, state)
    for r in sorted(records, key=lambda r: r["due"]):
        st.write(("✓ " if r["completed"] else "◷ ") + r["due"], "·", r["title"], "·", r["kind"])

def saved(workspace, state, prefs):
    hero("Saved Services", "Revisit guides you have saved to this workspace.", "YOUR COLLECTION")
    for sid in state["saved"]:
        if sid not in BY_ID:
            continue
        a, b = st.columns([4, 1])
        a.button(BY_ID[sid].name, key="saved_" + sid, on_click=go,
                 args=("Explore Services", sid, BY_ID[sid].category), width='stretch')
        if b.button("Remove", key="unsave_" + sid):
            state["saved"].remove(sid)
            save(workspace, state)
    if not state["saved"]:
        st.info("Save a guide from Explore Services to find it here.")

def save_hub_location(workspace):
    updated = {"country": st.session_state["hub_country"], "region": st.session_state["hub_region"].strip(),
               "city": st.session_state["hub_city"].strip(), "language": st.session_state["language"]}
    for key, value in updated.items():
        st.session_state[key] = value
    current = workspace.load()
    current["preferences"] = updated
    persist(workspace, current)

def global_hub(workspace, state, prefs):
    hero("Global Hub", "Set your jurisdiction to tailor service guides and find relevant official links.", "LOCATION WORKSPACE")
    with st.form("hub_location"):
        st.selectbox("Country", ["", *COUNTRIES], index=["", *COUNTRIES].index(prefs["country"]), key="hub_country")
        st.text_input("State / province / region", value=prefs["region"], key="hub_region")
        st.text_input("City", value=prefs["city"], key="hub_city")
        st.form_submit_button("Save location", on_click=save_hub_location, args=(workspace,))
    suggestions = REGIONS.get(prefs["country"], [])
    if suggestions:
        st.caption("Regional suggestions · " + ", ".join(suggestions))
    st.button("Browse services for this location", on_click=go, args=("Explore Services",), type="primary")

def resources(workspace, state, prefs):
    hero("Resources", "Open your preparation tools and personal workspace.", "WORKSPACE TOOLS")
    for title, destination in [("AI Assistant", "AI Assistant"), ("Document analysis", "My Documents"),
                               ("Application tracker", "My Applications"), ("Reminders & deadlines", "Reminders & Deadlines"),
                               ("Saved services", "Saved Services"), ("Workspace settings", "Settings")]:
        st.button(title, key="resource_" + destination, on_click=go, args=(destination,), width="stretch")

def contact(workspace, state, prefs):
    hero("Contact & Help", "Prepare a support note or find the responsible service authority.", "HELP DESK")
    st.write("For official decisions or application questions, use the authority's contact details in the relevant service guide.")
    st.button("Explore service sources", on_click=go, args=("Explore Services",))
    st.subheader("Prepare a support note")
    st.caption("No support inbox is connected. Download a draft to share through your preferred contact channel.")
    note = st.text_area("Describe the issue without personal or credential information")
    st.download_button("Download note", data=note, file_name="onedesk-support-note.txt", disabled=not note.strip())
