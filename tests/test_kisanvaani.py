"""KisanVaani test suite: matching, pricing, advice, conversation, guard."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kisanvaani.agent import KisanVaaniAgent
from kisanvaani.advice import advise, haversine_km, rank_markets, transport_cost_rs
from kisanvaani.data import CROPS
from kisanvaani.llm import numbers_are_grounded, polish
from kisanvaani.matching import detect_language, match_crop, match_district, match_yes_no
from kisanvaani.prices import get_prices, price_trend
from kisanvaani.sms import build_sms_card
from kisanvaani.weather import Weather

DRY = Weather(max_temp_c=30, rain_mm=0, rain_chance_pct=0)


# ---- matching -----------------------------------------------------------
def test_crop_matching_all_languages():
    assert match_crop("मुझे प्याज़ बेचना है") == "onion"
    assert match_crop("pyaaz bechna hai") == "onion"
    assert match_crop("I want to sell onion") == "onion"
    assert match_crop("tamatar") == "tomato"
    assert match_crop("सोयाबीन") == "soybean"
    assert match_crop("gehun") == "wheat"
    assert match_crop("kanda") == "onion"          # Marathi
    assert match_crop("pyaz") == "onion"           # STT-ish spelling
    assert match_crop("xyzzy nonsense") is None    # never guesses


def test_district_matching():
    assert match_district("मैं नाशिक से हूँ") == "nashik"
    assert match_district("I am from Nashik") == "nashik"
    assert match_district("aurangabad") == "sambhajinagar"
    assert match_district("kalyan") == "thane"
    assert match_district("atlantis") is None


def test_yes_no_and_language():
    assert match_yes_no("हां") is True
    assert match_yes_no("haan sahi hai") is True
    assert match_yes_no("nahi") is False
    assert match_yes_no("maybe") is None
    assert detect_language("मुझे प्याज़ बेचना है") == "hi"
    assert detect_language("mera pyaaz bechna hai") == "hinglish"
    assert detect_language("I want to sell onion") == "en"


# ---- pricing / advice ---------------------------------------------------
def test_sample_prices_labelled():
    quotes = get_prices("onion", "Onion")
    assert quotes and all(q.is_sample for q in quotes)
    assert all("sample" in q.source for q in quotes)


def test_transport_and_distance():
    assert transport_cost_rs(2) == 30
    assert transport_cost_rs(100) > transport_cost_rs(50) > 30
    assert 100 < haversine_km(19.9975, 73.7898, 19.0771, 72.9986) < 160  # Nashik-Vashi


def test_ranking_is_by_net_not_headline():
    quotes = get_prices("onion", "Onion")
    options = rank_markets("onion", "nashik", quotes)
    nets = [o.net_rs for o in options]
    assert nets == sorted(nets, reverse=True)
    for o in options:
        assert o.net_rs == o.modal_price - o.transport_rs
    home = next(o for o in options if o.is_home)
    assert home.market == "nashik"


def test_advice_gain_and_trend():
    options = rank_markets("onion", "nashik", get_prices("onion", "Onion"))
    advice = advise("onion", options, DRY)
    assert advice.best.net_rs >= advice.home.net_rs
    assert advice.gain_vs_home_rs == advice.best.net_rs - advice.home.net_rs
    assert price_trend("onion") == "rising"
    assert price_trend("tomato") == "falling"
    assert price_trend("cotton") == "unknown"  # no series -> never invented


def test_rain_perishable_sell_soon():
    options = rank_markets("tomato", "nashik", get_prices("tomato", "Tomato"))
    wet = Weather(max_temp_c=28, rain_mm=12, rain_chance_pct=80)
    assert advise("tomato", options, wet).action == "sell_soon"
    # non-perishable + rain does not force sell_soon
    options = rank_markets("wheat", "indore", get_prices("wheat", "Wheat"))
    assert advise("wheat", options, wet).action != "sell_soon"


def test_sms_card_honest_labelling():
    options = rank_markets("onion", "nashik", get_prices("onion", "Onion"))
    card = build_sms_card("onion", options, advise("onion", options, DRY))
    assert "KisanVaani" in card and "Sample" in card
    assert str(options[0].net_rs) in card


# ---- no-invented-prices guard -------------------------------------------
def test_numeric_guard():
    original = "Bhav 2350 rupaye hai, bhada 420, net 1930."
    assert numbers_are_grounded(original, "Bhav 2350 hai, net 1930 milega.")
    assert not numbers_are_grounded(original, "Bhav 2500 hai, net 1930 milega.")
    assert not numbers_are_grounded(original, "Aapko 5000 rupaye milenge!")


def test_polish_without_key_is_identity(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert polish("Bhav 2350 rupaye hai.", "hinglish") == "Bhav 2350 rupaye hai."


# ---- conversation end-to-end ---------------------------------------------
def _run(lines):
    agent = KisanVaaniAgent()
    turn = agent.start()
    replies = [turn.reply]
    for line in lines:
        turn = agent.handle(line)
        replies.append(turn.reply)
    return agent, turn, replies


def test_conversation_hindi():
    agent, turn, replies = _run(["मुझे प्याज़ बेचना है", "हां", "मैं नाशिक से हूँ", "हां", "नहीं"])
    assert agent.lang == "hi"
    assert turn.done
    result = replies[-2]
    assert "रुपये" in result and "नमूना" in result  # sample honesty spoken
    assert turn.sms_card is None  # sms was on the result turn, checked below


def test_conversation_english_with_sms():
    agent = KisanVaaniAgent()
    agent.start()
    agent.handle("I want to sell onion")
    agent.handle("yes")
    agent.handle("I am from Nashik")
    turn = agent.handle("yes")
    assert turn.sms_card and "KisanVaani" in turn.sms_card
    assert turn.options and turn.advice
    assert "sample" in turn.reply.lower()
    # every number spoken must exist in tool output
    allowed = set()
    for o in turn.options:
        allowed |= {str(o.modal_price), str(o.transport_rs), str(o.net_rs),
                    str(o.distance_km)}
    allowed.add(str(turn.advice.gain_vs_home_rs))
    import re
    spoken = set(re.findall(r"\d+", turn.reply))
    weather_nums = {str(round(turn.weather.max_temp_c)),
                    str(round(turn.weather.rain_mm))} if turn.weather and turn.weather.available else set()
    assert spoken <= allowed | weather_nums, spoken - allowed - weather_nums


def test_confirm_back_correction():
    agent = KisanVaaniAgent()
    agent.start()
    agent.handle("tamatar bechna hai")
    turn = agent.handle("nahi")          # wrong crop, correct it
    assert agent.state == "crop"
    agent.handle("pyaaz")
    turn = agent.handle("haan")
    assert agent.crop == "onion" and agent.state == "district"


def test_dtmf_fallback_after_failures():
    agent = KisanVaaniAgent()
    agent.start()
    agent.handle("blah blah")
    turn = agent.handle("more blah")
    assert "keypad" in turn.reply.lower() or "कीपैड" in turn.reply
    turn = agent.handle("1")             # DTMF 1 = onion
    assert agent.crop == "onion"


def test_every_crop_has_prices_and_names():
    for crop, info in CROPS.items():
        assert info["en"] and info["hi"] and info["aliases"]
        assert get_prices(crop, info["en"]), crop
