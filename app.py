#!/usr/bin/env python3
"""Harvox dashboard + simulated-call web harness (global edition).

Judges test the full conversation in the browser: country picker, live
market comparison in local currency/unit, transcript, SMS preview.
Same agent core sits behind Twilio Conversation Relay in Phase 2.
"""
import os
import uuid

from flask import Flask, jsonify, request

from harvox.agent import HarvoxAgent
from harvox.advice import advise, rank_markets
from harvox.data import COUNTRIES, CROPS, crops_for_country, format_money
from harvox.prices import get_prices
from harvox.sms import build_sms_card
from harvox.weather import get_weather

app = Flask(__name__)
CALLS: dict[str, HarvoxAgent] = {}

PAGE = '<!doctype html><html lang="en"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Harvox — Sell your harvest for more, anywhere on Earth</title>\n<style>\n:root{--bg:#0d1512;--card:#152019;--line:#24402f;--txt:#e8f2e9;--mut:#9db8a4;--acc:#4ade80;--gold:#fbbf24}\n*{box-sizing:border-box}body{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--txt)}\nheader{padding:28px 20px 8px;text-align:center}h1{margin:0;font-size:38px}h1 span{color:var(--acc)}\n.sub{color:var(--mut);max-width:780px;margin:8px auto;line-height:1.55}\n.stats{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin:14px auto;max-width:900px}\n.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 16px;text-align:center}\n.stat b{color:var(--gold);font-size:20px;display:block}.stat span{color:var(--mut);font-size:12px}\nmain{max-width:1100px;margin:0 auto;padding:16px;display:grid;grid-template-columns:1fr 1fr;gap:16px}\n@media(max-width:820px){main{grid-template-columns:1fr}}\n.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}\n.card h2{margin:0 0 10px;font-size:17px}\n#transcript{height:320px;overflow:auto;display:flex;flex-direction:column;gap:8px}\n.msg{padding:9px 12px;border-radius:12px;max-width:88%;line-height:1.45}\n.agent{background:#1c2f22;align-self:flex-start}.caller{background:#243b2c;align-self:flex-end;border:1px solid var(--line)}\n.row{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}input{flex:1;padding:11px;border-radius:10px;border:1px solid var(--line);background:#0f1a13;color:var(--txt)}\nbutton{padding:11px 16px;border:0;border-radius:10px;background:var(--acc);color:#06280f;font-weight:700;cursor:pointer}\nbutton.ghost{background:transparent;color:var(--acc);border:1px solid var(--acc)}\ntable{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:7px 6px;text-align:right;border-bottom:1px solid var(--line)}\nth:first-child,td:first-child{text-align:left}.best{color:var(--gold);font-weight:700}\n.bar{height:14px;background:#22392a;border-radius:7px;margin:4px 0 10px;overflow:hidden}\n.bar i{display:block;height:100%;background:linear-gradient(90deg,#22c55e,#fbbf24)}\n#sms{white-space:pre-wrap;background:#0f1a13;border:1px dashed var(--line);border-radius:12px;padding:12px;font-family:ui-monospace,monospace;font-size:13px;min-height:90px}\n.note{color:var(--mut);font-size:12.5px}select{padding:9px;border-radius:9px;background:#0f1a13;color:var(--txt);border:1px solid var(--line)}\n.chips{display:flex;gap:6px;flex-wrap:wrap}.chip{border:1px solid var(--line);border-radius:999px;padding:4px 11px;font-size:12.5px;color:var(--mut)}\n</style></head><body>\n<header><h1>🌍 Har<span>vox</span></h1>\n<p class="sub">Essential economic information by <b>voice</b>, for the world\'s farmers — no smartphone,\nno internet, no app. One phone call, in your language, answers: <b>where should I sell my crop,\nand what do I actually earn after transport?</b> Then an SMS price card proves it.</p>\n<div class="stats">\n<div class="stat"><b>570M+</b><span>farms worldwide (FAO)</span></div>\n<div class="stat"><b>~35%</b><span>of world food from smallholders (FAO)</span></div>\n<div class="stat"><b>2.2B</b><span>people still offline (ITU 2025)</span></div>\n<div class="stat"><b>8 countries</b><span>6 languages · 8 currencies</span></div>\n</div>\n<div class="chips" style="justify-content:center" id="coverage"></div>\n<p class="note">Prices shown are labelled sample data until live market feeds connect country by country.</p></header>\n<main>\n<section class="card"><h2>📞 Simulated call — try any country</h2>\n<div id="transcript"></div>\n<div class="row"><input id="say" placeholder="Type what the farmer says… e.g. Kenya">\n<button id="send">Say</button></div>\n<div class="row">\n<button class="ghost" data-demo="ke">▶ 🇰🇪 Kenya maize</button>\n<button class="ghost" data-demo="br">▶ 🇧🇷 Brazil coffee</button>\n<button class="ghost" data-demo="in">▶ 🇮🇳 India onion</button>\n<button class="ghost" data-demo="mx">▶ 🇲🇽 Mexico maize</button>\n<button class="ghost" id="restart">↺ Restart</button></div>\n<p class="note">English default; auto-detects Spanish, Portuguese, French, Hindi. Confirm-back on every answer, DTMF keypad fallback.</p></section>\n<section class="card"><h2>📊 Market comparison (net of transport)</h2>\n<div class="row"><select id="country"></select><select id="crop"></select><select id="region"></select>\n<button id="load">Load prices</button></div>\n<div id="chart" style="margin-top:12px"></div><div id="table"></div>\n<p class="note" id="srcnote"></p></section>\n<section class="card"><h2>📩 SMS price card (sent after the call)</h2><div id="sms">— appears after the agent gives its answer —</div></section>\n<section class="card"><h2>🧠 How it decides</h2>\n<p class="note" style="font-size:14px;line-height:1.6">Net earnings = market price − transport\n(per-country shared-truck economics, local currency, local unit: 90-kg bag, saca, quintal, bushel, tonne…).\nMarkets ranked by net, not headline price. Sell/hold uses the 7-day trend + tomorrow\'s Open-Meteo rain\nfor perishables. The optional LLM only rephrases — a numeric guard rejects any reply containing a number\nthat did not come from tool data, so prices can never be invented.</p></section>\n</main>\n<script>\nlet callId=null,META=null;const T=document.getElementById(\'transcript\');\nconst DEMOS={ke:[\'Kenya\',\'yes\',\'I want to sell maize\',\'yes\',\'I am near Nakuru\',\'yes\',\'no\'],\nbr:[\'Brasil\',\'sim\',\'quero vender café\',\'sim\',\'estou perto de Uberlândia\',\'sim\',\'não\'],\nin:[\'India\',\'yes\',\'मुझे प्याज़ बेचना है\',\'हां\',\'मैं नाशिक से हूँ\',\'हां\',\'नहीं\'],\nmx:[\'México\',\'sí\',\'quiero vender maíz\',\'sí\',\'estoy cerca de Guadalajara\',\'sí\',\'no\']};\nfunction add(who,text){const d=document.createElement(\'div\');d.className=\'msg \'+who;d.textContent=text;T.appendChild(d);T.scrollTop=T.scrollHeight}\nasync function start(){T.innerHTML=\'\';const r=await fetch(\'/api/call/start\',{method:\'POST\'});const j=await r.json();callId=j.call_id;add(\'agent\',\'🤖 \'+j.reply)}\nasync function say(text){if(!text)return;add(\'caller\',\'📞 \'+text);\n const r=await fetch(\'/api/call/turn\',{method:\'POST\',headers:{\'Content-Type\':\'application/json\'},body:JSON.stringify({call_id:callId,text})});\n const j=await r.json();add(\'agent\',\'🤖 \'+j.reply);\n if(j.sms_card)document.getElementById(\'sms\').textContent=j.sms_card;\n if(j.options&&j.options.length)render(j.options,j.source_note,j.money)}\ndocument.getElementById(\'send\').onclick=()=>{const i=document.getElementById(\'say\');say(i.value.trim());i.value=\'\'};\ndocument.getElementById(\'say\').onkeydown=e=>{if(e.key===\'Enter\')document.getElementById(\'send\').click()};\ndocument.getElementById(\'restart\').onclick=start;\ndocument.querySelectorAll(\'[data-demo]\').forEach(b=>b.onclick=async()=>{await start();\n for(const l of DEMOS[b.dataset.demo]){await new Promise(r=>setTimeout(r,650));await say(l)}});\nfunction render(opts,note,money){const max=Math.max(...opts.map(o=>o.net));\n document.getElementById(\'chart\').innerHTML=opts.slice(0,6).map(o=>\n  `<div style="display:flex;justify-content:space-between;font-size:13px"><span>${o.market_name}${o.is_home?\' (home)\':\'\'}</span><b>${o.net_fmt} net</b></div><div class="bar"><i style="width:${Math.round(o.net/max*100)}%"></i></div>`).join(\'\');\n document.getElementById(\'table\').innerHTML=`<table><tr><th>Market</th><th>Price</th><th>Dist km</th><th>Transport</th><th>Net</th></tr>`+\n  opts.map((o,i)=>`<tr class="${i===0?\'best\':\'\'}"><td>${o.market_name}${i===0?\' ★\':\'\'}</td><td>${o.price_fmt}</td><td>${o.distance_km}</td><td>${o.transport_fmt}</td><td>${o.net_fmt}</td></tr>`).join(\'\')+\'</table>\';\n document.getElementById(\'srcnote\').textContent=note||\'\'}\nfunction fillCountry(){const code=document.getElementById(\'country\').value,c=META.countries[code];\n document.getElementById(\'crop\').innerHTML=c.crops.map(x=>`<option value="${x.key}">${x.name}</option>`).join(\'\');\n document.getElementById(\'region\').innerHTML=c.regions.map(r=>`<option value="${r}">${r}</option>`).join(\'\');\n loadPrices()}\nasync function loadPrices(){const co=document.getElementById(\'country\').value,c=document.getElementById(\'crop\').value,d=document.getElementById(\'region\').value;\n const j=await (await fetch(`/api/prices?country=${co}&crop=${c}&region=${encodeURIComponent(d)}`)).json();\n render(j.options,j.source_note,j.money);\n if(j.sms_card)document.getElementById(\'sms\').textContent=j.sms_card}\ndocument.getElementById(\'load\').onclick=loadPrices;\ndocument.getElementById(\'country\').onchange=fillCountry;\nasync function loadMeta(){META=await (await fetch(\'/api/meta\')).json();\n document.getElementById(\'country\').innerHTML=Object.entries(META.countries).map(([k,v])=>`<option value="${k}">${v.name} (${v.currency}/${v.unit})</option>`).join(\'\');\n document.getElementById(\'coverage\').innerHTML=Object.values(META.countries).map(v=>`<span class="chip">${v.name}</span>`).join(\'\');\n fillCountry()}\nloadMeta();start();\n</script></body></html>'


def _options_json(country, options):
    return [{
        "market": o.market, "market_name": o.market_name,
        "price": o.price, "price_fmt": format_money(country, o.price),
        "distance_km": o.distance_km, "transport": o.transport,
        "transport_fmt": format_money(country, o.transport),
        "net": o.net, "net_fmt": format_money(country, o.net),
        "is_home": o.is_home,
    } for o in options]


def _money_meta(country):
    c = COUNTRIES[country]
    return {"currency": c["currency"], "unit": c["unit"]}


@app.get("/")
def index():
    return PAGE


@app.get("/api/health")
def health():
    return jsonify(ok=True, service="harvox", countries=list(COUNTRIES))


@app.get("/api/meta")
def meta():
    return jsonify(countries={
        code: {
            "name": c["name"], "currency": c["currency"], "unit": c["unit"],
            "crops": [{"key": k, "name": CROPS[k]["names"]["en"]}
                      for k in crops_for_country(code)],
            "regions": sorted(c["regions"].keys()),
        } for code, c in COUNTRIES.items()})


@app.get("/api/prices")
def prices():
    country = request.args.get("country", "KE")
    crop = request.args.get("crop", "maize")
    region = request.args.get("region", "")
    if country not in COUNTRIES:
        return jsonify(error="unknown country"), 400
    c = COUNTRIES[country]
    if crop not in c["sample_prices"] or region not in c["regions"]:
        return jsonify(error="unknown crop or region for country"), 400
    options = rank_markets(country, crop, region, get_prices(country, crop))
    if not options:
        return jsonify(options=[], source_note="No prices available.")
    r = c["regions"][region]
    advice = advise(country, crop, options, get_weather(r["lat"], r["lon"]))
    best = advice.best
    note = (f"{c['name']} · prices per {c['unit']} · as of {best.date} · "
            f"Source: {best.source}"
            + (" · SAMPLE/demo data" if best.is_sample else ""))
    return jsonify(options=_options_json(country, options),
                   source_note=note, money=_money_meta(country),
                   sms_card=build_sms_card(country, crop, options, advice))


@app.post("/api/call/start")
def call_start():
    agent = HarvoxAgent()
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
        country=turn.country, sms_card=turn.sms_card,
        options=_options_json(turn.country, turn.options)
        if turn.country else [],
        money=_money_meta(turn.country) if turn.country else None,
        source_note=(f"Prices as of {best.date} · Source: {best.source}"
                     + (" · SAMPLE/demo data" if best.is_sample else ""))
        if best else None,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
