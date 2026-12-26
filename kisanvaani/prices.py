"""Mandi price tool: Agmarknet via data.gov.in, with cache + sample fallback.

Golden rule enforced here: prices only ever come from a fetched record or the
clearly-labelled bundled sample set. Nothing in this codebase invents a price.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

from .data import SAMPLE_DATE, SAMPLE_LABEL, SAMPLE_PRICES, SAMPLE_TRENDS

# Agmarknet "Current Daily Price of Various Commodities from Various Markets"
# resource on data.gov.in (Government Open Data Licence, attribution required).
AGMARKNET_RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"
AGMARKNET_URL = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE}"

_CACHE: dict[str, tuple[float, list["PriceQuote"]]] = {}
_CACHE_TTL = 6 * 3600  # Agmarknet updates daily; 6h cache is plenty


@dataclass
class PriceQuote:
    crop: str
    market: str          # market key (sample) or market name (live)
    modal_price: int     # Rs per quintal
    min_price: int | None = None
    max_price: int | None = None
    date: str = SAMPLE_DATE
    source: str = SAMPLE_LABEL  # "Agmarknet (data.gov.in)" when live
    is_sample: bool = True


def _sample_quotes(crop: str) -> list[PriceQuote]:
    return [
        PriceQuote(crop=crop, market=m, modal_price=p)
        for m, p in SAMPLE_PRICES.get(crop, {}).items()
    ]


def _fetch_live(crop_en: str) -> list[PriceQuote]:
    """Fetch live Agmarknet records for a commodity. Raises on any problem;
    caller falls back to sample data and says so."""
    import requests  # local import: core works without network deps

    key = os.environ["DATA_GOV_API_KEY"]
    resp = requests.get(
        AGMARKNET_URL,
        params={
            "api-key": key,
            "format": "json",
            "limit": 200,
            "filters[commodity]": crop_en,
        },
        timeout=8,
    )
    resp.raise_for_status()
    records = resp.json().get("records", [])
    quotes: list[PriceQuote] = []
    for r in records:
        try:
            quotes.append(PriceQuote(
                crop=crop_en,
                market=str(r["market"]).strip(),
                modal_price=int(float(r["modal_price"])),
                min_price=int(float(r["min_price"])),
                max_price=int(float(r["max_price"])),
                date=str(r.get("arrival_date", "")).strip(),
                source="Agmarknet (data.gov.in)",
                is_sample=False,
            ))
        except (KeyError, ValueError, TypeError):
            continue
    if not quotes:
        raise ValueError("no live records")
    return quotes


def get_prices(crop: str, crop_en: str) -> list[PriceQuote]:
    """Prices for a crop across markets. Live if a key is configured and the
    fetch succeeds; otherwise the labelled sample set. Cached 6h."""
    now = time.time()
    hit = _CACHE.get(crop)
    if hit and now - hit[0] < _CACHE_TTL:
        return hit[1]
    quotes: list[PriceQuote] | None = None
    if os.environ.get("DATA_GOV_API_KEY"):
        try:
            quotes = _fetch_live(crop_en)
        except Exception:
            quotes = None  # fall through to sample; source label tells truth
    if not quotes:
        quotes = _sample_quotes(crop)
    _CACHE[crop] = (now, quotes)
    return quotes


def price_trend(crop: str) -> str:
    """'rising' | 'falling' | 'steady' | 'unknown' from the bundled series.
    Unknown is a valid answer — we never fabricate a trend."""
    series = SAMPLE_TRENDS.get(crop)
    if not series or len(series) < 3:
        return "unknown"
    change = (series[-1] - series[0]) / series[0]
    if change > 0.03:
        return "rising"
    if change < -0.03:
        return "falling"
    return "steady"
