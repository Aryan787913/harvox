"""KisanVaani agent core: transport-agnostic conversation state machine.

Text in -> text out. The same brain will sit behind Twilio Conversation Relay
(primary), Media Streams (fallback), the CLI simulator and the web dashboard.
States: greet -> crop -> confirm_crop -> district -> confirm_district ->
result -> another? -> close. Confirm-back on every slot (Hindi STT safety),
DTMF keypad fallback after two failed crop attempts.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import i18n, llm
from .advice import Advice, MarketOption, advise, rank_markets
from .data import CROPS, DISTRICTS, MARKETS
from .matching import detect_language, match_crop, match_district, match_yes_no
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


class KisanVaaniAgent:
    def __init__(self, lang: str = "hinglish"):
        self.lang = lang
        self.state = "greet"
        self.crop: str | None = None
        self.district: str | None = None
        self._crop_failures = 0
        self.transcript: list[tuple[str, str]] = []

    # -- helpers ---------------------------------------------------------
    def _crop_name(self, crop: str) -> str:
        return CROPS[crop]["hi"] if self.lang == "hi" else CROPS[crop]["en"]

    def _district_name(self, district: str) -> str:
        market = MARKETS[DISTRICTS[district]["market"]]
        return market["hi"] if self.lang == "hi" else market["en"]

    def _say(self, key: str, **fields) -> str:
        return i18n.say(key, self.lang, **fields)

    def _finish_turn(self, turn: Turn) -> Turn:
        self.transcript.append(("agent", turn.reply))
        return turn

    # -- main entry ------------------------------------------------------
    def start(self) -> Turn:
        self.state = "crop"
        return self._finish_turn(Turn(reply=self._say("greeting"), state=self.state))

    def handle(self, text: str) -> Turn:
        text = (text or "").strip()
        self.transcript.append(("caller", text))
        self.lang = detect_language(text, self.lang)
        handler = {
            "crop": self._on_crop,
            "confirm_crop": self._on_confirm_crop,
            "district": self._on_district,
            "confirm_district": self._on_confirm_district,
            "another": self._on_another,
        }.get(self.state)
        if handler is None:  # greet/close: restart politely
            return self.start()
        return self._finish_turn(handler(text))

    # -- states ----------------------------------------------------------
    def _on_crop(self, text: str) -> Turn:
        crop = i18n.DTMF_CROPS.get(text) or match_crop(text)
        if crop is None:
            self._crop_failures += 1
            reply = self._say("ask_crop_again")
            if self._crop_failures >= 2:
                reply += " " + self._say("dtmf_hint")
            return Turn(reply=reply, state=self.state)
        self.crop = crop
        self._crop_failures = 0
        self.state = "confirm_crop"
        return Turn(reply=self._say("confirm_crop", crop=self._crop_name(crop)),
                    state=self.state)

    def _on_confirm_crop(self, text: str) -> Turn:
        yn = match_yes_no(text)
        if yn is False:
            self.crop = None
            self.state = "crop"
            return Turn(reply=self._say("ask_crop_again"), state=self.state)
        if yn is None:  # maybe they just repeated the crop name
            crop = match_crop(text)
            if crop:
                self.crop = crop
            else:
                return Turn(reply=self._say("confirm_crop",
                                            crop=self._crop_name(self.crop)),
                            state=self.state)
        self.state = "district"
        return Turn(reply=self._say("ask_district", crop=self._crop_name(self.crop)),
                    state=self.state)

    def _on_district(self, text: str) -> Turn:
        district = match_district(text)
        if district is None:
            return Turn(reply=self._say("ask_district_again"), state=self.state)
        self.district = district
        self.state = "confirm_district"
        return Turn(reply=self._say("confirm_district",
                                    district=self._district_name(district)),
                    state=self.state)

    def _on_confirm_district(self, text: str) -> Turn:
        yn = match_yes_no(text)
        if yn is False:
            self.district = None
            self.state = "district"
            return Turn(reply=self._say("ask_district_again"), state=self.state)
        if yn is None and match_district(text):
            self.district = match_district(text)
        return self._result()

    def _result(self) -> Turn:
        crop, district = self.crop, self.district
        quotes = get_prices(crop, CROPS[crop]["en"])
        options = rank_markets(crop, district, quotes)
        if not options:
            self.state = "another"
            return Turn(reply=self._say("no_prices", crop=self._crop_name(crop))
                        + " " + self._say("ask_another"), state=self.state)
        d = DISTRICTS[district]
        weather = get_weather(d["lat"], d["lon"])
        advice = advise(crop, options, weather)
        best, home = advice.best, advice.home
        crop_name = self._crop_name(crop)
        market_name = best.market_hi if self.lang == "hi" else best.market_en

        parts: list[str] = []
        if advice.action == "sell_home" and home:
            parts.append(self._say(
                "result_home_best",
                home_market=home.market_hi if self.lang == "hi" else home.market_en,
                home_price=home.modal_price, home_net=home.net_rs))
        else:
            parts.append(self._say(
                "result_best", crop=crop_name, market=market_name,
                price=best.modal_price, distance=best.distance_km,
                transport=best.transport_rs, net=best.net_rs))
            if home and not best.is_home:
                parts.append(self._say(
                    "result_home_compare",
                    home_market=home.market_hi if self.lang == "hi" else home.market_en,
                    home_price=home.modal_price, home_net=home.net_rs,
                    market=market_name, gain=advice.gain_vs_home_rs))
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
            parts.append(self._say("source_note", date=best.date, source=best.source))
        parts.append(self._say("sms_sent"))
        parts.append(self._say("ask_another"))

        reply = llm.polish(" ".join(parts), self.lang)
        sms = build_sms_card(crop, options, advice, self.lang)
        self.state = "another"
        return Turn(reply=reply, state=self.state, sms_card=sms,
                    options=options, advice=advice, weather=weather)

    def _on_another(self, text: str) -> Turn:
        yn = match_yes_no(text)
        crop = match_crop(text)
        if crop and yn is not False:
            self.crop, self.district = crop, None
            self.state = "confirm_crop"
            return Turn(reply=self._say("confirm_crop", crop=self._crop_name(crop)),
                        state=self.state)
        if yn is True:
            self.crop = self.district = None
            self.state = "crop"
            return Turn(reply=self._say("greeting"), state=self.state)
        self.state = "close"
        return Turn(reply=self._say("goodbye"), state=self.state, done=True)
