"""Harvox agent core: transport-agnostic, global conversation state machine.

Text in -> text out. Same brain behind Twilio Conversation Relay (primary),
Media Streams (fallback), CLI simulator and web dashboard.
States: country -> confirm_country -> crop -> confirm_crop -> region ->
confirm_region -> result -> another? -> close.
English default; language auto-detects (en/es/pt/fr/hi/hinglish) and the
country sets currency, unit, markets and transport economics.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import i18n, llm
from .advice import Advice, MarketOption, advise, rank_markets
from .data import COUNTRIES, CROPS, crops_for_country, format_money
from .matching import (detect_language, match_country, match_crop,
                       match_region, match_yes_no)
from .prices import get_prices
from .sms import build_sms_card
from .weather import Weather, get_weather


@dataclass
class Turn:
    reply: str
    state: str
    done: bool = False
    sms_card: str | None = None
    options: list[MarketOption] = field(default_factory=list)
    advice: Advice | None = None
    weather: Weather | None = None
    country: str | None = None


class HarvoxAgent:
    def __init__(self, lang: str = "en", country: str | None = None):
        self.lang = lang
        self.country = country
        self.state = "greet"
        self.crop: str | None = None
        self.region: str | None = None
        self._failures = 0
        self.transcript: list[tuple[str, str]] = []

    # -- helpers ---------------------------------------------------------
    def _crop_name(self, crop: str) -> str:
        names = CROPS[crop]["names"]
        return names.get(self.lang) or names["en"]

    def _country_name(self) -> str:
        return COUNTRIES[self.country]["name"]

    def _examples(self, items: list[str]) -> str:
        return ", ".join(items[:3])

    def _crop_examples(self) -> str:
        crops = crops_for_country(self.country)[:3] if self.country else []
        return self._examples([self._crop_name(c) for c in crops])

    def _region_examples(self) -> str:
        if not self.country:
            return ""
        names = [m["name"] for m in
                 list(COUNTRIES[self.country]["markets"].values())[:3]]
        return self._examples(names)

    def _say(self, key: str, **fields) -> str:
        return i18n.say(key, self.lang, **fields)

    def _finish(self, turn: Turn) -> Turn:
        turn.country = self.country
        self.transcript.append(("agent", turn.reply))
        return turn

    # -- main entry ------------------------------------------------------
    def start(self) -> Turn:
        if self.country:
            self.state = "crop"
            reply = self._say("ask_crop", country=self._country_name())
        else:
            self.state = "country"
            reply = self._say("greeting")
        return self._finish(Turn(reply=reply, state=self.state))

    def handle(self, text: str) -> Turn:
        text = (text or "").strip()
        self.transcript.append(("caller", text))
        self.lang = detect_language(text, self.lang)
        handler = {
            "country": self._on_country,
            "confirm_country": self._on_confirm_country,
            "crop": self._on_crop,
            "confirm_crop": self._on_confirm_crop,
            "region": self._on_region,
            "confirm_region": self._on_confirm_region,
            "another": self._on_another,
        }.get(self.state)
        if handler is None:
            return self.start()
        return self._finish(handler(text))

    # -- states ----------------------------------------------------------
    def _on_country(self, text: str) -> Turn:
        country = match_country(text)
        if country is None:
            return Turn(reply=self._say("ask_country_again"), state=self.state)
        self.country = country
        # If the caller already named a crop, remember it for after confirm.
        crop = match_crop(text, country)
        if crop:
            self.crop = crop
        self.state = "confirm_country"
        return Turn(reply=self._say("confirm_country",
                                    country=self._country_name()),
                    state=self.state)

    def _on_confirm_country(self, text: str) -> Turn:
        yn = match_yes_no(text)
        if yn is False:
            self.country = self.crop = None
            self.state = "country"
            return Turn(reply=self._say("ask_country_again"), state=self.state)
        if yn is None:
            country = match_country(text)
            if country:
                self.country = country
            else:
                return Turn(reply=self._say("confirm_country",
                                            country=self._country_name()),
                            state=self.state)
        if self.crop:
            self.state = "confirm_crop"
            return Turn(reply=self._say("confirm_crop",
                                        crop=self._crop_name(self.crop)),
                        state=self.state)
        self.state = "crop"
        return Turn(reply=self._say("ask_crop", country=self._country_name()),
                    state=self.state)

    def _on_crop(self, text: str) -> Turn:
        crop = i18n.DTMF_CROPS.get(text)
        if crop and crop not in COUNTRIES[self.country]["sample_prices"]:
            crop = None
        crop = crop or match_crop(text, self.country)
        if crop is None:
            self._failures += 1
            reply = self._say("ask_crop_again", examples=self._crop_examples())
            if self._failures >= 2:
                reply += " " + self._say("dtmf_hint")
            return Turn(reply=reply, state=self.state)
        self.crop = crop
        self._failures = 0
        self.state = "confirm_crop"
        return Turn(reply=self._say("confirm_crop",
                                    crop=self._crop_name(crop)),
                    state=self.state)

    def _on_confirm_crop(self, text: str) -> Turn:
        yn = match_yes_no(text)
        if yn is False:
            self.crop = None
            self.state = "crop"
            return Turn(reply=self._say("ask_crop_again",
                                        examples=self._crop_examples()),
                        state=self.state)
        if yn is None:
            crop = match_crop(text, self.country)
            if crop:
                self.crop = crop
            else:
                return Turn(reply=self._say("confirm_crop",
                                            crop=self._crop_name(self.crop)),
                            state=self.state)
        self.state = "region"
        return Turn(reply=self._say("ask_region",
                                    crop=self._crop_name(self.crop)),
                    state=self.state)

    def _on_region(self, text: str) -> Turn:
        region = match_region(text, self.country)
        if region is None:
            return Turn(reply=self._say("ask_region_again",
                                        examples=self._region_examples()),
                        state=self.state)
        self.region = region
        self.state = "confirm_region"
        home = COUNTRIES[self.country]["regions"][region]["market"]
        return Turn(reply=self._say(
            "confirm_region",
            region=COUNTRIES[self.country]["markets"][home]["name"]),
            state=self.state)

    def _on_confirm_region(self, text: str) -> Turn:
        yn = match_yes_no(text)
        if yn is False:
            self.region = None
            self.state = "region"
            return Turn(reply=self._say("ask_region_again",
                                        examples=self._region_examples()),
                        state=self.state)
        if yn is None:
            region = match_region(text, self.country)
            if region:
                self.region = region
        return self._result()

    def _result(self) -> Turn:
        country, crop, region = self.country, self.crop, self.region
        c = COUNTRIES[country]
        unit = c["unit"]
        money = lambda v: format_money(country, v)  # noqa: E731
        quotes = get_prices(country, crop)
        options = rank_markets(country, crop, region, quotes)
        if not options:
            self.state = "another"
            return Turn(reply=self._say("no_prices", crop=self._crop_name(crop))
                        + " " + self._say("ask_another"), state=self.state)
        r = c["regions"][region]
        weather = get_weather(r["lat"], r["lon"])
        advice = advise(country, crop, options, weather)
        best, home = advice.best, advice.home
        crop_name = self._crop_name(crop)

        parts: list[str] = []
        if advice.action in ("sell_home", "hold") and home:
            parts.append(self._say(
                "result_home_best", home_market=home.market_name,
                home_price=money(home.price), home_net=money(home.net),
                unit=unit))
        else:
            parts.append(self._say(
                "result_best", crop=crop_name, market=best.market_name,
                price=money(best.price), distance=int(best.distance_km),
                transport=money(best.transport), net=money(best.net),
                unit=unit))
            if home and not best.is_home:
                parts.append(self._say(
                    "result_home_compare", home_market=home.market_name,
                    home_price=money(home.price), home_net=money(home.net),
                    market=best.market_name, gain=money(advice.gain_vs_home),
                    unit=unit))
        if "rain_perishable" in advice.reasons:
            parts.append(self._say("advice_sell_soon_rain"))
        if "trend_rising_hold_ok" in advice.reasons:
            parts.append(self._say("advice_trend_rising"))
        if "trend_falling_sell_now" in advice.reasons:
            parts.append(self._say("advice_trend_falling"))
        if weather.available:
            parts.append(self._say("weather_line",
                                   temp=round(weather.max_temp_c),
                                   rain=round(weather.rain_mm)))
        if best.is_sample:
            parts.append(self._say("sample_note"))
        else:
            parts.append(self._say("source_note", date=best.date,
                                   source=best.source))
        parts.append(self._say("sms_sent"))
        parts.append(self._say("ask_another"))

        reply = llm.polish(" ".join(parts), self.lang)
        sms = build_sms_card(country, crop, options, advice)
        self.state = "another"
        return Turn(reply=reply, state=self.state, sms_card=sms,
                    options=options, advice=advice, weather=weather)

    def _on_another(self, text: str) -> Turn:
        yn = match_yes_no(text)
        crop = match_crop(text, self.country)
        if crop and yn is not False:
            self.crop, self.region = crop, None
            self.state = "confirm_crop"
            return Turn(reply=self._say("confirm_crop",
                                        crop=self._crop_name(crop)),
                        state=self.state)
        if yn is True:
            self.crop = self.region = None
            self.state = "crop"
            return Turn(reply=self._say("ask_crop",
                                        country=self._country_name()),
                        state=self.state)
        self.state = "close"
        return Turn(reply=self._say("goodbye"), state=self.state, done=True)
