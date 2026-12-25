"""Streamlit-compatible navigation and visual styling."""
import html
from urllib.parse import urlencode
import streamlit as st

VIEWS = {"home": "Dashboard", "services": "Explore Services", "assistant": "AI Assistant",
         "documents": "My Documents", "applications": "My Applications", "reminders": "Reminders & Deadlines",
         "saved": "Saved Services", "settings": "Settings", "about": "About OneDesk AI",
         "global": "Global Hub", "resources": "Resources", "contact": "Contact"}
SLUGS = {v: k for k, v in VIEWS.items()}

ICONS = {
    "atom": '<ellipse cx="12" cy="12" rx="10" ry="4"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(120 12 12)"/><circle cx="12" cy="12" r="1"/>',
    "file": '<path d="M6 2h8l5 5v15H6zM14 2v6h5M9 12h7M9 16h7M9 19h5"/>',
    "visa": '<rect x="3" y="5" width="13" height="16" rx="2"/><circle cx="9.5" cy="12" r="3"/><path d="M6.5 12h6M9.5 9v6M15 6l6-4-2 6-3 1"/>',
    "study": '<path d="M2 9l10-5 10 5-10 5zM6 11v5q6 5 12 0v-5M22 9v7"/>',
    "gov": '<path d="M2 8l10-6 10 6zM4 10h16M5 19h14M3 22h18M7 10v9M12 10v9M17 10v9"/>',
    "career": '<rect x="2" y="7" width="20" height="14" rx="3"/><path d="M8 7V4h8v3M2 13h20M10 12v3h4v-3"/>',
    "award": '<circle cx="12" cy="9" r="6"/><path d="M8 14l-2 8 6-3 6 3-2-8M9 9l2 2 4-4"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18M5 7h14M5 17h14"/>',
}

def icon(name, size=24):
    name = name if name in ICONS else "atom"
    return f'<span aria-hidden="true" class="od-line-icon od-i-{name} od-is-{size}"></span>'

def link(view, **params):
    return "?" + html.escape(urlencode({"view": view, **params}), quote=True)

def nav_header(page, language):
    slug = SLUGS.get(page, "home")
    links = [("Home", "home"), ("Services", "services"), ("About", "about"),
             ("Global Hub", "global"), ("Resources", "resources"), ("Contact", "contact")]
    def nav_link(title, view):
        active = " active" if slug == view else ""
        return f'<a class="od-nav-link{active}" href="{link(view)}">{title}</a>'
    desktop = "".join(nav_link(t, v) for t, v in links)
    mobile = "".join(nav_link(t, v) for t, v in links + [("AI Assistant", "assistant"),
              ("My Documents", "documents"), ("My Applications", "applications"),
              ("Reminders", "reminders"), ("Saved Services", "saved"), ("Settings", "settings")])
    languages = (f'<a href="{link(slug, lang="English")}">English</a>'
                 f'<a href="{link(slug, lang="Urdu")}">اردو</a>')
    st.html(f'''<div class="od-topbar">
      <a class="od-logo" href="{link("home")}"><span class="od-logo-mark">{icon("atom", 32)}</span><span>OneDesk <b>AI</b></span></a>
      <nav class="od-desktop-nav" aria-label="Main navigation">{desktop}</nav>
      <div class="od-nav-actions"><details class="od-language"><summary>{"UR" if language == "Urdu" else "EN"} <span>⌄</span></summary><div>{languages}</div></details>
      <a class="od-cta" href="{link("assistant")}">Try OneDesk AI Free</a>
      <details class="od-mobile-menu"><summary>☰ <span>Menu</span></summary><nav aria-label="Mobile navigation">{mobile}</nav></details></div>
    </div>''')

FEATURES = [
    ("file", "AI Document Assistant", "documents", {}),
    ("visa", "Global Visa Assistance", "services", {"category": "Visa & Immigration"}),
    ("study", "Study Abroad & University Finder", "services", {"category": "University & Education"}),
    ("gov", "Government Services", "services", {"category": "Government & Public Services"}),
    ("career", "Job & Career Finder", "services", {"category": "Jobs & Employment"}),
    ("award", "Certificates & Applications", "services", {"category": "Certificates & Documents"}),
    ("atom", "AI Personal Assistant", "assistant", {}),
]

def featured_cards():
    cards = "".join(f'<a class="od-feature od-tone-{i % 3}" href="{link(view, **params)}">'
                    f'<span>{icon(symbol, 38)}</span><strong>{html.escape(title)}</strong></a>'
                    for i, (symbol, title, view, params) in enumerate(FEATURES))
    st.html(f'<div class="od-feature-grid">{cards}</div>')

def quick_links():
    items = [("visa", "Global Visa", "services", {"category": "Visa & Immigration"}),
             ("study", "Find University", "services", {"category": "University & Education"}),
             ("file", "Document AI", "documents", {}),
             ("gov", "Gov Services", "services", {"category": "Government & Public Services"}),
             ("career", "Careers", "services", {"category": "Jobs & Employment"})]
    links = "".join(f'<a href="{link(view, **params)}">{icon(symbol, 14)} {title}</a>'
                    for symbol, title, view, params in items)
    st.html(f'<div class="od-quick-links">{links}</div>')

def section_title(title, subtitle=""):
    st.markdown(f'<div class="od-section-title"><span>✦</span><h2>{html.escape(title)}</h2></div>'
                + (f'<p class="od-section-sub">{html.escape(subtitle)}</p>' if subtitle else ""), unsafe_allow_html=True)
