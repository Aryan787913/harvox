# 🌍 Harvox

**Essential economic information by voice, for the world's farmers.**
No smartphone, no internet, no app — one phone call, in your language,
answers the question that decides a family's income:
*where should I sell my crop, and what do I actually earn after transport?*
Then an SMS price card proves it.

Built for the [Twilio Voice AI Hackathon](https://twilio.devpost.com/)
(Track 1: Voice AI Agent).

## Why this matters — the scale of the problem

- There are roughly **570 million farms worldwide**; five of every six are
  under two hectares, and smallholder farmers produce **around a third
  (roughly 35%) of the world's food** (FAO, 2021). Family farms produce
  around 80% of the world's food in value terms (FAO).
- **2.2 billion people remained offline in 2025** (ITU *Facts and Figures
  2025*), most of them in low- and middle-income countries — exactly where
  most small farms are. Price apps, dashboards and market websites do not
  reach them. A voice call on any phone does.
- Every harvest, a farmer guesses: sell at the nearest market, or pay for
  transport to a farther one? Headline prices lie — a market paying more
  can still leave the farmer poorer after truck fare. Harvox does that
  maths out loud, in the caller's language, and sends written proof by SMS.

Sources: FAO, "Small family farmers produce a third of the world's food"
(23 Apr 2021), http://www.fao.org/newsroom/detail/Small-family-farmers-produce-a-third-of-the-world-s-food/en ·
ITU, *Measuring digital development: Facts and Figures 2025*,
https://www.itu.int/itu-d/sites/year-in-review-2025/home/index/bdt4impact-in-2025/statistics/

## What it does

1. Farmer calls the Harvox number from anywhere. The agent greets in
   English and auto-detects **Spanish, Portuguese, French, Hindi/Hinglish**
   (more languages = more templates, same brain).
2. It asks **country → crop → region**, confirming every answer back
   (phone audio is noisy), with multilingual fuzzy matching — *mahindi*,
   *milho*, *maíz*, मक्का all mean maize — plus a DTMF keypad fallback.
3. It compares markets **inside that country** and ranks by **net
   earnings**: price minus transport, in local currency and the local
   trading unit (Kenya 90-kg bag, Brazil 60-kg saca, India quintal,
   US bushel, Mexico tonne, Nigeria 100-kg bag, Indonesia/Philippines kg).
4. It advises where *and when* to sell: 7-day price trend + tomorrow's
   Open-Meteo rain forecast for perishable crops.
5. It sends an **SMS price card**: top markets, net figures, date, source —
   a visible artefact the farmer can show any buyer.

Coverage today: **Kenya, Brazil, India, United States, Nigeria, Indonesia,
Mexico, Philippines** — 8 countries, 8 currencies, 6 languages. India is
one supported region among many; adding a country is a data entry
(markets, currency, unit, transport economics), not a rewrite.

Demo answers (labelled sample data):
- 🇰🇪 Nakuru maize → Nairobi nets **KSh 3,733/bag** vs KSh 3,628 at home.
- 🇧🇷 Uberlândia coffee → Santos nets **R$ 2,318.10/saca**, +R$ 171.70.
- 🇮🇳 Nashik onion → Vashi nets **₹1,958/quintal**, +₹208.
- 🇲🇽 Guadalajara maize → ranked in MX$/tonne, in Spanish.

## Honesty by design

- **Prices are never invented.** Every number spoken comes from a fetched
  record or the bundled sample set. The optional LLM layer only rephrases,
  and a numeric guard in code (`harvox/llm.py`) rejects any rephrasing
  that introduces a number not present in tool output.
- **Sample data is labelled** in speech, SMS and UI, in every language.
- Unknown trend = "unknown". The agent would rather say less than guess.

## Data sources (verified reachable 26 Dec 2026)

| Source | Status |
|---|---|
| Open-Meteo forecast + geocoding | ✅ Live, no key (weather, place lookup) |
| FAO GIEWS FPMA food prices | Reachable; no simple no-key per-market JSON API found — integration path documented, not faked |
| World Bank API / Pink Sheet | API reachable; Pink Sheet is a monthly benchmark file, not a live per-market feed |
| USDA QuickStats / MARS | Reachable; needs free key (MARS returns 403 without) |
| Agmarknet via data.gov.in (India) | Live with free `DATA_GOV_API_KEY`; honest sample fallback without |

Live feeds connect country by country behind the same `get_prices()`
interface; until then each country runs on its labelled sample set in
realistic local ranges.

## Architecture

```mermaid
flowchart LR
    Farmer[📞 Farmer's phone<br/>anywhere on Earth] -->|voice| Relay[Twilio Conversation Relay<br/>multilingual STT/TTS]
    Relay -->|WebSocket text| Agent[Agent core<br/>country-aware state machine]
    Agent --> Prices[Market prices<br/>per-country feeds + cache]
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

The Relay adapter (`harvox/twilio_relay.py` + `server.py`) is built and
tested: TwiML voice webhook with Deepgram multi-language transcription and
ElevenLabs TTS, per-utterance language detection with mid-call STT/TTS
switching (en/es/pt/fr/hi), DTMF keypad fallback, SMS price card after the
answer, a rate-limited judge "call me" trigger, per-call turn/time caps to
protect credit, and Twilio signature validation. It activates by setting
`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` and
`PUBLIC_BASE_URL` in the environment — no code change. Deploy config for
Render's free tier is in `render.yaml`.

## Quickstart

```bash
./run.sh                  # dashboard + simulated call at http://127.0.0.1:5000
python cli.py --demo-ke   # Kenya maize demo call (English)
python cli.py --demo-br   # Brazil coffee demo call (Portuguese)
python cli.py --demo-in   # India onion demo call (Hindi)
python cli.py --demo-mx   # Mexico maize demo call (Spanish)
python cli.py             # interactive simulated call, any country
python server.py          # dashboard + Twilio Relay endpoints
python -m pytest tests/   # 29 tests
```

No API keys needed to run: labelled sample prices + live Open-Meteo weather.
Copy `.env.example` to `.env` for live India prices (`DATA_GOV_API_KEY`,
free from data.gov.in) and optional Gemini rephrasing (`GEMINI_API_KEY`,
free tier). Secrets live in environment variables only.

## Tech stack

Python 3.12 · Flask · Twilio Conversation Relay + SMS ·
Open-Meteo · Agmarknet/data.gov.in · Gemini free tier (optional) ·
pytest (29 tests: multilingual matching, currency/units, net ranking,
advice, three-continent conversations, numeric guard, Relay protocol)

## AI-use disclosure

AI tools were used to help build this project (code generation, copy).
Runtime AI is limited to optional, numeric-guarded rephrasing; all prices
and advice come from deterministic tools and stated rules.

## Licence

MIT — see [LICENSE](LICENSE). Agmarknet data via data.gov.in under the
Government Open Data Licence (attribution: Agmarknet / data.gov.in).
