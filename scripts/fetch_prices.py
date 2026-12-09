# -*- coding: utf-8 -*-
"""抓 0050.TW / 00631L.TW / ^VIX 全史日線（Yahoo chart API），存到 data\*.json。
任何有 Python 的機器都可跑，不需要瀏覽器工具。
用法：python scripts\fetch_prices.py
"""
import json, os, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

def fetch(sym):
    p1, p2 = 1041379200, int(time.time())  # 2003-01-01 起
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={p2}&interval=1d"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        j = json.load(r)
    res = j["chart"]["result"][0]
    ts = res["timestamp"]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
    rows = []
    import datetime
    for i, t in enumerate(ts):
        if q["close"][i] is None:
            continue
        d = datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")
        rows.append({"d": d, "c": q["close"][i], "a": adj[i] if adj else None})
    return rows

for name, sym in [("e0050", "0050.TW"), ("e00631L", "00631L.TW"), ("evix", "%5EVIX")]:
    rows = fetch(sym)
    with open(os.path.join(DATA, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    print(name, "rows=", len(rows), rows[0]["d"], "->", rows[-1]["d"])
print("DONE")