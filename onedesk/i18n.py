"""Shared language choices, translation lookup and Streamlit presentation helpers."""
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
import html
import json
import re

import streamlit as _st

# Stable values are stored in preferences. Native names are for display only.
LANGUAGES = {
    "English": ("EN", "English"),
    "Urdu": ("UR", "اردو"),
    "German": ("DE", "Deutsch"),
    "French": ("FR", "Français"),
    "Spanish": ("ES", "Español"),
    "Arabic": ("AR", "العربية"),
    "Chinese (Simplified)": ("ZH", "简体中文"),
    "Hindi": ("HI", "हिन्दी"),
    "Portuguese": ("PT", "Português"),
    "Italian": ("IT", "Italiano"),
    "Turkish": ("TR", "Türkçe"),
    "Japanese": ("JA", "日本語"),
}
RTL_LANGUAGES = frozenset(("Urdu", "Arabic"))
_language = ContextVar("onedesk_language", default="English")


def valid_language(language):
    return language if language in LANGUAGES else "English"


def set_language(language):
    _language.set(valid_language(language))


def language_name(language):
    return f"{language} · {LANGUAGES[language][1]}" if language in LANGUAGES else language


def direction(language=None):
    return "rtl" if (language or _language.get()) in RTL_LANGUAGES else "ltr"


@lru_cache(maxsize=1)
def translations():
    path = Path(__file__).with_name("translations.json")
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    from .core_translations import core_translations
    for language, entries in core_translations().items():
        data.setdefault(language, {}).update(entries)
    from .discovery_translations import discovery_translations
    for language, entries in discovery_translations().items():
        data.setdefault(language, {}).update(entries)
    from .discovery_messages import discovery_messages
    for language, entries in discovery_messages().items():
        data.setdefault(language, {}).update(entries)
    return data


def tr(text, language=None):
    if not isinstance(text, str):
        return text
    language = valid_language(language or _language.get())
    return translations().get(language, {}).get(text, text)


def localize_result(result, language):
    """Localize catalog fallback text without altering stored guide identifiers."""
    if language == "English":
        return result
    result = dict(result)
    messages = {
        "greeting": "Hello! Choose a country and tell me which service you need.",
        "location": "Select a country to see location-aware guidance.",
        "clarify": "Which service do you need? Try a passport, student visa, scholarship or appointment.",
    }
    if result.get("intent") in messages:
        result["message"] = tr(messages[result["intent"]], language)
        if result.get("choices"):
            result["message"] += "\n" + ", ".join(tr(name, language) for name in result["choices"])
        return result
    guide = result.get("guide")
    focus = result.get("focus")
    if guide and focus == "documents":
        result["message"] = tr("Preparation checklist", language) + ":\n" + "\n".join(
            "- " + tr(item, language) for item in guide["documents"])
    elif guide and focus == "steps":
        result["message"] = tr("Application steps", language) + ":\n" + "\n".join(
            f"{i}. {tr(item, language)}" for i, item in enumerate(guide["steps"], 1))
    elif guide and focus in ("fees", "time", "tracking", "eligibility", "visit", "missing"):
        result["message"] = tr(guide[focus], language)
    else:
        result["message"] = tr(result["message"], language)
    return result


def translated_markup(text):
    if not isinstance(text, str):
        return text
    direct = tr(text)
    if direct != text:
        return direct
    match = re.fullmatch(r"(\*\*|### |## |# )(.+?)(\*\*)?", text)
    if match:
        return match[1] + tr(match[2]) + (match[3] or "")
    return text


def apply_direction(language):
    rtl = direction(language) == "rtl"
    css = """
    .stApp, [data-testid="stSidebar"], .od-topbar { direction: rtl; }
    .stApp [data-testid="stMarkdownContainer"], .stApp label,
    .stApp input, .stApp textarea { text-align: start; }
    .od-language > div, .od-mobile-menu nav { left: 0; right: auto; }
    """ if rtl else ""
    if language in ("Chinese (Simplified)", "Japanese", "Hindi", "Urdu", "Arabic"):
        css += """
        .stApp { font-family: "Noto Sans", "Noto Sans CJK SC", "Noto Sans JP",
          "Noto Nastaliq Urdu", "Noto Sans Arabic", "Noto Sans Devanagari",
          "Arial", sans-serif; }
        """
    if css:
        _st.html("<style>" + css + "</style>")


class LocalizedStreamlit:
    """Translate widget labels without changing widget values or stored identifiers."""
    _widgets = {"button", "download_button", "link_button", "selectbox", "radio",
                "text_input", "text_area", "date_input", "checkbox", "file_uploader",
                "chat_input", "form_submit_button", "expander"}
    _text = {"write", "markdown", "caption", "subheader", "header", "title", "text",
             "info", "warning", "error", "success", "spinner"}

    def __getattr__(self, name):
        original = getattr(_st, name)
        if name not in self._widgets | self._text:
            return original

        def localized(*args, **kwargs):
            args = list(args)
            if args and isinstance(args[0], str):
                args[0] = translated_markup(args[0])
            if name == "write":
                for i, value in enumerate(args):
                    if isinstance(value, str):
                        args[i] = translated_markup(value)
                    elif isinstance(value, (list, tuple)) and all(isinstance(v, str) for v in value):
                        args[i] = [tr(v) for v in value]
            for key in ("label", "placeholder", "help"):
                if isinstance(kwargs.get(key), str):
                    kwargs[key] = tr(kwargs[key])
            if name in ("selectbox", "radio"):
                formatter = kwargs.get("format_func", str)
                widget_language = _language.get()
                kwargs["format_func"] = lambda value: tr(formatter(value), widget_language)
            return original(*args, **kwargs)
        return localized


localized_streamlit = LocalizedStreamlit()
