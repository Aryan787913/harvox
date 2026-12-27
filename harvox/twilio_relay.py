"""Twilio Conversation Relay adapter for Harvox (Phase 2, built 2026-12-27).

Pure protocol logic — no web framework here, so every message path is unit
tested without a Twilio account. server.py wires this to Flask + WebSocket.

Protocol facts verified 2026-12-27 on Twilio's own pages:
- TwiML <Connect><ConversationRelay url="wss://..."> connects a call to our
  WebSocket; Twilio does STT/TTS, we exchange JSON text frames.
  https://www.twilio.com/en-us/blog/voice-ai-build-voice-bots-conversation-relay
- Inbound frames: setup (callSid/from/to/customParameters), prompt
  (voicePrompt/lang/last), interrupt, dtmf (digit), error.
- Outbound frames: text (token/last), language (ttsLanguage/
  transcriptionLanguage), end.
- transcriptionLanguage="multi" + Deepgram auto-detects the caller's
  language per utterance; each prompt arrives tagged with a primary-code
  lang field ("es", not "es-MX"). A language frame switches STT+TTS
  mid-call. One <Language> child per expected language tells Relay which
  voice/provider to use after a switch; ttsLanguage="multi" lets
  ElevenLabs follow the reply text.
  https://www.twilio.com/en-us/blog/insights/multilingual-ai-agents
- interruptible="any" lets speech or keypad stop playback; Relay then
  sends an interrupt frame.
  https://www.twilio.com/en-us/blog/insights/ai-voice-agent-interruption-handling

Credit protection (promo credit must survive judging to 16 Feb 2027):
per-call turn cap + wall-clock cap, and the outbound judge trigger is
rate-limited per number and per day (see RateLimiter).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from xml.sax.saxutils import quoteattr

from .agent import HarvoxAgent

# Agent language -> BCP-47 code used for Relay STT/TTS.
LANG_CODES = {
    "en": "en-US",
    "es": "es-MX",
    "pt": "pt-BR",
    "fr": "fr-FR",
    "hi": "hi-IN",
    "hinglish": "hi-IN",
}
# Primary codes Relay may tag prompts with -> agent language.
PRIMARY_TO_AGENT = {"en": "en", "es": "es", "pt": "pt", "fr": "fr",
                    "hi": "hi"}

MAX_TURNS = int(os.environ.get("HARVOX_MAX_TURNS", "40"))
MAX_CALL_SECONDS = int(os.environ.get("HARVOX_MAX_CALL_SECONDS", "600"))

GOODBYE_CAP = ("We have reached the time limit for this call. "
               "Thank you for calling Harvox. Goodbye.")


def _text(token: str, last: bool = True) -> dict:
    return {"type": "text", "token": token, "last": last}


def _language(agent_lang: str) -> dict:
    code = LANG_CODES[agent_lang]
    return {"type": "language", "ttsLanguage": code,
            "transcriptionLanguage": code}


class RelaySession:
    """One phone call: Relay frames in, Relay frames out.

    on_sms(to_number, card) is called once when the agent first produces
    an SMS price card. It must not raise; failures are the caller's to log.
    """

    def __init__(self, on_sms=None, agent: HarvoxAgent | None = None,
                 clock=time.monotonic):
        self.agent = agent or HarvoxAgent()
        self.on_sms = on_sms
        self.clock = clock
        self.started = clock()
        self.call_sid: str | None = None
        self.caller: str | None = None
        self.turns = 0
        self.sms_sent = False
        self.ended = False
        # Advance the state machine; this greeting is spoken by Relay via
        # the TwiML welcomeGreeting, so it is not sent as a text frame.
        self.greeting = self.agent.start().reply
        self._relay_lang = self.agent.lang

    # -- frame dispatch ---------------------------------------------------
    def handle(self, msg: dict) -> list[dict]:
        if self.ended or not isinstance(msg, dict):
            return []
        kind = msg.get("type")
        if kind == "setup":
            self.call_sid = msg.get("callSid")
            self.caller = msg.get("from")
            return []
        if kind == "prompt":
            if msg.get("last") is False:      # partial transcript: wait
                return []
            return self._turn(msg.get("voicePrompt", ""),
                              detected=msg.get("lang"))
        if kind == "dtmf":
            digit = str(msg.get("digit", "")).strip()
            return self._turn(digit) if digit else []
        # interrupt / error / anything unknown: acknowledge silently.
        # Relay closes the socket after repeated unidentified frames WE
        # send, not ones we ignore.
        return []

    # -- one caller utterance ----------------------------------------------
    def _turn(self, text: str, detected: str | None = None) -> list[dict]:
        self.turns += 1
        if (self.turns > MAX_TURNS
                or self.clock() - self.started > MAX_CALL_SECONDS):
            self.ended = True
            return [_text(GOODBYE_CAP), {"type": "end"}]

        # Trust Relay's per-utterance language tag when it names a language
        # we speak; the agent's own detector still runs inside handle()
        # for text-only channels and Hinglish.
        if detected:
            agent_lang = PRIMARY_TO_AGENT.get(
                str(detected).split("-")[0].lower())
            if agent_lang:
                self.agent.lang = agent_lang

        turn = self.agent.handle(text)
        out: list[dict] = []

        if turn.sms_card and not self.sms_sent and self.caller:
            self.sms_sent = True
            if self.on_sms:
                try:
                    self.on_sms(self.caller, turn.sms_card)
                except Exception:
                    pass  # SMS failure must never break the call

        if self.agent.lang != self._relay_lang:
            self._relay_lang = self.agent.lang
            out.append(_language(self.agent.lang))
        out.append(_text(turn.reply))
        if turn.done:
            self.ended = True
            out.append({"type": "end"})
        return out


def build_twiml(ws_url: str, greeting: str,
                hints: str | None = None) -> str:
    """TwiML for the number's voice webhook (and outbound judge calls)."""
    attrs = {
        "url": ws_url,
        "welcomeGreeting": greeting,
        "transcriptionProvider": "Deepgram",
        "transcriptionLanguage": "multi",
        "ttsProvider": "ElevenLabs",
        "ttsLanguage": "multi",
        "dtmfDetection": "true",
        "interruptible": "any",
        "ignoreBackchannel": "true",
    }
    if hints:
        attrs["hints"] = hints
    attr_str = " ".join(f"{k}={quoteattr(v)}" for k, v in attrs.items())
    languages = "".join(
        f'<Language code={quoteattr(code)} ttsProvider="ElevenLabs" '
        f'transcriptionProvider="Deepgram"/>'
        for code in dict.fromkeys(LANG_CODES.values()))
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            f"<Response><Connect><ConversationRelay {attr_str}>"
            f"{languages}</ConversationRelay></Connect></Response>")


def greeting_text() -> str:
    """The exact greeting Relay speaks, from a throwaway agent."""
    return HarvoxAgent().start().reply


# -- SMS -------------------------------------------------------------------

def send_sms(to_number: str, body: str, env: dict | None = None) -> dict:
    """Send the price card via Twilio SMS. Dry-run when unconfigured.

    Never raises and never returns/logs the auth token.
    """
    env = os.environ if env is None else env
    sid = env.get("TWILIO_ACCOUNT_SID", "")
    token = env.get("TWILIO_AUTH_TOKEN", "")
    sender = env.get("TWILIO_PHONE_NUMBER", "")
    if not (sid and token and sender and to_number):
        return {"status": "dry_run", "to": to_number}
    try:
        import requests
        resp = requests.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            auth=(sid, token),
            data={"From": sender, "To": to_number, "Body": body},
            timeout=10)
        if resp.status_code in (200, 201):
            return {"status": "sent", "to": to_number,
                    "sid": resp.json().get("sid")}
        return {"status": "error", "to": to_number,
                "http": resp.status_code}
    except Exception as exc:  # network etc.: call must go on
        return {"status": "error", "to": to_number,
                "error": type(exc).__name__}


# -- webhook security -------------------------------------------------------

def validate_twilio_signature(url: str, params: dict, signature: str,
                              auth_token: str) -> bool:
    """Twilio webhook signature: HMAC-SHA1(url + sorted k+v), base64."""
    if not (signature and auth_token):
        return False
    payload = url + "".join(f"{k}{params[k]}" for k in sorted(params))
    digest = hmac.new(auth_token.encode(), payload.encode(),
                      hashlib.sha1).digest()
    expected = base64.b64encode(digest).decode()
    return hmac.compare_digest(expected, signature)


# -- outbound judge trigger protection --------------------------------------

class RateLimiter:
    """Per-number cooldown + global daily cap for outbound test calls."""

    def __init__(self, cooldown_seconds: int = 3600, daily_cap: int = 20,
                 clock=time.time):
        self.cooldown = cooldown_seconds
        self.daily_cap = daily_cap
        self.clock = clock
        self._last: dict[str, float] = {}
        self._day: str | None = None
        self._count = 0

    def allow(self, number: str) -> tuple[bool, str]:
        now = self.clock()
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        if day != self._day:
            self._day, self._count = day, 0
        if self._count >= self.daily_cap:
            return False, "daily cap reached; try tomorrow"
        last = self._last.get(number)
        if last is not None and now - last < self.cooldown:
            wait = int(self.cooldown - (now - last))
            return False, f"this number was called recently; wait {wait}s"
        self._last[number] = now
        self._count += 1
        return True, "ok"
