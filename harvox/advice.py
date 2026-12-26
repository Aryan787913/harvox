"""Transport-cost estimator + transparent sell/hold advice rules.

Every number the agent speaks is computed here from fetched prices, so the
farmer (and a judge) can audit the maths. Rules are deliberately simple and
stated out loud: no black box.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .data import CROPS, DISTRICTS, MARKETS
from .prices import PriceQuote, price_trend
from .weather import Weather

# Shared small-truck economics, Rs per quintal:
LOADING_RS_PER_Q = 30        # loading/unloading + mandi handling
TRANSPORT_RS_PER_Q_KM = 2.2  # shared transport, per quintal per km
ROAD_FACTOR = 1.25           # straight-line -> road distance


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def transport_cost_rs(distance_km: float) -> int:
    if distance_km < 5:  # local mandi: tractor/trolley, handling only
        return LOADING_RS_PER_Q
    return round(LOADING_RS_PER_Q + TRANSPORT_RS_PER_Q_KM * distance_km * ROAD_FACTOR)


@dataclass
class MarketOption:
    market: str
    market_en: str
    market_hi: str
    modal_price: int
    distance_km: float
    transport_rs: int
    net_rs: int           # modal - transport: what the farmer actually earns
    is_home: bool
    date: str
    source: str
    is_sample: bool


def rank_markets(crop: str, district: str, quotes: list[PriceQuote]) -> list[MarketOption]:
    """Rank markets by NET earnings (price minus transport from the district).
    Live quotes whose market name isn't in our geo table are skipped for the
    net ranking (no distance = no honest net figure)."""
    d = DISTRICTS[district]
    options: list[MarketOption] = []
    for q in quotes:
        m = MARKETS.get(q.market)
        if m is None:
            continue
        dist = haversine_km(d["lat"], d["lon"], m["lat"], m["lon"])
        cost = transport_cost_rs(dist)
        options.append(MarketOption(
            market=q.market, market_en=m["en"], market_hi=m["hi"],
            modal_price=q.modal_price, distance_km=round(dist),
            transport_rs=cost, net_rs=q.modal_price - cost,
            is_home=(q.market == d["market"]),
            date=q.date, source=q.source, is_sample=q.is_sample,
        ))
    return sorted(options, key=lambda o: o.net_rs, reverse=True)


@dataclass
class Advice:
    action: str            # "sell_best" | "sell_home" | "hold" | "sell_soon"
    best: MarketOption
    home: MarketOption | None
    gain_vs_home_rs: int   # per quintal, best net - home net
    trend: str
    reasons: list[str]     # machine-readable reason codes for i18n templates


def advise(crop: str, options: list[MarketOption], weather: Weather) -> Advice:
    best = options[0]
    home = next((o for o in options if o.is_home), None)
    gain = best.net_rs - home.net_rs if home else 0
    trend = price_trend(crop)
    perishable = CROPS[crop]["perishable"]
    reasons: list[str] = []

    # Where to sell: only send the farmer far if the gain is worth the trip.
    if home and (best.is_home or gain < 100):
        action = "sell_home"
        reasons.append("home_best_net")
    else:
        action = "sell_best"
        reasons.append("best_net_gain")

    # When to sell: trend + weather, perishables can't wait.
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
                  gain_vs_home_rs=gain, trend=trend, reasons=reasons)
