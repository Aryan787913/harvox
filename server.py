#!/usr/bin/env python3
"""Harvox production server: dashboard + Twilio Conversation Relay.

One process serves everything judges touch:
  GET  /            dashboard + simulated call (from app.py)
  POST /twiml       voice webhook for the Harvox number -> Relay TwiML
  WS   /relay       Conversation Relay WebSocket (STT/TTS by Twilio)
  POST /api/call-me judge trigger: Harvox calls your number (rate-limited)

Config is environment-only (never commit secrets):
  PUBLIC_BASE_URL     e.g. https://harvox.example.com (for wss:// + TwiML)
  TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN / TWILIO_PHONE_NUMBER
Without Twilio env vars the dashboard and simulated call still work;
SMS and outbound calls dry-run and say so.
"""
import json
import os
import re

from flask import Response, jsonify, request
from flask_sock import Sock

from app import app  # dashboard routes + simulated-call API
from harvox.twilio_relay import (RateLimiter, RelaySession, build_twiml,
                                 greeting_text, send_sms,
                                 validate_twilio_signature)

sock = Sock(app)
limiter = RateLimiter(
    cooldown_seconds=int(os.environ.get("HARVOX_CALL_COOLDOWN", "3600")),
    daily_cap=int(os.environ.get("HARVOX_CALL_DAILY_CAP", "20")))

E164 = re.compile(r"^\+[1-9]\d{7,14}$")


def _public_base() -> str:
    base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    if base:
        return base
    return request.host_url.rstrip("/")


def _ws_url() -> str:
    base = _public_base()
    scheme = "wss" if base.startswith("https") else "ws"
    return f"{scheme}://{base.split('://', 1)[-1]}/relay"


@app.route("/twiml", methods=["GET", "POST"])
def twiml():
    token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    if token:  # only enforce once configured, so local tests still work
        ok = validate_twilio_signature(
            request.url, request.form.to_dict(),
            request.headers.get("X-Twilio-Signature", ""), token)
        if not ok:
            return Response("invalid signature", status=403)
    xml = build_twiml(_ws_url(), greeting_text())
    return Response(xml, mimetype="text/xml")


@sock.route("/relay")
def relay(ws):
    session = RelaySession(
        on_sms=lambda to, card: print(send_sms(to, card), flush=True))
    while True:
        raw = ws.receive()
        if raw is None:
            break
        try:
            msg = json.loads(raw)
        except (ValueError, TypeError):
            continue
        for frame in session.handle(msg):
            ws.send(json.dumps(frame))
        if session.ended:
            break


@app.post("/api/call-me")
def call_me():
    """Judge trigger: place an outbound Harvox call to a given number."""
    number = (request.get_json(force=True, silent=True) or {}).get(
        "number", "").strip()
    if not E164.match(number):
        return jsonify(error="enter a number in international format, "
                             "e.g. +14155550123"), 400
    allowed, reason = limiter.allow(number)
    if not allowed:
        return jsonify(error=reason), 429

    sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
    token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    sender = os.environ.get("TWILIO_PHONE_NUMBER", "")
    if not (sid and token and sender):
        return jsonify(status="dry_run",
                       note="Twilio not configured yet; no call placed.")
    try:
        import requests
        resp = requests.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Calls.json",
            auth=(sid, token),
            data={"From": sender, "To": number,
                  "Url": f"{_public_base()}/twiml",
                  "TimeLimit": os.environ.get("HARVOX_MAX_CALL_SECONDS",
                                              "600")},
            timeout=10)
    except Exception as exc:
        return jsonify(error=f"call failed: {type(exc).__name__}"), 502
    if resp.status_code in (200, 201):
        return jsonify(status="calling", to=number)
    return jsonify(error="Twilio rejected the call",
                   http=resp.status_code), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
