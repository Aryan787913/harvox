"""Fuzzy matching for country / crop / region names on a noisy phone line.

Multilingual aliases + normalisation + difflib with a safety threshold.
Below threshold we return None and the agent asks again (never guesses).
"""
from __future__ import annotations

import difflib
import re
import unicodedata

from .data import COUNTRIES, CROPS

_THRESHOLD = 0.72


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.strip().lower())
    # keep Devanagari; strip Latin accents so "maíz" == "maiz"
    text = "".join(ch for ch in text
                   if not unicodedata.combining(ch) or "\u0900" <= ch <= "\u097f")
    text = re.sub(r"[^a-z\u0900-\u097f ]", " ", text)
    text = re.sub(r"(.)\1+", r"\1", text)  # pyaaz -> pyaz
    return re.sub(r"\s+", " ", text).strip()


def _best_match(text: str, catalogue: dict[str, list[str]]) -> str | None:
    heard = _norm(text)
    if not heard:
        return None
    for key, aliases in catalogue.items():
        for alias in aliases:
            a = _norm(alias)
            if a and (heard == a or f" {a} " in f" {heard} "):
                return key
    best: tuple[str, float] | None = None
    for key, aliases in catalogue.items():
        for alias in aliases:
            na = _norm(alias)
            if not na:
                continue
            score = difflib.SequenceMatcher(None, heard, na).ratio()
            for word in heard.split():
                score = max(score, difflib.SequenceMatcher(None, word, na).ratio())
            if best is None or score > best[1]:
                best = (key, score)
    if best and best[1] >= _THRESHOLD:
        return best[0]
    return None


def match_country(text: str) -> str | None:
    return _best_match(text, {k: v["aliases"] + [v["name"]]
                              for k, v in COUNTRIES.items()})


def match_crop(text: str, country: str | None = None) -> str | None:
    """Match a crop; if country known, only crops priced there count."""
    catalogue = {k: v["aliases"] + list(v["names"].values())
                 for k, v in CROPS.items()
                 if country is None or k in COUNTRIES[country]["sample_prices"]}
    return _best_match(text, catalogue)


def match_region(text: str, country: str) -> str | None:
    regions = COUNTRIES[country]["regions"]
    return _best_match(text, {k: v["aliases"] + [k] for k, v in regions.items()})


_YES = {"yes", "yeah", "yep", "si", "sí", "sim", "oui", "ndiyo", "sawa",
        "haan", "han", "ha", "ji", "sahi", "correct", "theek", "thik",
        "ok", "okay", "हां", "हाँ", "जी", "सही", "ठीक"}
_NO = {"no", "nao", "não", "non", "hapana", "nahi", "nahin", "galat",
       "wrong", "नहीं", "नही", "गलत"}


def match_yes_no(text: str) -> bool | None:
    words = set(_norm(text).split()) | set(text.strip().lower().split())
    if words & _YES:
        return True
    if words & _NO:
        return False
    return None


_MARKERS = {
    "es": ["quiero", "vender", "precio", "mercado", "donde", "dónde", "cuanto",
           "cuánto", "gracias", "hola", "mi", "cosecha"],
    "pt": ["quero", "vender", "preco", "preço", "mercado", "onde", "quanto",
           "obrigado", "obrigada", "ola", "olá", "minha", "colheita"],
    "fr": ["je", "veux", "vendre", "prix", "marche", "marché", "merci",
           "bonjour", "mon", "recolte", "récolte"],
    "hinglish": ["hai", "mera", "meri", "mujhe", "kya", "bhav", "mandi",
                 "bechna", "chahiye", "batao", "mein", "pyaaz", "tamatar",
                 "aloo", "gehun", "haan"],
    "en": ["the", "price", "sell", "my", "what", "where", "market",
           "hello", "want", "crop", "harvest"],
}


def detect_language(text: str, current: str = "en") -> str:
    """Marker-word language detection for en/es/pt/fr/hi/hinglish.
    Keeps the current language when unsure (never flips on one word)."""
    if re.search(r"[\u0900-\u097f]", text):
        return "hi"
    t = f" {_norm(text)} "
    scores = {lang: sum(1 for m in markers if f" {_norm(m)} " in t)
              for lang, markers in _MARKERS.items()}
    best = max(scores, key=scores.get)
    if scores[best] >= 2 or (scores[best] == 1 and current == "en"
                             and best != "en"):
        return best
    return current
