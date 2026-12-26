from onedesk.i18n import (LANGUAGES, apply_direction, language_name, localized_streamlit as st,
                          set_language, valid_language)
from dotenv import load_dotenv

load_dotenv()

from onedesk import pages
from onedesk.feedback import persist
from onedesk.assistant import COUNTRIES
from onedesk.locations import CITY_SUGGESTIONS, REGIONS
from onedesk.storage import Workspace, initial_state
from onedesk.ui import NAV, NAV_ICONS, brand, hero, label, styles
from onedesk.visuals import VIEWS, nav_header
from onedesk.catalog import CATEGORIES
from onedesk.discovery_ui import nearby_page

st.set_page_config(page_title="OneDesk AI", page_icon="◈", layout="wide", initial_sidebar_state="collapsed")
styles()

@st.cache_resource
def get_workspace():
    return Workspace()

def open_workspace():
    """Open the configured workspace, with a separate local fallback if unavailable."""
    stage = "opening workspace"
    try:
        workspace = get_workspace()
        stage = "reading workspace"
        return workspace, workspace.load(), None
    except Exception as error:
        known_types = {"OperationalError", "DatabaseError", "ProgrammingError", "IntegrityError",
                       "InterfaceError", "ConnectionError", "TimeoutError", "ModuleNotFoundError",
                       "FileNotFoundError", "JSONDecodeError", "ValueError", "OSError"}
        category = type(error).__name__ if type(error).__name__ in known_types else "WorkspaceError"
        diagnostic = f"{stage}: {category}"
        try:
            workspace = Workspace(database_url="")
            return workspace, workspace.load(), diagnostic
        except Exception:
            return None, None, diagnostic

workspace, state, fallback_diagnostic = open_workspace()
if workspace is None:
    st.error("The workspace could not be opened. Check the database connection or local data path.")
    st.stop()
if fallback_diagnostic:
    st.warning("The configured workspace is unavailable. Using a separate local SQLite workspace. Changes will remain local and will not sync automatically. " + fallback_diagnostic)

mode = "fallback" if fallback_diagnostic else "postgres" if workspace.url else "sqlite"
reload_preferences = st.session_state.pop("reload_workspace_preferences", False)
if st.session_state.get("workspace_mode", mode) != mode or reload_preferences:
    for key, value in state["preferences"].items():
        st.session_state[key] = value
st.session_state["workspace_mode"] = mode
notice = st.session_state.pop("workspace_notice", None)
if notice:
    st.warning(notice)

for key, value in state["preferences"].items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("nav", "Dashboard")

def apply_navigation_query():
    view = st.query_params.get("view", "")
    category = st.query_params.get("category", "")
    language = st.query_params.get("lang", "")
    signature = (view, category, language)
    if signature == st.session_state.get("_navigation_query"):
        return
    st.session_state["_navigation_query"] = signature
    if view in VIEWS:
        st.session_state["nav"] = VIEWS[view]
        if view == "services" and category in CATEGORIES:
            st.session_state["selected_category"] = category
            st.session_state.pop("selected_service", None)
    if language in LANGUAGES:
        st.session_state["language"] = language
        # Consume the language action so a later refresh cannot restore an old choice.
        del st.query_params["lang"]
        st.session_state["_navigation_query"] = (view, category, "")

apply_navigation_query()
st.session_state["language"] = valid_language(st.session_state["language"])
set_language(st.session_state["language"])
apply_direction(st.session_state["language"])

def reset_location():
    st.session_state["region"] = ""
    st.session_state["city"] = ""

def reset_city():
    st.session_state["city"] = ""

def select_navigation(widget_key):
    st.session_state["nav"] = st.session_state[widget_key]

def render_sidebar(workspace):
    with st.sidebar:
        brand()
        language = st.session_state["language"]
        # Streamlit includes formatted option labels in widget identity. Keep the
        # canonical page separately so a translated widget cannot reset it.
        navigation_key = "navigation_widget_" + language
        st.session_state[navigation_key] = st.session_state["nav"]
        st.radio("Navigation", NAV, key=navigation_key,
                 format_func=lambda x: NAV_ICONS[NAV.index(x)] + "  " + label(x, language),
                 on_change=select_navigation, args=(navigation_key,))
        st.divider()
        st.markdown("**Location & language**")
        st.selectbox("Country", ["", *COUNTRIES], key="country", format_func=lambda x: x or "Select a country", on_change=reset_location)
        regions = list(REGIONS.get(st.session_state["country"], []))
        if st.session_state["region"] and st.session_state["region"] not in regions:
            regions.append(st.session_state["region"])
        st.selectbox("State / province / region", ["", *regions], key="region", accept_new_options=True,
                     placeholder="Select or enter a region", on_change=reset_city)
        cities = list(CITY_SUGGESTIONS.get((st.session_state["country"], st.session_state["region"]), []))
        if st.session_state["city"] and st.session_state["city"] not in cities:
            cities.append(st.session_state["city"])
        st.selectbox("City", ["", *cities], key="city", accept_new_options=True, placeholder="Select or enter a city")
        st.selectbox("Language", list(LANGUAGES), key="language", format_func=language_name)
        st.caption("Shared demo workspace")
        st.caption("PostgreSQL storage" if workspace.url else "Local SQLite storage")


render_sidebar(workspace)

prefs = {key: st.session_state[key] for key in ("country", "region", "city", "language")}
if prefs != state["preferences"]:
    state["preferences"] = prefs
    persist(workspace, state)

nav_header(st.session_state["nav"], prefs["language"])

def change_header_language():
    st.session_state["language"] = valid_language(st.session_state["header_language"])

# The header control replaces the HTML link menu. Its callback updates the same
# preference used by the sidebar, settings, and the assistant.
st.session_state["header_language"] = prefs["language"]
st.selectbox("Language", list(LANGUAGES), key="header_language",
             format_func=language_name, on_change=change_header_language, width=240)

def apply_settings():
    updated = {key: st.session_state["settings_" + key] for key in ("country", "region", "city", "language")}
    for key, value in updated.items():
        st.session_state[key] = value
    current = workspace.load()
    current["preferences"] = updated
    persist(workspace, current)

def settings_page():
    hero("Settings", "Manage your location, language and demo workspace data.", "WORKSPACE PREFERENCES")
    with st.form("settings_form"):
        st.selectbox("Country", ["", *COUNTRIES], index=["", *COUNTRIES].index(prefs["country"]), key="settings_country")
        st.text_input("Region", value=prefs["region"], key="settings_region")
        st.text_input("City", value=prefs["city"], key="settings_city")
        st.selectbox("Language", list(LANGUAGES), index=list(LANGUAGES).index(prefs["language"]),
                     key="settings_language", format_func=language_name)
        st.form_submit_button("Save preferences", on_click=apply_settings)
    st.subheader("Workspace data")
    st.write("This demo uses one shared workspace. Uploaded files are processed in memory. Comparison metadata and manually entered records are stored in the workspace.")
    st.caption("Local files may be temporary on Streamlit Community Cloud. Configure PostgreSQL for durable storage.")
    confirmed = st.checkbox("I understand this clears all shared demo records")
    if st.button("Clear workspace records", disabled=not confirmed):
        state.clear()
        state.update(initial_state())
        state["preferences"] = prefs
        persist(workspace, state)
        st.rerun()

def about_page():
    hero("About OneDesk AI", "An independent guidance platform for planning everyday service requests.", "PROJECT INFORMATION")
    st.write("OneDesk AI helps organize research, documents and personal application plans. It cannot issue documents, approve applications, submit payments or access protected government records.")
    st.markdown("### Coverage")
    st.write("The catalog provides preparation guidance across ten categories. Country-specific official links are available for selected services. Unconfirmed requirements, fees and processing times need review with the responsible authority.")
    st.markdown("### Data and integrations")
    st.write("The workspace is shared. Use fictional data. Groq summaries are optional. Document text is extracted in memory and is not saved by the workspace. Browser background alarms and official tracking integrations are unavailable.")
    st.markdown("### Professional guidance")
    st.write("Healthcare guidance is administrative. Consult qualified healthcare, legal or financial professionals for advice specific to your circumstances.")

routes = {"Dashboard": pages.dashboard, "AI Assistant": pages.chat, "Explore Services": pages.explore,
          "My Documents": pages.documents, "My Applications": pages.applications,
          "Reminders & Deadlines": pages.reminders, "Saved Services": pages.saved,
          "Global Hub": pages.global_hub, "Resources": pages.resources, "Contact": pages.contact,
          "Find Nearby": nearby_page}
page = st.session_state["nav"]
if page == "Settings":
    settings_page()
elif page == "About OneDesk AI":
    about_page()
else:
    routes[page](workspace, state, prefs)
st.divider()
st.caption("OneDesk AI is an independent guidance platform. Confirm requirements with the responsible authority.")
