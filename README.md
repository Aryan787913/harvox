# 🌾 KisanVaani — किसानवाणी

**One phone call tells a farmer which mandi pays the most for their crop — after transport cost — in Hindi, Hinglish or English. Then an SMS price card proves it.**

Built for the [Twilio Voice AI Hackathon](https://twilio.devpost.com/) (Track 1: Voice AI Agent).

## The problem

Over 100 million Indian farm households sell through mandis (wholesale markets).
The nearest mandi is often **not** the best-paying one — but a farmer with a
feature phone has no way to compare prices across markets, and headline prices
lie: a mandi paying ₹500/quintal more can still leave the farmer poorer after
truck fare. Price apps don't reach feature-phone, low-literacy users. A phone
call in their own language does.

## What it does

1. Farmer calls the KisanVaani number and speaks naturally:
   *"मुझे प्याज़ बेचना है"* ("I want to sell onions").
2. The agent confirms the crop and the farmer's district (confirm-back on
   every answer — phone audio is noisy), with fuzzy matching across Hindi,
   Hinglish, English and Marathi names, plus a DTMF keypad fallback.
3. It fetches mandi modal prices (Agmarknet via data.gov.in), computes
   **net earnings per quintal for every market** — price minus transport
   (₹30/q handling + ₹2.2/q/km shared truck) — and ranks by net, not headline.
4. It advises where *and when* to sell: 7-day price trend + tomorrow's
   Open-Meteo rain forecast for perishable crops.
5. It sends an **SMS price card** with the top markets, net figures, date and
   source — a visible artefact the farmer can show the commission agent.

Example answer (sample data): *"Vashi (Mumbai) pays ₹2,350/q; after ₹392
transport you earn ₹1,958/q — ₹208/q more than your home mandi Nashik."*

## Honesty by design

- **Prices are never invented.** Every number spoken comes from a fetched
  record or the bundled sample set. The optional LLM layer only rephrases,
  and a numeric guard in code (`kisanvaani/llm.py`) rejects any rephrasing
  that introduces a number not present in tool output.
- **Sample data is labelled** in speech, SMS and UI. Without a
  `DATA_GOV_API_KEY`, the agent uses bundled illustrative prices in realistic
  Agmarknet ranges and says so. With a free data.gov.in key, live Agmarknet
  prices replace them automatically (6-hour cache, honest fallback).
- Unknown trend = "unknown". The agent would rather say less than guess.

## Architecture

```mermaid
flowchart LR
    Farmer[📞 Farmer's phone] -->|voice| Relay[Twilio Conversation Relay<br/>hi-IN STT/TTS]
    Relay -->|WebSocket text| Agent[Agent core<br/>state machine]
    Agent --> Prices[Agmarknet prices<br/>data.gov.in + cache]
    Agent --> Weather[Open-Meteo<br/>weather]
    Agent --> Advice[Transport +<br/>sell/hold rules]
    Agent --> LLM[Gemini rephrase<br/>numeric-guarded, optional]
    Agent -->|SMS price card| SMS[Twilio SMS]
    SMS --> Farmer
    Agent --> Dash[Web dashboard<br/>simulated call]
```

The agent core is **transport-agnostic** (text in / text out): the same brain
runs behind Conversation Relay (primary), a Media Streams fallback adapter,
the CLI simulator and the web dashboard judges can test without telephony.

## Quickstart

```bash
./run.sh                 # dashboard + simulated call at http://127.0.0.1:5000
python cli.py --demo     # scripted Hindi demo call in the terminal
python cli.py            # interactive simulated call
python -m pytest tests/  # 16 tests
```

No API keys needed to run: sample prices + live Open-Meteo weather.
Copy `.env.example` to `.env` to add live Agmarknet prices
(`DATA_GOV_API_KEY`, free from data.gov.in) and optional Gemini rephrasing
(`GEMINI_API_KEY`, free tier). Secrets live in environment variables only.

## Tech stack

Python 3.12 · Flask · Twilio Conversation Relay + SMS (Phase 2) ·
Agmarknet / data.gov.in · Open-Meteo · Gemini free tier (optional) ·
pytest (16 tests: matching, pricing, advice, conversation, numeric guard)

## AI-use disclosure

AI tools were used to help build this project (code generation, copy).
Runtime AI is limited to optional, numeric-guarded rephrasing; all prices and
advice come from deterministic tools and stated rules.

## Licence

MIT — see [LICENSE](LICENSE). Agmarknet data via data.gov.in under the
Government Open Data Licence (attribution: Agmarknet / data.gov.in).
