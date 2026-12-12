# -*- coding: utf-8 -*-
r"""老師立場頁的資料來源：
1) 抓 ^TWII 日線 OHLC（近一年多的交易日）→ data\twii.json（K 棒圖用開高低收）
2) 從 panic-index 站的 data\channels.json 擷取最近 45 天的三頻道留言情緒計數
   → data\comments_sentiment.json
panic-index 路徑用 --channels 指定（預設試幾種常見位置）；找不到就沿用舊檔。
用法：python scripts\export_teacher_data.py
"""
import json, os, sys, time, urllib.request, datetime, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

def fetch_twii():
    p1 = int(time.mktime(datetime.datetime(2025, 4, 1).timetuple()))
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/%5ETWII"
           f"?period1={p1}&period2={int(time.time())}&interval=1d")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        j = json.load(r)
    res = j["chart"]["result"][0]
    ts = res["timestamp"]
    q = res["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        if q["close"][i] is None:
            continue
        d = datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")
        c = round(q["close"][i], 2)
        # OHLC（K 棒圖用）；Yahoo 偶爾 o/h/l 缺值→以 c 補
        o = round(q["open"][i], 2) if q.get("open") and q["open"][i] is not None else c
        h = round(q["high"][i], 2) if q.get("high") and q["high"][i] is not None else c
        l = round(q["low"][i], 2) if q.get("low") and q["low"][i] is not None else c
        rows.append({"d": d, "o": o, "h": h, "l": l, "c": c})
    return rows

def default_channels_paths():
    here = ROOT
    cands = [
        os.path.join(here, "..", "..", "_hidden_tools", "panic-index", "data", "channels.json"),
        os.path.join(here, "..", "..", "..", "_hidden_tools", "panic-index", "data", "channels.json"),
        os.path.join(here, "..", "panic-index", "data", "channels.json"),
        os.path.join(here, "panic-index", "data", "channels.json"),
    ]
    return [os.path.normpath(c) for c in cands]

def slice_sentiment(channels_path, days=45):
    with open(channels_path, encoding="utf-8") as f:
        j = json.load(f)
    bd = j["by_day"]
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).strftime("%Y%m%d")
    out = {
        "source": "panic-index data/channels.json（每日三頻道留言 AI 判讀計數）",
        "source_generated_at": j.get("generated_at"),
        "window_days": days,
        "channels": {"s178": "哲哲", "gooaye": "股癌", "daren888": "陳昆仁"},
        "by_day": {d: bd[d] for d in sorted(bd) if d >= cutoff},
    }
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channels", default=None, help="panic-index 的 channels.json 路徑")
    ap.add_argument("--skip-twii", action="store_true")
    a = ap.parse_args()

    if not a.skip_twii:
        rows = fetch_twii()
        with open(os.path.join(DATA, "twii.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f)
        print("twii.json rows=", len(rows), rows[0]["d"], "->", rows[-1]["d"])

    cpath = a.channels
    if not cpath:
        for c in default_channels_paths():
            if os.path.exists(c):
                cpath = c
                break
    if cpath and os.path.exists(cpath):
        s = slice_sentiment(cpath)
        with open(os.path.join(DATA, "comments_sentiment.json"), "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False)
        print("comments_sentiment.json days=", len(s["by_day"]),
              "source_generated_at=", s["source_generated_at"])
    else:
        print("WARN: 找不到 channels.json（用 --channels 指定），沿用既有 comments_sentiment.json")

if __name__ == "__main__":
    main()