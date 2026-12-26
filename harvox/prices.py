"""Price tool: global sources with cache + labelled sample fallback.

Verified reachable from the build VM on 26 Dec 2026 (see hackathon log):
- Open-Meteo forecast + geocoding: live, no key (weather.py).
- FAO GIEWS FPMA food-price tool: reachable, but no simple no-key
  per-market JSON API found -> documented integration path, not faked.
- World Bank API: reachable (indicators; Pink Sheet is a monthly file,
  not a live per-market feed) -> benchmark context only.
- USDA QuickStats: reachable, needs free key. USDA MARS API: 403 no key.
- India Agmarknet via data.gov.in: needs free key (DATA_GOV_API_KEY).

Golden rule: prices only ever come from a fetched record or the
clearly-labelled bundled sample set. Nothing here invents a price.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

from .data import COUNTRIES, CROPS, SAMPLE_DATE, SAMPLE_LABEL

AGMARKNET_RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"
AGMARKNET_URL = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE}"

_CACHE: dict[tuple[str, str], tuple[float, list["PriceQuote"]]] = {}
_CACHE_TTL = 6 * 3600


@dataclass
class PriceQuote:
    country: str
    crop: str
    market: str            # market key within the country
    price: float           # local currency per local unit
    date: str = SAMPLE_DATE
    source: str = SAMPLE_LABEL
    is_sample: bool = True


def _sample_quotes(country: str, crop: str) -> list[PriceQuote]:
    prices = COUNTRIES[country]["sample_prices"].get(crop, {})
    return [PriceQuote(country=country, crop=crop, market=m, price=float(p))
            for m, p in prices.items()]


def _fetch_agmarknet(crop_en: str) -> list[PriceQuote]:
    """Live India prices. Raises on any problem; caller falls back to
    sample data and says so. Live market names are matched to our geo
    table by the caller; unmatched markets are skipped for net ranking."""
    import requests

    key = os.environ["DATA_GOV_API_KEY"]
    resp = requests.get(
        AGMARKNET_URL,
        params={"api-key": key, "format": "json", "limit": 200,
                "filters[commodity]": crop_en},
        timeout=8,
    )
    resp.raise_for_status()
    quotes: list[PriceQuote] = []
    name_to_key = {}
    for k, m in COUNTRIES["IN"]["markets"].items():
        name_to_key[m["name"].lower()] = k
        for a in m["aliases"]:
            name_to_key[a.lower()] = k
    for r in resp.json().get("records", []):
        market_raw = str(r.get("market", "")).strip()
        key_m = name_to_key.get(market_raw.lower())
        if key_m is None:
            continue
        try:
            quotes.append(PriceQuote(
                country="IN", crop=crop_en, market=key_m,
                price=float(r["modal_price"]),
                date=str(r.get("arrival_date", "")).strip(),
                source="Agmarknet (data.gov.in)", is_sample=False))
        except (KeyError, ValueError, TypeError):
            continue
    if not quotes:
        raise ValueError("no live records for known markets")
    return quotes


def get_prices(country: str, crop: str) -> list[PriceQuote]:
    """Prices for a crop across markets in one country. Live where a free
    key is configured and the fetch succeeds; otherwise labelled sample."""
    now = time.time()
    hit = _CACHE.get((country, crop))
    if hit and now - hit[0] < _CACHE_TTL:
        return hit[1]
    quotes: list[PriceQuote] | None = None
    if country == "IN" and os.environ.get("DATA_GOV_API_KEY"):
        try:
            quotes = _fetch_agmarknet(CROPS[crop]["names"]["en"].split(" (")[0])
        except Exception:
            quotes = None
    if not quotes:
        quotes = _sample_quotes(country, crop)
    _CACHE[(country, crop)] = (now, quotes)
    return quotes


def price_trend(country: str, crop: str) -> str:
    """'rising'|'falling'|'steady'|'unknown'. Unknown is a valid answer."""
    series = COUNTRIES[country].get("sample_trends", {}).get(crop)
    if not series or len(series) < 3:
        return "unknown"
    change = (series[-1] - series[0]) / series[0]
    if change > 0.03:
        return "rising"
    if change < -0.03:
        return "falling"
    return "steady"
