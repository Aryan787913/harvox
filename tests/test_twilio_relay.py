"""Conversation Relay adapter tests: full simulated phone calls, no Twilio
account needed. Frames mirror the documented Relay protocol."""
import xml.etree.ElementTree as ET

from harvox.twilio_relay import (RateLimiter, RelaySession, build_twiml,
                                 greeting_text, send_sms,
                                 validate_twilio_signature)


def prompt(text, lang="en", last=True):
    return {"type": "prompt", "voicePrompt": text, "lang": lang,
            "last": last}


def texts(frames):
    return [f["token"] for f in frames if f["type"] == "text"]


def test_setup_and_partial_prompt_are_silent():
    s = RelaySession()
    assert s.handle({"type": "setup", "callSid": "CA1",
                     "from": "+254700000000", "to": "+14155550123"}) == []
    assert s.caller == "+254700000000"
    assert s.handle(prompt("Ken", last=False)) == []
    assert s.handle({"type": "interrupt",
                     "utteranceUntilInterrupt": "Wel"}) == []
    assert s.handle({"type": "error", "description": "x"}) == []
    assert s.handle("not a dict") == []


def test_full_kenya_call_sends_sms_once_and_ends():
    sent = []
    s = RelaySession(on_sms=lambda to, card: sent.append((to, card)))
    s.handle({"type": "setup", "callSid": "CA2", "from": "+254711111111"})
    for line in ["Kenya", "yes", "I want to sell maize", "yes",
                 "I am near Nakuru", "yes"]:
        frames = s.handle(prompt(line))
        assert texts(frames), line
        assert frames[-1] == {"type": "text",
                              "token": frames[-1]["token"], "last": True}
    # SMS price card fired exactly once, to the caller, labelled sample.
    assert len(sent) == 1
    assert sent[0][0] == "+254711111111"
    assert "Harvox" in sent[0][1]
    frames = s.handle(prompt("no"))
    assert frames[-1] == {"type": "end"}
    assert s.handle(prompt("hello?")) == []      # ended: stays silent
    assert len(sent) == 1


def test_spanish_call_switches_relay_language():
    s = RelaySession()
    s.handle({"type": "setup", "callSid": "CA3", "from": "+5215500000000"})
    frames = s.handle(prompt("México", lang="es"))
    langs = [f for f in frames if f["type"] == "language"]
    assert langs and langs[0]["ttsLanguage"] == "es-MX"
    assert langs[0]["transcriptionLanguage"] == "es-MX"
    # Language frame comes before the spoken reply.
    assert frames.index(langs[0]) < len(frames) - 1
    # No repeat switch while language stays Spanish.
    frames = s.handle(prompt("sí", lang="es"))
    assert not [f for f in frames if f["type"] == "language"]


def test_dtmf_digit_reaches_agent():
    s = RelaySession()
    s.handle({"type": "setup", "callSid": "CA4", "from": "+919999999999"})
    s.handle(prompt("India"))
    s.handle(prompt("yes"))
    frames = s.handle({"type": "dtmf", "digit": "1"})   # 1 = maize
    assert texts(frames)


def test_turn_cap_ends_call_politely(monkeypatch):
    import harvox.twilio_relay as relay
    monkeypatch.setattr(relay, "MAX_TURNS", 2)
    s = RelaySession()
    s.handle({"type": "setup", "callSid": "CA5", "from": "+10000000000"})
    s.handle(prompt("Kenya"))
    s.handle(prompt("yes"))
    frames = s.handle(prompt("maize"))
    assert frames[-1] == {"type": "end"}
    assert "time limit" in texts(frames)[0]


def test_twiml_is_valid_and_multilingual():
    xml = build_twiml("wss://harvox.example.com/relay", greeting_text())
    root = ET.fromstring(xml)
    relay = root.find("./Connect/ConversationRelay")
    assert relay is not None
    assert relay.get("url") == "wss://harvox.example.com/relay"
    assert relay.get("transcriptionProvider") == "Deepgram"
    assert relay.get("transcriptionLanguage") == "multi"
    assert relay.get("ttsProvider") == "ElevenLabs"
    assert relay.get("dtmfDetection") == "true"
    assert relay.get("welcomeGreeting") == greeting_text()
    codes = {el.get("code") for el in relay.findall("Language")}
    assert {"en-US", "es-MX", "pt-BR", "fr-FR", "hi-IN"} <= codes


def test_send_sms_dry_run_without_config():
    assert send_sms("+254711111111", "card", env={})["status"] == "dry_run"


def test_signature_validation_roundtrip():
    import base64
    import hashlib
    import hmac
    url = "https://harvox.example.com/twiml"
    params = {"CallSid": "CA9", "From": "+254711111111"}
    payload = url + "".join(f"{k}{params[k]}" for k in sorted(params))
    sig = base64.b64encode(hmac.new(
        b"secret", payload.encode(), hashlib.sha1).digest()).decode()
    assert validate_twilio_signature(url, params, sig, "secret")
    assert not validate_twilio_signature(url, params, sig, "wrong")
    assert not validate_twilio_signature(url, params, "", "secret")


def test_rate_limiter_cooldown_and_daily_cap():
    now = [1_000_000.0]
    rl = RateLimiter(cooldown_seconds=3600, daily_cap=2,
                     clock=lambda: now[0])
    assert rl.allow("+14155550123")[0]
    assert not rl.allow("+14155550123")[0]        # cooldown
    assert rl.allow("+442071234567")[0]
    assert not rl.allow("+919876543210")[0]       # daily cap
    now[0] += 90_000                               # next day
    assert rl.allow("+919876543210")[0]
