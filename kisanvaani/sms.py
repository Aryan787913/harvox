"""SMS price card: the visible artefact the farmer keeps after the call."""
from __future__ import annotations

from .advice import Advice, MarketOption
from .data import CROPS


def build_sms_card(crop: str, options: list[MarketOption], advice: Advice,
                   lang: str = "hinglish") -> str:
    crop_en = CROPS[crop]["en"]
    crop_hi = CROPS[crop]["hi"]
    best = advice.best
    lines = [f"KisanVaani: {crop_en} ({crop_hi}) bhav"]
    for o in options[:4]:
        star = " *" if o.market == best.market else ""
        lines.append(f"{o.market_en}: Rs{o.modal_price}/q, bhada Rs{o.transport_rs}, "
                     f"net Rs{o.net_rs}{star}")
    if advice.gain_vs_home_rs >= 100 and not best.is_home:
        lines.append(f"Best: {best.market_en} (ghar ki mandi se Rs{advice.gain_vs_home_rs}/q zyada)")
    else:
        lines.append(f"Best: {best.market_en}")
    lines.append(f"Bhav tarikh: {best.date} | Source: {best.source}")
    if best.is_sample:
        lines.append("NOTE: Sample/demo bhav hain.")
    return "\n".join(lines)
