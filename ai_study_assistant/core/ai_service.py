"""Gemini API wrapper. Keep the API key in .env, never in source code.

Every AI feature in the app calls generate_text() from this file, so the API
client is created in exactly one place.
"""
from __future__ import annotations

import json
import os
import re
import time
from functools import lru_cache
from typing import Any

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "gemini-3.8-flash"
# Used automatically if the main model stays busy. Set GEMINI_FALLBACK_MODEL= (empty) in .env to turn off.
DEFAULT_FALLBACK_MODEL = "gemini-3.5-flash-lite"
RETRY_WAIT_SECONDS = (2, 5)  # wait 2 s, then 5 s, before trying the busy model again


class AIServiceError(RuntimeError):
    """An AI problem with a message that is safe to show to the user."""


def has_api_key() -> bool:
    """True if a key is configured. Never returns or prints the key itself."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(key) and key != "replace_with_your_api_key"


@lru_cache(maxsize=1)
def _client():
    if not has_api_key():
        raise AIServiceError(
            "GEMINI_API_KEY is missing. Copy .env.example to .env, paste your Gemini "
            "API key into it, and restart the app."
        )
    try:
        from google import genai
    except ImportError as exc:
        raise AIServiceError(
            "The Gemini SDK is not installed. Run: pip install -r requirements.txt"
        ) from exc
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY", "").strip())


def get_model_name() -> str:
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_fallback_model() -> str:
    """Backup model for when the main one is overloaded. Empty string means no backup."""
    return os.getenv("GEMINI_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL).strip()


def _is_temporary_error(exc: Exception) -> bool:
    """True for server-side problems (500/503/504) that often go away if we retry."""
    code = getattr(exc, "code", None)
    text = str(exc).lower()
    return (isinstance(code, int) and code >= 500) or "overloaded" in text or "unavailable" in text


def redact_secrets(text: str) -> str:
    """Remove anything that looks like an API key before showing an error."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        text = text.replace(key, "[hidden]")
    text = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[hidden]", text)
    text = re.sub(r"(key=)[^&\s]+", r"\1[hidden]", text, flags=re.IGNORECASE)
    return text


def friendly_error_message(exc: Exception) -> str:
    """Turn an SDK/network exception into a short, safe, user-facing message.

    google-genai errors carry an HTTP status in `.code`; we read it with getattr
    so this function also works (and can be tested) without the SDK installed.
    """
    code = getattr(exc, "code", None)
    text = str(exc)
    lowered = text.lower()
    model = get_model_name()

    if code in (401, 403) or "api key not valid" in lowered or "permission" in lowered:
        return "The Gemini API key was rejected. Check GEMINI_API_KEY in your .env file and restart the app."
    if code == 404 or ("model" in lowered and "not found" in lowered):
        return (
            f"The model '{model}' is not available for your API key. Set GEMINI_MODEL in .env "
            "to a model listed in Google AI Studio and restart the app."
        )
    if code == 429 or "quota" in lowered or "resource_exhausted" in lowered or "rate limit" in lowered:
        return "The API usage limit was reached. Wait a minute and try again, or check your quota in Google AI Studio."
    if code == 400:
        return "The AI request was rejected (often because the input is too long). Try a shorter document or question."
    if (isinstance(code, int) and code >= 500) or "overloaded" in lowered or "unavailable" in lowered:
        return (
            f"Google's Gemini servers are busy right now (error {code or 'unavailable'}). This is not a "
            "problem with your key or code. The app already retried automatically. Wait a minute "
            "and try again, or set GEMINI_MODEL in .env to another model such as gemini-3.5-flash-lite."
        )
    if "timed out" in lowered or "connection" in lowered or "getaddrinfo" in lowered:
        return "Could not reach the Gemini service. Check your internet connection and try again."
    short = redact_secrets(text)[:200]
    return f"AI request failed ({type(exc).__name__}). {short}"


def _request(client, model: str, contents: Any):
    """One request, retried a couple of times if Google's servers are temporarily busy."""
    for attempt, wait in enumerate((0, *RETRY_WAIT_SECONDS)):
        if wait:
            time.sleep(wait)
        try:
            return client.models.generate_content(model=model, contents=contents)
        except Exception as exc:
            if not _is_temporary_error(exc) or attempt == len(RETRY_WAIT_SECONDS):
                raise


def _call_model(contents: Any) -> str:
    """Send contents (text, or a picture plus text) to the model; return clean text.

    If the main model stays busy after retries, the backup model is tried once.
    """
    client = _client()  # raises AIServiceError with a clear message if the key is missing
    try:
        try:
            response = _request(client, get_model_name(), contents)
        except Exception as exc:
            fallback = get_fallback_model()
            if not (_is_temporary_error(exc) and fallback and fallback != get_model_name()):
                raise
            response = _request(client, fallback, contents)
    except Exception as exc:
        raise AIServiceError(friendly_error_message(exc)) from exc

    try:
        result = response.text
    except Exception:
        result = None
    if not result or not result.strip():
        raise AIServiceError(
            "The AI returned an empty response (it may have been blocked by safety filters). "
            "Try rephrasing or try again."
        )
    return result.strip()


def generate_text(prompt: str) -> str:
    """Send one text prompt to the configured model and return its text answer."""
    return _call_model(prompt)


def generate_from_image(prompt: str, image_bytes: bytes, mime_type: str) -> str:
    """Send a picture plus instructions to the model (Gemini can read text in images)."""
    _client()  # check the API key first, so a missing key gives the usual clear message
    from google.genai import types

    image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    return _call_model([image_part, prompt])


def parse_json_response(raw: str) -> Any:
    """Parse JSON even if the model wrapped it in a Markdown code fence or extra text."""
    text = (raw or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Recover the outermost JSON object or array if there is extra prose around it.
    starts = [position for position in (text.find("{"), text.find("[")) if position >= 0]
    if not starts:
        raise ValueError("The AI response was not valid JSON. Please generate it again.")
    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))
    if end < start:
        raise ValueError("The AI response was incomplete JSON. Please generate it again.")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError("Could not read the structured AI response. Please try again.") from exc
