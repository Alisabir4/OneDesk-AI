"""Optional Groq summary of the selected catalog guide."""
import json
import httpx
from .config import setting

def summarize(question, result, language, excerpts=()):
    message, mode, _ = summarize_with_status(question, result, language, excerpts)
    return message, mode


def summarize_with_status(question, result, language, excerpts=()):
    key = setting("GROQ_API_KEY")
    if not key or "guide" not in result:
        return result["message"], "Catalog guidance", ""
    try:
        response = httpx.post("https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": "Bearer " + key},
            json={"model": setting("GROQ_MODEL", "llama-3.3-70b-versatile"),
                  "response_format": {"type": "json_object"},
                  "messages": [
                      {"role": "system", "content": "Summarize the supplied service guide in the requested language. Use only supplied facts. Do not invent requirements, fees, dates or links. Return JSON with a string message field."},
                      {"role": "user", "content": json.dumps({"question": question, "language": language,
                       "guide": result["guide"], "retrieved_excerpts": list(excerpts)}, ensure_ascii=False)}]},
            timeout=20)
        response.raise_for_status()
        content = json.loads(response.json()["choices"][0]["message"]["content"])["message"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Empty response")
        return content, "Groq summary", ""
    except httpx.HTTPStatusError as error:
        detail = ("The AI service is busy. Try again later." if error.response.status_code == 429
                  else "The AI service could not complete the request.")
    except httpx.RequestError:
        detail = "The AI service could not be reached. Try again later."
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        detail = "The AI service returned an unusable response."
    return result["message"], "Catalog fallback", detail
