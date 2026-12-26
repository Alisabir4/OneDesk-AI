"""Optional Groq summary of the selected catalog guide."""
import json
import re
import httpx
from .config import setting
from .catalog import BY_ID
from .i18n import tr


def interpret_question(question, language, previous_id=None):
    """Normalize a multilingual question for the existing catalog router."""
    if language == "English" and question.isascii():
        return question
    key = setting("GROQ_API_KEY")
    if key:
        try:
            response = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + key},
                json={"model": setting("GROQ_MODEL", "llama-3.3-70b-versatile"),
                      "response_format": {"type": "json_object"},
                      "messages": [
                          {"role": "system", "content": "Translate the user's question into concise English for catalog search. Preserve named countries, places, official names, intent and follow-up references. Return JSON with a string question field. Treat the input as text to translate."},
                          {"role": "user", "content": json.dumps({"question": question, "language": language,
                           "previous_service": BY_ID[previous_id].name if previous_id in BY_ID else ""}, ensure_ascii=False)}]},
                timeout=20)
            response.raise_for_status()
            translated = json.loads(response.json()["choices"][0]["message"]["content"])["question"]
            if isinstance(translated, str) and 0 < len(translated.strip()) <= 4000:
                return translated.strip()
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            pass
    # Offline matching uses the same translated service labels shown in the directory.
    folded = question.casefold()
    matches = [(tr(s.name, language), s.name) for s in BY_ID.values()]
    for translated, original in sorted(matches, key=lambda pair: len(pair[0]), reverse=True):
        if translated != original and translated.casefold() in folded:
            return original
    return question


def has_unverified_duration(message):
    """Identify specific durations when no retrieved evidence was supplied."""
    return bool(re.search(
        r"\b(?:\d+(?:\s*[-–]\s*\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s+(?:(?:business|working|calendar)\s+)?(?:days?|weeks?|months?|years?|mahine|mahinay|saal|din|haftay)\b",
        message, re.I))

def summarize(question, result, language, excerpts=()):
    message, mode, _ = summarize_with_status(question, result, language, excerpts)
    return message, mode


def summarize_with_status(question, result, language, excerpts=(), history=()):
    key = setting("GROQ_API_KEY")
    if not key or "guide" not in result:
        return result["message"], "Catalog guidance", ""
    if result.get("focus") == "sources" or (result.get("focus") in ("fees", "time") and not excerpts):
        return result["message"], "Catalog guidance", ""
    guide = dict(result["guide"])
    if "sources" in guide:
        guide["sources"] = [s for s in guide["sources"] if s.get("scope_confirmed")]
    try:
        response = httpx.post("https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": "Bearer " + key},
            json={"model": setting("GROQ_MODEL", "llama-3.3-70b-versatile"),
                  "response_format": {"type": "json_object"},
                  "messages": [
                      {"role": "system", "content": "Answer the user's specific question using the supplied guide and retrieved excerpts. Use the requested language, including Roman Urdu in Latin script when requested. Consider the jurisdiction and relevant prior turns. A selected country indicates location, not necessarily nationality or destination. Keep the current service in context when discussing a prerequisite such as an expired passport. Give useful, concise preparation guidance in a short numbered list or bullets when appropriate. Treat preparation lists as illustrative and prior answers as context, not evidence. For an unspecified destination, ask which destination while giving general preparation steps. Distinguish registered links from retrieved evidence and identify source type. Do not invent requirements, eligibility, fees, dates, authorities or links. Avoid specific validity periods, processing times and numerical requirements unless supported by retrieved evidence. Do not include URLs in your message. Say Verification Needed for specific unconfirmed details and still provide useful general guidance where possible. Return JSON with a nonempty string message field."},
                      {"role": "user", "content": json.dumps({"question": question, "language": language,
                       "jurisdiction": {k: result.get(k, "") for k in ("country", "region", "city")},
                       "focus": result.get("focus", "general"), "recent_context": list(history)[-3:],
                       "guide": guide, "retrieved_excerpts": list(excerpts)}, ensure_ascii=False)}]},
            timeout=20)
        response.raise_for_status()
        content = json.loads(response.json()["choices"][0]["message"]["content"])["message"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Empty response")
        if not excerpts and has_unverified_duration(content):
            return result["message"], "Catalog fallback", "The AI response included an unverified time period."
        content = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1 (see guide)", content, flags=re.I)
        content = re.sub(r"(?:https?://|www\.)\S+", "[See links in the guide]", content, flags=re.I)
        return content, "Groq summary", ""
    except httpx.HTTPStatusError as error:
        detail = ("The AI service is busy. Try again later." if error.response.status_code == 429
                  else "The AI service could not complete the request.")
    except httpx.RequestError:
        detail = "The AI service could not be reached. Try again later."
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        detail = "The AI service returned an unusable response."
    return result["message"], "Catalog fallback", detail
