"""Fuzzy matching for crop / district names spoken over a noisy phone line.

Handles English, Hinglish transliteration and Devanagari aliases, plus common
STT confusions, via normalisation + difflib similarity with a safety threshold.
Below threshold we return None and the agent asks again (never guesses).
"""
from __future__ import annotations

import difflib
import re

from .data import CROPS, DISTRICTS

_THRESHOLD = 0.72


def _norm(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z\u0900-\u097f ]", " ", text)
    # collapse doubled letters: "pyaaz" -> "pyaz", "tamattar" -> "tamatar"
    text = re.sub(r"(.)\1+", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _best_match(text: str, catalogue: dict[str, dict]) -> tuple[str, float] | None:
    heard = _norm(text)
    if not heard:
        return None
    # exact alias (or alias contained in the sentence) wins immediately
    for key, info in catalogue.items():
        for alias in info["aliases"]:
            a = _norm(alias)
            if a and (heard == a or f" {a} " in f" {heard} "):
                return key, 1.0
    best: tuple[str, float] | None = None
    for key, info in catalogue.items():
        for alias in info["aliases"]:
            score = difflib.SequenceMatcher(None, heard, _norm(alias)).ratio()
            # also compare against each word heard (sentence input)
            for word in heard.split():
                score = max(score, difflib.SequenceMatcher(None, word, _norm(alias)).ratio())
            if best is None or score > best[1]:
                best = (key, score)
    if best and best[1] >= _THRESHOLD:
        return best
    return None


def match_crop(text: str) -> str | None:
    m = _best_match(text, CROPS)
    return m[0] if m else None


def match_district(text: str) -> str | None:
    m = _best_match(text, DISTRICTS)
    return m[0] if m else None


def match_yes_no(text: str) -> bool | None:
    t = _norm(text)
    yes = {"yes", "yeah", "yep", "haan", "han", "ha", "ji", "sahi", "correct",
           "theek", "thik", "ok", "okay", "हां", "हाँ", "जी", "सही", "ठीक"}
    no = {"no", "nahi", "nahin", "galat", "wrong", "नहीं", "नही", "गलत"}
    words = set(t.split())
    if words & yes:
        return True
    if words & no:
        return False
    return None


def detect_language(text: str, current: str = "hinglish") -> str:
    """Rough language detection: Devanagari -> hi; Hinglish markers -> hinglish;
    plain English -> en. Keeps current language when unsure."""
    if re.search(r"[\u0900-\u097f]", text):
        return "hi"
    t = f" {_norm(text)} "
    hinglish_markers = [" hai ", " mera ", " meri ", " mujhe ", " kya ", " bhav ",
                        " mandi ", " bechna ", " chahiye ", " batao ", " ka ", " ki ",
                        " mein ", " pyaaz ", " tamatar ", " aloo ", " gehu ", " haan "]
    if any(m in t for m in hinglish_markers):
        return "hinglish"
    english_markers = [" the ", " price ", " sell ", " my ", " what ", " where ",
                       " onion ", " tomato ", " wheat ", " market "]
    if any(m in t for m in english_markers):
        return "en"
    return current
