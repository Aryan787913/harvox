#!/usr/bin/env python3
"""KisanVaani dashboard + simulated-call web harness.

Judges can test the full conversation in the browser (no telephony needed):
live price table, market comparison chart, call transcript, SMS preview.
The same agent core will sit behind Twilio Conversation Relay in Phase 2.
"""
import os
import uuid

from flask import Flask, jsonify, request

from kisanvaani.agent import KisanVaaniAgent
from kisanvaani.advice import advise, rank_markets
from kisanvaani.data import CROPS, DISTRICTS
from kisanvaani.prices import get_prices
from kisanvaani.sms import build_sms_card
from kisanvaani.weather import get_weather

app = Flask(__name__)
CALLS: dict[str, KisanVaaniAgent] = {}

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KisanVaani — Mandi Price Voice Agent</title>
<style>
:root{--bg:#0d1512;--card:#152019;--line:#24402f;--txt:#e8f2e9;--mut:#9db8a4;--acc:#4ade80;--gold:#fbbf24}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--txt)}
header{padding:28px 20px 8px;text-align:center}h1{margin:0;font-size:34px}h1 span{color:var(--acc)}
.sub{color:var(--mut);max-width:720px;margin:8px auto}
main{max-width:1100px;margin:0 auto;padding:16px;display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:820px){main{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}
.card h2{margin:0 0 10px;font-size:17px}
#transcript{height:320px;overflow:auto;display:flex;flex-direction:column;gap:8px}
.msg{padding:9px 12px;border-radius:12px;max-width:88%;line-height:1.45}
.agent{background:#1c2f22;align-self:flex-start}.caller{background:#243b2c;align-self:flex-end;border:1px solid var(--line)}
.row{display:flex;gap:8px;margin-top:10px}input{flex:1;padding:11px;border-radius:10px;border:1px solid var(--line);background:#0f1a13;color:var(--txt)}
button{padding:11px 16px;border:0;border-radius:10px;background:var(--acc);color:#06280f;font-weight:700;cursor:pointer}
button.ghost{background:transparent;color:var(--acc);border:1px solid var(--acc)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:7px 6px;text-align:right;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}.best{color:var(--gold);font-weight:700}
.bar{height:14px;background:#22392a;border-radius:7px;margin:4px 0 10px;overflow:hidden}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#22c55e,#fbbf24)}
#sms{white-space:pre-wrap;background:#0f1a13;border:1px dashed var(--line);border-radius:12px;padding:12px;font-family:ui-monospace,monospace;font-size:13px;min-height:90px}
.note{color:var(--mut);font-size:12.5px}select{padding:9px;border-radius:9px;background:#0f1a13;color:var(--txt);border:1px solid var(--line)}
</style></head><body>
<header><h1>🌾 Kisan<span>Vaani</span></h1>
<p class="sub">A Hindi / Hinglish / English phone hotline that tells a farmer which mandi
pays the most for their crop <b>after transport cost</b> — then proves it with an SMS price card.
Try the simulated call below. Prices shown are labelled sample data until the live Agmarknet key is connected.</p></header>
<main>
<section class="card"><h2>📞 Simulated call</h2>
<div id="transcript"></div>
<div class="row"><input id="say" placeholder="Type what the farmer says… e.g. मुझे प्याज़ बेचना है">
<button id="send">Say</button></div>
<div class="row"><button class="ghost" id="demoHi">▶ Hindi demo call</button>
<button class="ghost" id="demoEn">▶ English demo call</button>
<button class="ghost" id="restart">↺ Restart</button></div>
<p class="note">Confirm-back on every answer, fuzzy Hindi/Hinglish matching, DTMF keypad fallback (press 1–4) after two misses.</p></section>
<section class="card"><h2>📊 Market comparison (net of transport)</h2>
<div class="row"><select id="crop"></select><select id="district"></select>
<button id="load">Load prices</button></div>
<div id="chart" style="margin-top:12px"></div><div id="table"></div>
<p class="note" id="srcnote"></p></section>
<section class="card"><h2>📩 SMS price card (sent after the call)</h2><div id="sms">— appears after the agent gives its answer —</div></section>
<section class="card"><h2>🧠 How it decides</h2>
<p class="note" style="font-size:14px;line-height:1.6">Net earnings = mandi modal price − transport
(₹30/quintal handling + ₹2.2/quintal/km shared truck, road factor 1.25). Markets ranked by net, not headline price.
Sell/hold uses the 7-day price trend + tomorrow's Open-Meteo rain for perishables.
The LLM (optional, free-tier Gemini) only rephrases — a numeric guard rejects any reply containing a number
that did not come from tool data, so prices can never be invented.</p></section>
</main>
<script>
let callId=null;const T=document.getElementById('transcript');
function add(who,text){const d=document.createElement('div');d.className='msg '+who;d.textContent=text;T.appendChild(d);T.scrollTop=T.scrollHeight}
async function start(){T.innerHTML='';const r=await fetch('/api/call/start',{method:'POST'});const j=await r.json();callId=j.call_id;add('agent','🤖 '+j.reply)}
async function say(text){if(!text)return;add('caller','📞 '+text);
 const r=await fetch('/api/call/turn',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({call_id:callId,text})});
 const j=await r.json();add('agent','🤖 '+j.reply);
 if(j.sms_card)document.getElementById('sms').textContent=j.sms_card;
 if(j.options&&j.options.length)render(j.options,j.source_note)}
document.getElementById('send').onclick=()=>{const i=document.getElementById('say');say(i.value.trim());i.value=''};
document.getElementById('say').onkeydown=e=>{if(e.key==='Enter')document.getElementById('send').click()};
document.getElementById('restart').onclick=start;
async function demo(lines){await start();for(const l of lines){await new Promise(r=>setTimeout(r,650));await say(l)}}
document.getElementById('demoHi').onclick=()=>demo(['मुझे प्याज़ बेचना है','हां','मैं नाशिक से हूँ','हां','नहीं']);
document.getElementById('demoEn').onclick=()=>demo(['I want to sell onion','yes','I am from Nashik','yes','no']);
function render(opts,note){const max=Math.max(...opts.map(o=>o.net_rs));
 document.getElementById('chart').innerHTML=opts.slice(0,6).map(o=>
  `<div style="display:flex;justify-content:space-between;font-size:13px"><span>${o.market_en}${o.is_home?' (home)':''}</span><b>₹${o.net_rs}/q net</b></div><div class="bar"><i style="width:${Math.round(o.net_rs/max*100)}%"></i></div>`).join('');
 document.getElementById('table').innerHTML='<table><tr><th>Mandi</th><th>Price ₹/q</th><th>Dist km</th><th>Transport ₹</th><th>Net ₹/q</th></tr>'+
  opts.map((o,i)=>`<tr class="${i===0?'best':''}"><td>${o.market_en}${i===0?' ★':''}</td><td>${o.modal_price}</td><td>${o.distance_km}</td><td>${o.transport_rs}</td><td>${o.net_rs}</td></tr>`).join('')+'</table>';
 document.getElementById('srcnote').textContent=note||''}
async function loadMeta(){const j=await (await fetch('/api/meta')).json();
 document.getElementById('crop').innerHTML=j.crops.map(c=>`<option value="${c.key}">${c.en} (${c.hi})</option>`).join('');
 document.getElementById('district').innerHTML=j.districts.map(d=>`<option value="${d}">${d}</option>`).join('');
 document.getElementById('district').value='nashik';loadPrices()}
async function loadPrices(){const c=document.getElementById('crop').value,d=document.getElementById('district').value;
 const j=await (await fetch(`/api/prices?crop=${c}&district=${d}`)).json();render(j.options,j.source_note);
 if(j.sms_card)document.getElementById('sms').textContent=j.sms_card}
document.getElementById('load').onclick=loadPrices;
loadMeta();start();
</script></body></html>"""


def _options_json(options):
    return [{
        "market": o.market, "market_en": o.market_en, "modal_price": o.modal_price,
        "distance_km": o.distance_km, "transport_rs": o.transport_rs,
        "net_rs": o.net_rs, "is_home": o.is_home,
    } for o in options]


@app.get("/")
def index():
    return PAGE


@app.get("/api/health")
def health():
    return jsonify(ok=True, service="kisanvaani")


@app.get("/api/meta")
def meta():
    return jsonify(
        crops=[{"key": k, "en": v["en"], "hi": v["hi"]} for k, v in CROPS.items()],
        districts=sorted(DISTRICTS.keys()),
    )


@app.get("/api/prices")
def prices():
    crop = request.args.get("crop", "onion")
    district = request.args.get("district", "nashik")
    if crop not in CROPS or district not in DISTRICTS:
        return jsonify(error="unknown crop or district"), 400
    quotes = get_prices(crop, CROPS[crop]["en"])
    options = rank_markets(crop, district, quotes)
    if not options:
        return jsonify(options=[], source_note="No prices available.")
    d = DISTRICTS[district]
    advice = advise(crop, options, get_weather(d["lat"], d["lon"]))
    best = advice.best
    note = (f"Prices as of {best.date} · Source: {best.source}"
            + (" · SAMPLE/demo data" if best.is_sample else ""))
    return jsonify(options=_options_json(options), source_note=note,
                   sms_card=build_sms_card(crop, options, advice))


@app.post("/api/call/start")
def call_start():
    agent = KisanVaaniAgent()
    call_id = uuid.uuid4().hex
    CALLS[call_id] = agent
    turn = agent.start()
    return jsonify(call_id=call_id, reply=turn.reply, state=turn.state)


@app.post("/api/call/turn")
def call_turn():
    body = request.get_json(force=True)
    agent = CALLS.get(body.get("call_id", ""))
    if agent is None:
        return jsonify(error="unknown call_id; start a new call"), 404
    turn = agent.handle(body.get("text", ""))
    best = turn.advice.best if turn.advice else None
    return jsonify(
        reply=turn.reply, state=turn.state, done=turn.done,
        sms_card=turn.sms_card, options=_options_json(turn.options),
        source_note=(f"Prices as of {best.date} · Source: {best.source}"
                     + (" · SAMPLE/demo data" if best.is_sample else ""))
        if best else None,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
