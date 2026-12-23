import html
from uuid import uuid4
import streamlit as st
from .feedback import persist
from .catalog import CATEGORIES, CATALOG, BY_ID
from .assistant import make_guide, display_guide
from .reference import URDU_GUIDES
from .sources import retrieve
from .config import setting
from .workflows import deadline_candidates

NAV = ["Dashboard", "AI Assistant", "Explore Services", "My Documents", "My Applications",
       "Reminders & Deadlines", "Saved Services", "Settings", "About OneDesk AI"]
NAV_ICONS = ["◈", "✦", "▦", "▤", "◷", "◴", "☆", "⚙", "ⓘ"]
URDU = {"Dashboard": "ڈیش بورڈ", "AI Assistant": "AI معاون", "Explore Services": "خدمات تلاش کریں",
        "My Documents": "میری دستاویزات", "My Applications": "میری درخواستیں",
        "Reminders & Deadlines": "یاد دہانیاں", "Saved Services": "محفوظ خدمات",
        "Settings": "ترتیبات", "About OneDesk AI": "تعارف", "Verification Needed": "تصدیق درکار ہے"}

def label(text, language):
    return URDU.get(text, text) if language == "Urdu" else text

def styles():
    st.markdown("""<style>
    .stApp {background:radial-gradient(ellipse at 90% 0%,#1b2044 0%,transparent 32%),#0d1224}
    [data-testid="stSidebar"] {background:#11182d;border-right:1px solid #293351}
    [data-testid="stSidebar"] [data-testid="stRadio"] label {padding:5px 7px;border-radius:8px}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#232d4b}
    .block-container {max-width:1450px;padding-top:2rem;padding-bottom:3rem}
    .od-brand {display:flex;align-items:center;gap:11px;margin:4px 0 20px;color:#f2f3ff;font-size:24px;font-weight:750;letter-spacing:-1px}
    .od-mark {width:39px;height:39px;display:grid;place-items:center;border-radius:12px;background:linear-gradient(135deg,#5699ff,#8758ed);font-size:24px;box-shadow:0 5px 20px #6656ef55}
    .od-brand b {color:#a599ff}
    .od-kicker {font-size:11px;font-weight:700;letter-spacing:1.7px;color:#aaa1ff;text-transform:uppercase}
    .od-hero {position:relative;overflow:hidden;border:1px solid #4a4c84;border-radius:22px;padding:30px 34px;margin:8px 0 22px;background:linear-gradient(115deg,#182851,#302367 72%,#39256a);box-shadow:0 12px 35px #070a1844}
    .od-hero h1 {font-size:clamp(29px,4vw,49px);line-height:1.13;letter-spacing:-2px;margin:10px 0;color:#fff}
    .od-hero p {color:#cbd4f5;max-width:650px;font-size:16px;margin:6px 0 10px;line-height:1.6}
    .od-hero:after {content:"";position:absolute;width:220px;height:220px;right:-30px;top:-35px;border:1px solid #9d92ff77;border-radius:50%;box-shadow:0 0 0 20px #8d7eff18,0 0 0 43px #8d7eff12,0 0 0 68px #8d7eff0c;pointer-events:none}
    .od-card-title {font-size:17px;font-weight:700;color:#f2f2ff;letter-spacing:-.3px;margin:7px 0}
    .od-muted {color:#a6b3d2;font-size:13px;line-height:1.5}
    .od-icon {font-size:24px;display:inline-grid;place-items:center;width:43px;height:43px;border-radius:12px;background:#292952}
    .od-stat {border:1px solid #2d3756;border-radius:15px;background:#171f36;padding:15px 17px;min-height:85px}
    .od-stat strong {display:block;color:#f2f3ff;font-size:25px;line-height:1.2}
    [data-testid="stVerticalBlockBorderWrapper"] {border-color:#303a58!important;border-radius:15px!important;background:#151d33}
    .stButton button,.stDownloadButton button,.stLinkButton a {border-radius:10px!important}
    .od-rtl {direction:rtl;text-align:right;font-size:18px}
    @media(max-width:640px) {.block-container{padding:1.2rem 1rem 2rem}.od-hero{padding:20px}.od-hero:after{opacity:.3;width:130px;height:130px}.od-hero h1{letter-spacing:-1px}}
    </style>""", unsafe_allow_html=True)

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
    st.markdown(f'<div class="od-hero"><div class="od-kicker">{html.escape(kicker)}</div><h1>{html.escape(title)}</h1><p>{html.escape(description)}</p></div>', unsafe_allow_html=True)

def category_cards():
    items = list(CATEGORIES.items())
    for start in range(0, len(items), 3):
        cols = st.columns(3)
        for col, (name, (icon, description)) in zip(cols, items[start:start+3]):
            count = sum(s.category == name for s in CATALOG)
            with col, st.container(border=True):
                st.markdown(f'<span class="od-icon">{icon}</span><div class="od-card-title">{html.escape(name)}</div><div class="od-muted">{html.escape(description)}<br>{count} services</div>', unsafe_allow_html=True)
                st.button("Explore", key="category_" + name, on_click=go, args=("Explore Services", None, name), width='stretch')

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
    st.markdown(f'<div class="od-stat"><strong>{int(value)}</strong><span class="od-muted">{html.escape(label_text)}</span></div>', unsafe_allow_html=True)
