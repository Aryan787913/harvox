"""SMS price card: the visible artefact the farmer keeps after the call.
Currency- and unit-aware per country; sample data always labelled."""
from __future__ import annotations

from .advice import Advice, MarketOption
from .data import COUNTRIES, CROPS, format_money


def build_sms_card(country: str, crop: str, options: list[MarketOption],
                   advice: Advice) -> str:
    c = COUNTRIES[country]
    unit = c["unit"]
    money = lambda v: format_money(country, v)  # noqa: E731
    best = advice.best
    lines = [f"Harvox {c['name']}: {CROPS[crop]['names']['en']} prices "
             f"per {unit}"]
    for o in options[:4]:
        star = " *" if o.market == best.market else ""
        lines.append(f"{o.market_name}: {money(o.price)}, "
                     f"transport {money(o.transport)}, net {money(o.net)}{star}")
    if advice.home and not best.is_home and advice.gain_vs_home > 0:
        lines.append(f"Best: {best.market_name} "
                     f"({money(advice.gain_vs_home)} more per {unit} "
                     f"than {advice.home.market_name})")
    else:
        lines.append(f"Best: {best.market_name}")
    lines.append(f"Date: {best.date} | Source: {best.source}")
    if best.is_sample:
        lines.append("NOTE: Sample/demo prices.")
    return "\n".join(lines)
