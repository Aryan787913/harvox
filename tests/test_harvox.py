"""Harvox global test suite: matching, pricing, advice, conversation, guard."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from harvox.agent import HarvoxAgent
from harvox.advice import advise, haversine_km, rank_markets, transport_cost
from harvox.data import COUNTRIES, CROPS, crops_for_country, format_money
from harvox.llm import numbers_are_grounded, polish
from harvox.matching import (detect_language, match_country, match_crop,
                             match_region, match_yes_no)
from harvox.prices import get_prices, price_trend
from harvox.sms import build_sms_card
from harvox.weather import Weather

DRY = Weather(max_temp_c=30, rain_mm=0, rain_chance_pct=0)


def _run(lines):
    agent = HarvoxAgent()
    turn = agent.start()
    replies = [turn.reply]
    for line in lines:
        turn = agent.handle(line)
        replies.append(turn.reply)
    return agent, turn, replies


# ---- matching -----------------------------------------------------------
def test_country_matching():
    assert match_country("Kenya") == "KE"
    assert match_country("Brasil") == "BR"
    assert match_country("I am calling from Mexico") == "MX"
    assert match_country("भारत") == "IN" or match_country("India") == "IN"
    assert match_country("United States") == "US"
    assert match_country("atlantis") is None


def test_crop_matching_multilingual():
    assert match_crop("I want to sell maize", "KE") == "maize"
    assert match_crop("quero vender café", "BR") == "coffee"
    assert match_crop("quiero vender maíz", "MX") == "maize"
    assert match_crop("मुझे प्याज़ बेचना है", "IN") == "onion"
    assert match_crop("pyaaz bechna hai", "IN") == "onion"
    assert match_crop("mahindi", "KE") == "maize"      # Swahili
    assert match_crop("xyzzy nonsense", "KE") is None  # never guesses
    # crop not priced in that country does not match
    assert match_crop("coffee", "US") is None


def test_region_matching_per_country():
    assert match_region("I am near Nakuru", "KE") == "nakuru"
    assert match_region("estou perto de Uberlândia", "BR") == "minas gerais"
    assert match_region("मैं नाशिक से हूँ", "IN") == "nashik"
    assert match_region("estoy cerca de Guadalajara", "MX") == "jalisco"
    assert match_region("atlantis", "KE") is None


def test_yes_no_and_language():
    assert match_yes_no("sí") is True
    assert match_yes_no("sim") is True
    assert match_yes_no("oui") is True
    assert match_yes_no("हां") is True
    assert match_yes_no("não") is False
    assert match_yes_no("maybe") is None
    assert detect_language("quiero vender mi cosecha") == "es"
    assert detect_language("quero vender minha colheita") == "pt"
    assert detect_language("je veux vendre ma récolte") == "fr"
    assert detect_language("मुझे प्याज़ बेचना है") == "hi"
    assert detect_language("mera pyaaz bechna hai") == "hinglish"
    assert detect_language("I want to sell my crop") == "en"


# ---- currency / units ---------------------------------------------------
def test_currency_formatting():
    assert format_money("KE", 4300) == "KSh 4,300"
    assert format_money("BR", 2420) == "R$ 2,420.00"
    assert format_money("US", 4.55) == "$4.55"
    assert format_money("IN", 2350) == "₹2,350"
    assert format_money("NG", 79000) == "₦79,000"
    assert COUNTRIES["KE"]["unit_kg"] == 90
    assert COUNTRIES["BR"]["unit_kg"] == 60
    assert COUNTRIES["IN"]["unit_kg"] == 100
    assert COUNTRIES["MX"]["unit_kg"] == 1000


def test_every_country_crop_has_prices():
    assert set(COUNTRIES) == {"KE", "BR", "IN", "US", "NG", "ID", "MX", "PH"}
    for code in COUNTRIES:
        for crop in crops_for_country(code):
            quotes = get_prices(code, crop)
            assert quotes and all(q.is_sample for q in quotes)
            assert all("sample" in q.source for q in quotes)
            assert CROPS[crop]["names"]["en"]


# ---- pricing / advice ---------------------------------------------------
def test_transport_scales_with_unit_and_distance():
    assert transport_cost("IN", 2) == 30            # quintal handling
    assert transport_cost("KE", 100) > transport_cost("KE", 50) > 0
    # heavier unit costs more to move the same distance
    assert transport_cost("MX", 100) > transport_cost("US", 100)
    assert 100 < haversine_km(19.9975, 73.7898, 19.0771, 72.9986) < 160


def test_ranking_is_by_net_not_headline():
    for country, crop, region in [("KE", "maize", "nakuru"),
                                  ("BR", "coffee", "minas gerais"),
                                  ("IN", "onion", "nashik"),
                                  ("US", "maize", "iowa")]:
        options = rank_markets(country, crop, region,
                               get_prices(country, crop))
        nets = [o.net for o in options]
        assert nets == sorted(nets, reverse=True)
        for o in options:
            assert abs(o.net - (o.price - o.transport)) < 0.01
        assert any(o.is_home for o in options)


def test_advice_gain_and_trend():
    options = rank_markets("KE", "maize", "nakuru", get_prices("KE", "maize"))
    advice = advise("KE", "maize", options, DRY)
    assert advice.best.net >= advice.home.net
    assert advice.gain_vs_home == round(advice.best.net - advice.home.net, 0)
    assert price_trend("KE", "maize") == "rising"
    assert price_trend("IN", "tomato") == "falling"
    assert price_trend("US", "wheat") == "unknown"  # never invented


def test_rain_perishable_sell_soon():
    options = rank_markets("IN", "tomato", "nashik", get_prices("IN", "tomato"))
    wet = Weather(max_temp_c=28, rain_mm=12, rain_chance_pct=80)
    assert advise("IN", "tomato", options, wet).action == "sell_soon"
    options = rank_markets("KE", "maize", "nakuru", get_prices("KE", "maize"))
    assert advise("KE", "maize", options, wet).action != "sell_soon"


def test_sms_card_currency_and_labelling():
    options = rank_markets("KE", "maize", "nakuru", get_prices("KE", "maize"))
    card = build_sms_card("KE", "maize", options,
                          advise("KE", "maize", options, DRY))
    assert "Harvox Kenya" in card and "KSh" in card and "Sample" in card
    assert "90-kg bag" in card


# ---- no-invented-prices guard -------------------------------------------
def test_numeric_guard():
    original = "Price KSh 4,300, transport 567, net 3,733."
    assert numbers_are_grounded(original, "Net 3733 after transport.")
    assert not numbers_are_grounded(original, "Net 5000, great deal!")


def test_polish_without_key_is_identity(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert polish("Net KSh 3,733.", "en") == "Net KSh 3,733."


# ---- conversation end-to-end, three continents --------------------------
def test_conversation_kenya_english():
    agent, turn, replies = _run(
        ["Kenya", "yes", "I want to sell maize", "yes",
         "I am near Nakuru", "yes", "no"])
    assert agent.country == "KE" and agent.lang == "en" and turn.done
    result = replies[-2]
    assert "KSh" in result and "sample" in result.lower()


def test_conversation_brazil_portuguese():
    agent, turn, replies = _run(
        ["Brasil", "sim", "quero vender café", "sim",
         "estou perto de Uberlândia", "sim", "não"])
    assert agent.country == "BR" and agent.lang == "pt" and turn.done
    assert "R$" in replies[-2] and "amostra" in replies[-2]


def test_conversation_india_hindi_one_of_many():
    agent, turn, replies = _run(
        ["India", "yes", "मुझे प्याज़ बेचना है", "हां",
         "मैं नाशिक से हूँ", "हां", "नहीं"])
    assert agent.country == "IN" and agent.lang == "hi" and turn.done
    assert "₹" in replies[-2] and "नमूना" in replies[-2]


def test_conversation_mexico_spanish_with_sms_and_grounding():
    agent = HarvoxAgent()
    agent.start()
    for line in ["México", "sí", "quiero vender maíz", "sí",
                 "estoy cerca de Guadalajara"]:
        agent.handle(line)
    turn = agent.handle("sí")
    assert agent.lang == "es"
    assert turn.sms_card and "MX$" in turn.sms_card
    assert turn.options and turn.advice
    allowed = set()
    for o in turn.options:
        allowed |= {str(int(o.price)), str(int(o.transport)),
                    str(int(o.net)), str(int(o.distance_km))}
    allowed.add(str(int(turn.advice.gain_vs_home)))
    spoken = set(re.findall(r"\d+", turn.reply.replace(",", "")))
    weather_nums = ({str(round(turn.weather.max_temp_c)),
                     str(round(turn.weather.rain_mm))}
                    if turn.weather and turn.weather.available else set())
    # unit label "tonne" has no digits; sample/date numbers excluded by design
    assert spoken <= allowed | weather_nums, spoken - allowed - weather_nums


def test_confirm_back_correction_and_country_switch():
    agent = HarvoxAgent()
    agent.start()
    agent.handle("Kenya")
    turn = agent.handle("no")            # wrong country, correct it
    assert agent.state == "country" and agent.country is None
    agent.handle("Nigeria")
    agent.handle("yes")
    agent.handle("maize")
    turn = agent.handle("no")            # wrong crop
    assert agent.state == "crop"
    agent.handle("beans")
    agent.handle("yes")
    assert agent.crop == "beans" and agent.state == "region"


def test_dtmf_fallback_after_failures():
    agent = HarvoxAgent()
    agent.start()
    agent.handle("Kenya")
    agent.handle("yes")
    agent.handle("blah blah")
    turn = agent.handle("more blah")
    assert "keypad" in turn.reply.lower()
    turn = agent.handle("1")             # DTMF 1 = maize
    assert agent.crop == "maize"


def test_language_switch_mid_call():
    agent = HarvoxAgent()
    agent.start()
    agent.handle("Mexico")
    agent.handle("yes")
    turn = agent.handle("quiero vender maíz")   # switch to Spanish
    assert agent.lang == "es"
    assert "correcto" in turn.reply.lower()
