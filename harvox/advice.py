"""Transport-cost estimator + transparent sell/hold advice, global edition.

Every number spoken is computed here from fetched prices with per-country
transport economics, so any farmer (or judge) can audit the maths.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .data import COUNTRIES, CROPS
from .prices import PriceQuote, price_trend
from .weather import Weather

ROAD_FACTOR = 1.25  # straight-line -> road distance


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def transport_cost(country: str, distance_km: float) -> float:
    """Shared-truck cost per local unit, in local currency."""
    c = COUNTRIES[country]
    per_kg = c["loading_per_kg"]
    if distance_km >= 5:
        per_kg += c["transport_per_kg_km"] * distance_km * ROAD_FACTOR
    return round(per_kg * c["unit_kg"], c["decimals"])


@dataclass
class MarketOption:
    country: str
    market: str
    market_name: str
    price: float
    distance_km: float
    transport: float
    net: float             # price - transport: what the farmer earns
    is_home: bool
    date: str
    source: str
    is_sample: bool


def rank_markets(country: str, crop: str, region: str,
                 quotes: list[PriceQuote]) -> list[MarketOption]:
    """Rank markets in the country by NET earnings from the caller's region."""
    c = COUNTRIES[country]
    r = c["regions"][region]
    options: list[MarketOption] = []
    for q in quotes:
        m = c["markets"].get(q.market)
        if m is None:
            continue
        dist = haversine_km(r["lat"], r["lon"], m["lat"], m["lon"])
        cost = transport_cost(country, dist)
        options.append(MarketOption(
            country=country, market=q.market, market_name=m["name"],
            price=q.price, distance_km=round(dist), transport=cost,
            net=round(q.price - cost, c["decimals"]),
            is_home=(q.market == r["market"]),
            date=q.date, source=q.source, is_sample=q.is_sample))
    return sorted(options, key=lambda o: o.net, reverse=True)


@dataclass
class Advice:
    action: str            # sell_best | sell_home | hold | sell_soon
    best: MarketOption
    home: MarketOption | None
    gain_vs_home: float    # per local unit, best net - home net
    trend: str
    reasons: list[str]


def advise(country: str, crop: str, options: list[MarketOption],
           weather: Weather) -> Advice:
    best = options[0]
    home = next((o for o in options if o.is_home), None)
    gain = round(best.net - home.net, COUNTRIES[country]["decimals"]) if home else 0
    trend = price_trend(country, crop)
    perishable = CROPS[crop]["perishable"]
    reasons: list[str] = []

    # Only send the farmer far if the gain beats ~2% of home net earnings.
    worthwhile = home is not None and gain > max(0.02 * abs(home.net), 0)
    if home and (best.is_home or not worthwhile):
        action = "sell_home"
        reasons.append("home_best_net")
    else:
        action = "sell_best"
        reasons.append("best_net_gain")

    if perishable and weather.available and weather.rain_mm >= 5:
        action = "sell_soon"
        reasons.append("rain_perishable")
    elif trend == "rising" and not perishable:
        reasons.append("trend_rising_hold_ok")
        if action == "sell_home":
            action = "hold"
    elif trend == "falling":
        reasons.append("trend_falling_sell_now")
    return Advice(action=action, best=best, home=home,
                  gain_vs_home=gain, trend=trend, reasons=reasons)
