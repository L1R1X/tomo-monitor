#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, json, time, urllib.request, urllib.parse, re
from datetime import datetime
from zoneinfo import ZoneInfo
import sites
MSK=ZoneInfo("Europe/Moscow")
TELEGRAM_BOT_TOKEN=os.environ.get("TELEGRAM_BOT_TOKEN","").strip()
TELEGRAM_CHAT_ID=os.environ.get("TELEGRAM_CHAT_ID","").strip()
STATE_FILE="state.json"
def load_state():
    if not os.path.exists(STATE_FILE): return {"items":{}}
    try:
        d=json.load(open(STATE_FILE,encoding="utf-8"))
        return d if "items" in d else {"items":d}
    except: return {"items":{}}
def save_state(s):
    s["last_check"]=datetime.now(MSK).isoformat()
    json.dump(s, open(STATE_FILE,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
def send_telegram(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print(text[:2000]); return False
    ok=False
    for cid in [c.strip() for c in TELEGRAM_CHAT_ID.split(",") if c.strip()]:
        data=urllib.parse.urlencode({"chat_id":cid,"text":text,"parse_mode":"HTML"}).encode()
        req=urllib.request.Request(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage", data=data, headers={"User-Agent":"monitor"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                ok=ok or json.load(r).get("ok")
                print(f"  [TG] -> {cid}: ok")
        except Exception as e: print(f"  [TG] {cid}: {e}")
    return ok
def get_name(it): return it.get("name") or it.get("title") or "?"
def get_price(it): return it.get("price") or "—"
def main():
    print(f"=== check {datetime.now(MSK).isoformat()} ===")
    state=load_state(); old=state.get("items",{})
    print(f"v baze {len(old)}")
    now={}
    for name,fn in sites.SOURCES:
        t0=time.time()
        try:
            items=fn()
            for it in items: now[it["uid"]]=it
            print(f"  {name}: naydeno {len(items)} za {time.time()-t0:.1f}s")
        except Exception as e: print(f"  {name} propusk: {e}")
    # detect new / restock / price
    new=[v for k,v in now.items() if k not in old]
    restocked=[]
    for k,v in now.items():
        if k not in old: continue
        ov=old[k]
        # extra: "распродано" -> "" means back in stock
        if ov.get("extra") and not v.get("extra"):
            restocked.append(v)
    if not old and new:
        print(f"bootstrap {len(new)} - skip telegram, just save")
        new=[]; restocked=[]
    if new:
        shop=new[0].get("shop","") if new else ""
        lines=[f"🆕 <b>{shop} — {len(new)} novinok</b>\n"]
        for it in new[:10]:
            lines.append(f"• {get_name(it)}\n  {get_price(it)}  🏬 {it['shop']}\n  {it['link']}\n")
        if len(new)>10: lines.append(f"... i esche {len(new)-10} sht.")
        send_telegram("\n".join(lines))
    if restocked:
        shop=restocked[0].get("shop","") if restocked else ""
        lines=[f"♻️ <b>{shop} — Snova v nalichii ({len(restocked)})</b>\n"]
        for it in restocked[:10]:
            lines.append(f"• {get_name(it)}\n  {get_price(it)}  🏬 {it['shop']}\n  {it['link']}\n")
        if len(restocked)>10: lines.append(f"... i esche {len(restocked)-10} sht.")
        send_telegram("\n".join(lines))
    if not new and not restocked: print("Izmeneniy net")
    state["items"]=now; save_state(state)
    print(f"sokhraneno {len(now)}")
if __name__=="__main__": main()
