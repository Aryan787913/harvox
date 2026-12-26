"""Optional LLM narration layer (free-tier Gemini) with a numeric guard.

The agent is fully functional without any LLM key: templates carry the call.
If GEMINI_API_KEY is set, Gemini may rephrase a template reply for naturalness
— but the rephrased text is accepted ONLY if every number in it already exists
in the tool-derived original. Any invented number => discard, use template.
This is the code-level enforcement of "the LLM never invents prices".
"""
from __future__ import annotations

import os
import re


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def numbers_are_grounded(original: str, candidate: str) -> bool:
    """True iff candidate introduces no number absent from original."""
    return _numbers(candidate) <= _numbers(original)


def polish(text: str, lang: str) -> str:
    """Rephrase `text` naturally in `lang` via Gemini if configured and safe.
    Returns the original text on any failure — the call never depends on this."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return text
    try:
        import requests

        lang_name = {"hi": "Hindi (Devanagari)", "hinglish": "Hinglish (Roman Hindi)",
                     "en": "simple English", "es": "simple Spanish",
                     "pt": "simple Portuguese",
                     "fr": "simple French"}.get(lang, "simple English")
        prompt = (
            f"Rephrase this phone-call sentence naturally in {lang_name}, warm and "
            f"brief, for a farmer. Keep every number EXACTLY the same. "
            f"Do not add facts. Sentence: {text}"
        )
        resp = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.0-flash:generateContent",
            params={"key": key},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"temperature": 0.4, "maxOutputTokens": 200}},
            timeout=6,
        )
        resp.raise_for_status()
        candidate = (resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                     .strip().strip('"'))
        if candidate and numbers_are_grounded(text, candidate):
            return candidate
    except Exception:
        pass
    return text
