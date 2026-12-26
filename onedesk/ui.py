import html
from uuid import uuid4
from .i18n import localized_streamlit as st, tr
from .feedback import persist
from .catalog import CATEGORIES, CATALOG, BY_ID
from .assistant import make_guide, display_guide
from .reference import URDU_GUIDES
from .sources import retrieve
from .config import setting
from .workflows import deadline_candidates

NAV = ["Dashboard", "AI Assistant", "Explore Services", "My Documents", "My Applications",
       "Reminders & Deadlines", "Saved Services", "Global Hub", "Resources", "Contact", "Settings", "About OneDesk AI", "Find Nearby"]
NAV_ICONS = ["◈", "✦", "▦", "▤", "◷", "◴", "☆", "◎", "▥", "✉", "⚙", "ⓘ", "⌖"]
URDU = {"Dashboard": "ڈیش بورڈ", "AI Assistant": "AI معاون", "Explore Services": "خدمات تلاش کریں",
        "My Documents": "میری دستاویزات", "My Applications": "میری درخواستیں",
        "Reminders & Deadlines": "یاد دہانیاں", "Saved Services": "محفوظ خدمات",
        "Settings": "ترتیبات", "About OneDesk AI": "تعارف", "Verification Needed": "تصدیق درکار ہے"}

def label(text, language):
    return tr(text, language)

def styles():
    from .theme import apply_theme
    apply_theme()

def brand():
    st.sidebar.markdown('<div class="od-brand"><span class="od-mark">◈</span><span>OneDesk <b>AI</b></span></div>', unsafe_allow_html=True)

def go(page, service_id=None, category=None):
    st.session_state["nav"] = page
    if category and not service_id:
        st.session_state.pop("selected_service", None)
    if service_id:
        st.session_state["selected_service"] = service_id
    if category:
        st.session_state["selected_category"] = category

def hero(title, description, kicker="PERSONAL SERVICES WORKSPACE"):
    st.markdown(f'<div class="od-hero"><div class="od-kicker">{html.escape(tr(kicker))}</div><h1>{html.escape(tr(title))}</h1><p>{html.escape(tr(description))}</p></div>', unsafe_allow_html=True)

def category_cards():
    from .visuals import icon, link
    symbols = ["visa", "study", "career", "award", "gov", "award", "gov", "file", "study", "atom"]
    cards = []
    for (name, (_, description)), symbol in zip(CATEGORIES.items(), symbols):
        count = sum(s.category == name for s in CATALOG)
        cards.append(f'<a class="od-category-card" href="{link("services", category=name)}">'
                     f'<span class="od-icon">{icon(symbol)}</span><strong>{html.escape(tr(name))}</strong>'
                     f'<span class="od-muted">{html.escape(tr(description))} · {count} {html.escape(tr("services"))}</span>'
                     f'<span class="od-card-action">{html.escape(tr("Explore →"))}</span></a>')
    st.html('<div class="od-category-grid">' + "".join(cards) + '</div>')

def guide_view(service, prefs, workspace=None, state=None):
    guide = make_guide(service, prefs["country"], prefs["region"], prefs["city"])
    guide = display_guide(guide, service, prefs["language"])
    st.subheader(service.name)
    st.caption(f'{guide["jurisdiction"]} · {guide["status"]}')
    st.write(guide["description"])
    st.markdown("**Responsible authority**")
    st.write(guide["authority"])
    st.markdown("**Who can apply and eligibility**")
    st.write(guide["who"], guide["eligibility"])
    st.markdown("**" + ("دستاویزات کی فہرست" if prefs["language"] == "Urdu" else "Preparation checklist") + "**")
    st.caption("Confirm each item with the authority. This list can vary by applicant and location.")
    def update_checklist():
        current = workspace.load()
        current["checklists"][service.id] = [d for d in guide["documents"] if st.session_state.get(f"check_{service.id}_{d}", False)]
        persist(workspace, current)
    for item in guide["documents"]:
        checked = item in (state or {}).get("checklists", {}).get(service.id, [])
        st.checkbox(item, value=checked, key=f"check_{service.id}_{item}",
                    on_change=update_checklist if workspace else None)
    with st.expander("How to obtain missing documents"):
        for item, instruction in guide["document_help"].items():
            st.write(item, "·", instruction)
    st.markdown("**" + ("درخواست کے مراحل" if guide.get("translated") else "Application steps") + "**")
    for i, step in enumerate(guide["steps"], 1):
        st.write(f"{i}. {step}")
    with st.expander("Missing documents and common mistakes"):
        st.write(guide["missing"])
        st.write(guide["mistakes"])
    with st.expander("Application channels, costs and tracking"):
        for title, key in [("Online application", "online"), ("Appointment or visit", "visit"),
                           ("Fees", "fees"), ("Processing time", "time"), ("Tracking", "tracking")]:
            st.markdown("**" + title + "**")
            st.write(guide[key])
    st.caption(guide["note"])
    st.markdown("**Official sources**")
    if not guide["sources"]:
        st.info("Verification Needed. No relevant official source is registered for this location and service.")
    for item in guide["sources"]:
        url = item["url"]
        st.write(f'{item["organization"]} · {item["kind"]}')
        st.caption(f'{prefs["country"]} · {item["region"] or "National / provider scope"} · {url}')
        if not item["scope_confirmed"]:
            st.warning("This source covers " + item["region"] + ". Confirm the applicable region.")
        st.link_button(item["title"], url)
        checks = st.session_state.setdefault("source_checks", {})
        if st.button("Retrieve official page", key=f"fetch_{service.id}_{url}"):
            try:
                with st.spinner("Retrieving the official page"):
                    checks[url] = retrieve(item)
            except Exception:
                st.warning("The page could not be retrieved. Verification Needed.")
        if url in checks:
            st.caption("Page retrieved " + checks[url]["checked"] + ". Requirements still need confirmation.")
            with st.expander("Retrieved page text"):
                st.write(checks[url]["text"][:6000])
            if workspace:
                for candidate in deadline_candidates(checks[url]["text"]):
                    key = f"{service.id}_{candidate}_{url}"
                    confirmed = st.checkbox("I confirmed the date and its relevance on the official page", key="date_confirm_" + key)
                    if st.button("Add reminder for " + candidate, key="date_add_" + key, disabled=not confirmed):
                        current = workspace.load()
                        current["reminders"].append({"id": str(uuid4()), "title": service.name + " deadline",
                            "kind": "Deadline", "due": candidate, "description": "Source: " + url, "completed": False})
                        persist(workspace, current)
                        st.success("Personal reminder added.")
        else:
            st.caption("Verification Needed · Page not retrieved in this session")
    st.markdown("**How OneDesk AI helps**")
    st.write(guide["help"])
    return guide

def preparation_tools(service):
    from .workflows import compare_role, draft
    if service.name in ("CV / Resume Analysis", "CV Improvement", "Eligibility / Qualification Matching", "Job Recommendations"):
        st.subheader("Compare a role description")
        st.caption("Use fictional or non-sensitive text. This highlights wording for your own review.")
        cv = st.text_area("Your experience or CV excerpt", key="tool_cv_" + service.id)
        role = st.text_area("Role description", key="tool_role_" + service.id)
        if st.button("Compare wording", key="compare_" + service.id) and cv and role:
            overlap, missing = compare_role(cv, role)
            st.write("Shared terms", overlap)
            st.write("Terms to review", missing)
            st.caption("Only add experience you actually have. This comparison cannot determine hiring eligibility.")
    if service.name in ("Cover Letter Generation", "SOP / Personal Statement Guidance",
                        "Recommendation Letter Guidance", "Application Writing"):
        st.subheader("Draft a starting letter")
        recipient = st.text_input("Role, program or recipient", key="tool_recipient_" + service.id)
        details = st.text_area("Relevant details", key="tool_details_" + service.id)
        if st.button("Prepare draft", key="draft_" + service.id) and recipient and details:
            st.text_area("Editable draft", value=draft(service.name, recipient, details), height=220)
    if service.name == "Official Letter Explanation":
        text = st.text_area("Paste a fictional letter excerpt")
        if st.button("Identify action lines") and text:
            lines = [line for line in text.splitlines() if any(w in line.casefold() for w in ("please", "must", "submit", "respond", "date", "deadline"))]
            st.write(lines or "No explicit action lines found. Review the sender's instructions.")

def stat(label_text, value):
    st.markdown(f'<div class="od-stat"><strong>{int(value)}</strong><span class="od-muted">{html.escape(tr(label_text))}</span></div>', unsafe_allow_html=True)
