# -*- coding: utf-8 -*-
"""建「老師立場追蹤」分頁（analysts.html）：股癌／哲哲／昆仁 立場＋粉絲留言情緒＋台股位置。
重跑＝先抓 panic-index 的 JSON（快取到 %TEMP%）再產頁；立場內容為本檔內策展資料（來源＝Workspace 股票相關 三立場檔）。"""
import json, os, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysts.html")
CACHE = os.path.join(os.environ.get("TEMP", "."), "agent_scratch", "2026-12-09", "analyst-page")

def fetch_json(url, name):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=30).read()
        os.makedirs(CACHE, exist_ok=True)
        with open(os.path.join(CACHE, name), "wb") as f:
            f.write(raw)
        return json.loads(raw.decode("utf-8"))
    except Exception as e:
        p = os.path.join(CACHE, name)
        if os.path.exists(p):
            print("  (cache fallback)", name)
            return json.load(open(p, encoding="utf-8"))
        raise

PANIC = fetch_json("https://horace1171.github.io/panic-index/data/panic.json", "panic.json")
CH = fetch_json("https://horace1171.github.io/panic-index/data/channels.json", "channels.json")["by_day"]
DAILY = fetch_json("https://horace1171.github.io/panic-index/data/daily.json", "daily.json")["channels"]

# ---- 0050／^TWII 位置（repo 資料＋Yahoo 備援）----
def last_rows(fn):
    d = json.load(open(os.path.join(ROOT, "data", fn), encoding="utf-8"))
    return [r["a"] for r in d], d[-1]["d"]

c0050, d0050 = last_rows("e0050.json")
def ma(v, n): return sum(v[-n:]) / n
p0050 = {
    "d": d0050, "last": c0050[-1], "ma20": ma(c0050, 20), "ma200": ma(c0050, 200),
    "dd60": (c0050[-1] / max(c0050[-60:]) - 1) * 100,
}
LATEST = PANIC["latest"]
_twser = [e["taiex"] for e in PANIC["series"]]
TWII = {"d": LATEST["d"], "last": LATEST["taiex"], "chg": LATEST["chg"],
        "ma20": sum(_twser[-20:]) / 20, "ma60": sum(_twser[-60:]) / 60,
        "dd60": LATEST["dd60"], "hi60": max(_twser[-60:])}

# ---- 情緒資料：最近 30 個有留言日、三頻道 ----
CH_NAMES = {"gooaye": "股癌", "s178": "哲哲", "daren888": "昆仁"}
ORDER = ["gooaye", "s178", "daren888"]
def make_row(d):
    row = {"d": d}
    for k in ORDER:
        v = CH.get(d, {}).get(k)
        if v and v.get("tot"):
            t = v["tot"]
            row[k] = {
                "tot": t,
                "恐慌": v.get("恐慌", 0) / t * 100, "看空": v.get("看空", 0) / t * 100,
                "看多": v.get("看多", 0) / t * 100, "中立": v.get("中立", 0) / t * 100,
                "焦慮": v.get("焦慮", 0) / t * 100,
            }
        else:
            row[k] = None
    return row

days = sorted(CH)[-30:]
SENT = [make_row(d) for d in days]
days90 = sorted(CH.keys())[-90:]
ALL = [make_row(d) for d in days90]

TWII_SER = [(e["d"], e["taiex"]) for e in PANIC["series"] if e["d"] >= days[0]]
FEAR_SER = []
for d, t in TWII_SER:
    f = None
    for r in SENT:
        if r["d"] == d:
            vals = [r[k]["tot"] * r[k]["恐慌"] / 100 for k in ORDER if r[k]]
            f = sum(vals) if vals else None
    FEAR_SER.append((d, t, f))

# ---- SVG：堆疊柱（單頻道 30 日情緒佔比）----
SEGC = [("恐慌", "#f2705f"), ("看空", "#e6b055"), ("中立", "#9aa4b2"), ("看多", "#5aa9ff"), ("焦慮", "#c792ea")]
W, H = 340, 190
PADL, PADR, PADT, PADB = 8, 8, 22, 26

def stacked_svg(key):
    n = len(ALL)
    bw = 26
    W = 8 + 8 + bw * n
    H = 250
    PADT, PADB = 10, 52
    parts = []
    for i, r in enumerate(ALL):
        x = 8 + i * bw
        v = r[key]
        tip = r["d"][:4] + "-" + r["d"][4:6] + "-" + r["d"][6:]
        if not v:
            parts.append(f'<rect x="{x:.1f}" y="{H-PADB-3}" width="{bw-2:.1f}" height="3" fill="#2a3446"><title>{tip} 無留言</title></rect>')
        else:
            tip += f'｜留言 {v["tot"]} 則：' + "、".join(f"{seg} {v[seg]:.0f}%" for seg, _ in SEGC)
            y = H - PADB
            segs = []
            for seg, c in SEGC:
                hgt = v[seg] / 100 * (H - PADT - PADB)
                y -= hgt
                if hgt > 0.4:
                    segs.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-2:.1f}" height="{hgt:.1f}" fill="{c}"/>')
            parts.append('<g><title>' + tip + '</title>' + "".join(segs) + '</g>')
        cx = x + (bw - 2) / 2
        ly = H - PADB + 6
        parts.append(f'<text x="{cx:.1f}" y="{ly:.1f}" transform="rotate(90 {cx:.1f} {ly:.1f})" fill="#9aa4b2" font-size="9" text-anchor="start">{r["d"][4:6]}/{r["d"][6:]}</text>')
    return f'<div class="panwrap"><svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="display:block">{"".join(parts)}</svg></div>'

# ---- SVG：加權線＋恐慌數線（雙軸）----
def twii_fear_svg():
    W2, H2 = 700, 220
    PL, PR, PT, PB = 46, 46, 16, 26
    n = len(TWII_SER)
    tv = [t for _, t in TWII_SER]
    fv = [f for _, _, f in FEAR_SER if f is not None]
    tmin, tmax = min(tv), max(tv)
    fmax = max(fv) * 1.15
    def X(i): return PL + (W2 - PL - PR) * i / max(n - 1, 1)
    def YT(v): return PT + (H2 - PT - PB) * (1 - (v - tmin) / (tmax - tmin))
    def YF(v): return PT + (H2 - PT - PB) * (1 - v / fmax)
    parts = []
    for g in range(0, 5):
        y = PT + (H2 - PT - PB) * g / 4
        val = tmax - (tmax - tmin) * g / 4
        parts.append(f'<line x1="{PL}" y1="{y:.1f}" x2="{W2-PR}" y2="{y:.1f}" stroke="#2a3446"/>')
        parts.append(f'<text x="{PL-6}" y="{y+4:.1f}" fill="#9aa4b2" font-size="10" text-anchor="end">{val:,.0f}</text>')
    pts = " ".join(f"{X(i):.1f},{YT(t):.1f}" for i, (_, t) in enumerate(TWII_SER))
    parts.append(f'<polyline points="{pts}" fill="none" stroke="#f2705f" stroke-width="2"/>')
    fp = [(i, f) for i, (_, _, f) in enumerate(FEAR_SER) if f is not None]
    if fp:
        pts2 = " ".join(f"{X(i):.1f},{YF(f):.1f}" for i, f in fp)
        parts.append(f'<polyline points="{pts2}" fill="none" stroke="#c792ea" stroke-width="2" stroke-dasharray="4 3"/>')
    parts.append(f'<text x="{PL}" y="{H2-6}" fill="#9aa4b2" font-size="10">{TWII_SER[0][0][4:6]}/{TWII_SER[0][0][6:]}</text>')
    parts.append(f'<text x="{W2-PR}" y="{H2-6}" fill="#9aa4b2" font-size="10" text-anchor="end">{TWII_SER[-1][0][4:6]}/{TWII_SER[-1][0][6:]}</text>')
    parts.append(f'<text x="{W2-PR+6}" y="{PT+10}" fill="#f2705f" font-size="10">加權</text>')
    parts.append(f'<text x="{W2-PR+6}" y="{PT+24}" fill="#c792ea" font-size="10">恐慌數</text>')
    return f'<svg viewBox="0 0 {W2} {H2}" style="width:100%;height:auto">{"".join(parts)}</svg>'

# ---- 策展內容（來源＝Workspace 股票相關 三立場檔；引用一律帶出處與 ⚠ 標記）----
TIMELINE = {
"gooaye": [
 ("11/28", "EP718", "n", "反彈先當「反彈波」看；真正的考卷＝反彈碰到季線時的表現（尚未考）。"),
 ("12/02", "EP719", "w", "台積電定性翻轉：「現在算變貴的股票」（一兩月前說便宜＝自己推翻自己）；第一次把現金講成明確區間「15–20% cash／80 跟 100% 之間」；「記憶體還是缺」；點名錯誤行為＝追漲停、单一重壓；「2028 capex 放緩→本益比下修」是listeners提問、他未背書。"),
 ("12/05", "EP720", "w", "「最低持仓至少八成以上」；「恐懼是來自於你的現金不夠」；市場「本質上的改變」＝不再随便框一個族群一起噴；CAPEX/OPEX＝看盤新座標；担忧「川普突然跳車」；ETF 五年不變（0050／VOO／全球配置）。"),
 ("12/09", "EP721（ASR ⚠）", "n", "中立偏審慎：「戰場整理階段」；AI 為真但「不習慣去攤（加碼）被套到的東西」；供應鏈調查風險（ODM／OEM、neocloud 爆炸 ⚠）；轉向民間消費（Costco、Apple）。"),
],
"s178": [
 ("11/26", "直播", "x", "「明天拉到 4 萬」＝❌ 結算被否定。"),
 ("11/27", "直播", "v", "「下禮拜一 4 萬點」＝✅ 結算（11/30 收 41,119）。"),
 ("12/01", "字幕版", "v", "環球晶「888 以下＝禮物」＋加碼階梯 600／500（650 解套算式）；國巨「籌碼被散戶弄亂」→改拉華新科。"),
 ("12/02", "字幕版", "v", "智原買點第三版「300 以下＝禮物」（140／200／300 三線並存 ⚠）；群聯「2000 以下都是買盤」7.5% 殖利率 ⚠未核。"),
 ("12/03", "字幕版", "w", "第一次公開改口「年底 5 萬點機率小於 50%」；「下禮拜四要先減碼」（減什麼未說明）。"),
 ("12/04", "字幕版", "w", "非農「至少高於 15 萬、甚至高於 20 萬」預告；「下禮拜一就會報復性反彈」；國安基金「應該變 2 兆」⚠未核。"),
 ("12/07", "字幕版", "v", "暴跌日（−2,077 收 38,886）開頭喊「台股整組壞掉了」但立場沒翻空：「我還是認為明年是 6 萬」「等 6 萬點你會謝謝我」；雞排勝率自報「不到 10%」；非農預告 ❌ 結算被否定（「還給我少 0.6 萬人」）。"),
 ("12/08–11", "福利社多人場", "n", "無個人新集：12/08 panel 字幕全文無哲哲發言；12/09–12/11 三集皆「瘋狂股市福利社」多人節目、哲哲未出現（12/11 場主持人提及「哲哲老師最近很久沒有看到」）＝立場停在 12/07 版。來賓說法 ⚠ 不代表哲哲（江江：「想砍股票先等一等」「2 到 3 天不再創新低」守前低 35,442、「簡單來看底部應該就是 40,000 點」）。"),
],
"daren888": [
 ("12/01", "盤後", "n", "「主力洗盤／護跌不拉抬」框架；「本週一定有大怒神」；台積電「跌破季線可以買、跌停就可以買」；外資空單 11 萬口＝「吃投信豆腐、不是看空」⚠未核。"),
 ("12/02", "盤後", "n", "紅綠燈制度完整版（綠＝續抱／黃＝等投信砍完／紅＝反彈換掉）；CCL／ABF＝「投信多殺多砍出阿呆谷＝買點」。"),
 ("12/04", "盤前", "w", "「下週 Fed 恐怕要升息」FedWatch 70%／53% ⚠（與哲哲「100%」矛盾）；投信持股 10%＝臨界點。"),
 ("12/05", "加錄", "n", "輝達遲繳財報＝「鬼故事假利空」；升息機率剩 46% ⚠。"),
 ("12/07", "盤前＋盤後", "w", "定性翻轉：「輝達財報遲報是真利空、這次不再是鬼故事」但結論仍偏多（20 年前＋38% 類比 ⚠）；暴跌日「尊重解套／短線獲利了結的賣壓」「籌碼不行要果斷減碼」「我這邊準備要逢低買」「逢低彎腰撿鑽石」；「本週四之前台股恐怕又有大怒神」。"),
 ("12/08", "盤後", "w", "彭博下修 neocloud 資本支出 −40.6%，但「下修後明年資本支出仍年增 4 成」＝「需求都還在」；輝達「蠻大的利空」（12/08 當下口徑）。"),
 ("12/09", "盤前＋盤後", "v", "「祕密協議中國＝鬼故事／假利空」；遞延影響出貨「趨近於零」；台積電／聯發科／台達電「季線以下眼睛閉起來買起來，3 個月、半年不要看他」；「V 轉？不會，非常難」＝紀律型逢低買框架不變。"),
 ("12/10", "盤前＋盤後", "w", "盤前：輝達 10-Q 壓線繳交（財務不變、內控重大缺失＋出口合規風險、黃仁勳降薪 1 美元）「大事化小、罰錢了事」；Fed 升息 1 碼至 4–4.25%；「V 轉？不可能，非常非常難」第二隻腳打底。盤後：台積電 11 月營收 5,619 億＝月減 4.3%／年增 63.5% 歷史次高＝季節性合乎預期；「跌破季線的 AI 受惠股不要亂殺低——我都在等這種股票」；首提「520 翻倍計畫」（20%×5 檔取代 333）；技嘉出口走私傳聞否認＝黃燈。"),
 ("12/11", "盤前＋盤後", "v", "盤前：美股重挫（費半 -4.69%、夜盤 -1273 點）「量沒有大幅放大＝震盪打底、可能第三隻腳」；紅燈換股／黃燈去槓桿預留現金／綠燈續抱。盤後：台股 -2,065（Nscale 融資停工＋馬斯克 AI 債務論）「工程暫停不是訂單取消」「越多利空底部越扎實」「準備要逢低找買點」；引張忠謀「AI 不是泡沫」。"),
],
}

LEVELS = {
"gooaye": [
 ("部位紀律", "留 15–20% 現金（最低八成以上）", "紀律、非價位；「看不懂就進入保守狀態」", "v"),
 ("台積電", "「現在算變貴」（估值、無價位條件 ⚠）", "2330 12/07 收 2,140、季線下", "w"),
 ("ETF", "0050／VOO／全球配置；不碰主題／主動／槓桿", "0050 12/09 收 90.5（已破 200 日均線 −6.9%）", "n"),
 ("行為", "不要追漲停、不要單一重壓", "他點名的錯誤行為清單", "v"),
],
"s178": [
 ("大盤", "年底 5 萬點「機率不到 10%」（自報）；明年 6 萬「代表字就六」", "12/09 收 38,633：5 萬需 +29.4%、6 萬需 +55.3%", "w"),
 ("台積電", "3,000 元目標；「600 以下＝禮物」舊線未收", "2330 12/07 收 2,140；「600 以下」＝另一口徑、與現價矛盾 ⚠", "w"),
 ("環球晶", "888／600／500 加碼階梯；650 解套", "6488 本輪 Yahoo 404 ⚠ 現價未核", "w"),
 ("0050", "「100 以下一直加碼」", "0050 90.5＝已在「100 以下」區間（他的加碼線）", "v"),
],
"daren888": [
 ("台積電／2454／2308", "「季線以下可以買」", "2330 2,140 < MA60 2,356 ✅ 條件成立", "v"),
 ("投信高持股個股", "「尊重解套／獲利了結賣壓」「籌碼不行果斷減碼」", "紅黃綠燈無公開清單可核 ⚠", "w"),
 ("時間框架", "「本週四（12/10）之前恐怕又有大怒神」；輝達期限 12/10 6:30", "12/09 收 38,633 仍在月線下", "w"),
 ("操作", "「逢低彎腰撿鑽石」「等待輝達、等待美股回穩再攻」", "部位紀律型偏多、不追高", "v"),
],
}

LATEST_HL = {
"gooaye": ("EP721｜12/09 上傳｜qOGoAbKnPHY（無字幕、本地 ASR ⚠簡體＋專名走樣）", [
 "盤面定位：「市場還是繼續在一個戰場整理的階段」；主流 AI 股「都處在一個軟條（弱調）⚠，還會持續一陣子」；Fed「沒有意外的話，大家認為會升息」，明年若持續升「就可能是非常恐怖的事」⚠。",
 "AI 為真但克制：「我們相信 AI 是真的，我們也相信訂單是真的」；錯配／delay 才有甜甜價，但「這個膽子也不會太大」。",
 "供應鏈調查風險（本集主軸）：美國對黃（黃仁勳）⚠ 調查下，對台 ODM／OEM「一定會有相當程度的影響」；若暫停出貨，AI 是 working capital 很大的行業、「有一些小 neocloud 會有爆炸風險」⚠；廣達現金流好「說不定會脫穎而出」⚠。",
 "部位：手上仍持有部分 AI hardware「雖然是它占比不高，那也就是被套到」；「不習慣去攤（加碼）被套到的東西」，寧願等回穩確認再買，否則「灌溉雜草、砍鮮花」；轉向不受調查影響題材（衛星、資安 ⚠原文走樣）或民間消費（Costco、Apple）。",
 "選股方向：恐慌市場錢會選「接下来的一两个 Q 就会开成绩的」公司；Burry 空 non-AI 高漲股「是一個還蠻不錯的決定」。"]),
"s178": ("12/07 字幕版｜iYavhubwHf0＝個人最新單集（12/08 panel 字幕全文無哲哲發言；12/09–12/11 三集皆福利社多人場、哲哲未出現＝立場停在 12/07 版）", [
 "暴跌日主軸：「跌了 2077 點／38886 點／台股整組壞掉了」，但立場沒翻空——「我還是認為明年是 6 萬」「等 6 萬點你會謝謝我」。",
 "「真正崩盤是真的跌到 3 萬點、但我覺得不到 1%」；口號「台股五萬點 台積三千元」片尾講兩次。",
 "雞排勝率自報「不到 10%」＝他自己承認年底 5 萬機率很低；結算日第四次外移（11/30→1/22→12 月 47,000→1–2 月）。",
 "非農結算：12/04「至少高於 15 萬」預告 ❌ 被否定；「12 月升息機率 100%」未收回（與昆仁 46% 矛盾）。",
 "個股：環球晶重申 888；國巨「很慘」但「可以買」（無新價位 ⚠）；欣興收 710＝正好是他的演算法線（他今天沒講）。"]),
"daren888": ("12/11 盤後｜O1gbCe3T-ks（12/11 盤前 rValB5JnKZI、12/10 盤前 _cD3PGxTIDo、12/10 盤後 XM759-MZvW8 同輪；官方字幕）", [
  "Nscale（輝達投資的 neocloud）因融資問題暫停西維吉尼亞州資料中心建設；馬斯克「AI 債務危機 already here」。他的判讀：「工程暫停、不是訂單取消」「財力沒有了，可是算力沒有消失、AI 需求也沒有消失」；AI 進入整併期、200 多家 neocloud 會被淘汰；Nscale 預計 2027 Q1 完成融資後加速施工 ⚠。",
  "台股 -2,065 點（量 5,762 億）：「融資已經快殺乾淨，現在殺的是主動式 ETF／投信——等他們殺到殺不下去、認錯回補，就是很好的低接機會」；「每一次的股市利空都是淬鍊出來的底部，越多利空底部越扎實」「我們準備要逢低找買點」。",
  "引張忠謀罕見專訪（哈佛商業評論 Podcast）：「AI 不是泡沫」將長期存在、「目前的全球化已經死了」、半導體加速區域化；亞利桑那廠成本約為台灣廠 2 倍（較 3 年前縮小）；不認同矽盾論。",
  "出口管制傳言（輝達點名特定台廠但沒說是誰）：「這個聽聽就好，不要聽他們亂講」；技嘉 12/10 晚公告澄清「不是我」；「就像前一陣子我說 2357 的華碩就真的不是他的」；台積電／聯發科／台達電「想買的眼睛閉起來、放 3 個月」。",
  "紀律：「不要 all in、不要開槓桿、保留現金」；打底第二隻腳、可能第三隻腳；「V 轉難」他已講 19 次（11/10 起 LINE 紀錄）；520 翻倍計畫（一檔 20%、五檔翻倍）為目前操作主軸。"]),
}

SNAPSHOT = [
 ("12/02", "w：台積電變貴＋15–20% cash", "v：加碼階梯（禮物句式）", "v：季線以下可以買"),
 ("12/04", "n：市場本質改變（EP720 12/05）", "w：非農 >15 萬＋報復反彈預告", "w：Fed 恐升息（70%／53% ⚠）"),
 ("12/07", "—（當日無新集）", "v：暴跌不翻空、照喊 6 萬", "w：真利空＋尊重賣壓＋準備逢低買"),
 ("12/09", "n：EP721 戰場整理、不攤平套牢股", "—（無個人新集；12/08 panel 無哲哲發言）", "w→v：假利空釐清＋「季線以下閉眼買」"),
 ("12/10", "—（無新集）", "—（福利社多人場、哲哲未出現）", "w：10-Q 壓線「罰錢了事」＋「V 轉不可能」第二隻腳；台積電營收合乎預期；首提 520 計畫"),
 ("12/11", "—（無新集）", "—（福利社多人場、哲哲未出現）", "v：Nscale 停工「訂單未取消」＋「越多利空底部越扎實」、準備逢低找買點"),
]

TAG = {"v": ("偏多", "t-h"), "w": ("偏慎", "t-p2"), "n": ("中立", "t-n"), "x": ("被否定", "t-p3")}

def tag(t):
    lab, cls = TAG[t]
    return f'<span class="tag {cls}">{lab}</span>'

def timeline_rows(key):
    out = []
    for d, src, t, txt in TIMELINE[key]:
        out.append(f'<tr><td>{d}</td><td style="text-align:left">{tag(t)}<br><span class="small">{src}</span></td><td style="text-align:left">{txt}</td></tr>')
    return "".join(out)

def levels_rows(key):
    out = []
    for name, pos, note, t in LEVELS[key]:
        out.append(f'<tr><td>{name}</td><td style="text-align:left">{pos}</td><td style="text-align:left">{note}</td></tr>')
    return "".join(out)

def hl_block(key):
    title, bullets = LATEST_HL[key]
    lis = "".join(f"<li>{b}</li>" for b in bullets)
    return f'<h3 style="margin-top:0">{title}</h3><ul>{lis}</ul>'

def snap_rows():
    out = []
    for d, a, b, c in SNAPSHOT:
        out.append(f'<tr><td>{d}</td><td style="text-align:left">{a}</td><td style="text-align:left">{b}</td><td style="text-align:left">{c}</td></tr>')
    return "".join(out)

GENDATE = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
HOST = os.environ.get("QUANT_HOST") or open(os.path.join(ROOT, "scripts", "host_label.txt"), encoding="utf-8").read().strip() or os.environ.get("COMPUTERNAME", "?")

html = r"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>老師立場追蹤｜股癌・哲哲・昆仁 × 粉絲情緒 × 台股位置</title>
<style>
:root{--bg:#12161d;--card:#1b2230;--card2:#202939;--ink:#e8eaed;--muted:#9aa4b2;--accent:#5aa9ff;--up:#f2705f;--down:#3fbf85;--warn:#e6b055;--rule:#2a3446}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif;line-height:1.65}
.wrap{max-width:1100px;margin:0 auto;padding:24px 16px 60px}
h1{font-size:26px;margin:8px 0 4px}
h2{font-size:19px;margin:34px 0 10px;border-left:4px solid var(--accent);padding-left:10px}
h3{font-size:15px;margin:16px 0 6px}
.sub{color:var(--muted);font-size:13px}
.card{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:16px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px}
.kpi{background:var(--card2);border-radius:10px;padding:10px 12px}
.kpi .v{font-size:20px;font-weight:700}
.kpi .l{font-size:12px;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{padding:7px 9px;border-bottom:1px solid var(--rule);text-align:right;vertical-align:top}
th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:600;background:var(--card2)}
tr:hover td{background:rgba(90,169,255,.05)}
.tag{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600}
.t-p3{background:#3a1d24;color:#ff8f7d}.t-p2{background:#3a2c1d;color:#e6b055}.t-p1{background:#1d2c3a;color:#5aa9ff}
.t-n{background:#232b3a;color:#9aa4b2}.t-h{background:#1d3a2c;color:#3fbf85}.t-r{background:#2a2233;color:#c792ea}
.up{color:var(--up)}.down{color:var(--down)}.warn{color:var(--warn)}.acc{color:var(--accent)}
.note{color:var(--muted);font-size:12.5px}
.small{font-size:12px;color:var(--muted)}
a{color:var(--accent)}
code{background:var(--card2);padding:1px 5px;border-radius:4px;font-size:12.5px}
ul{margin:6px 0;padding-left:20px}
li{margin:4px 0}
.sitenav{background:#0d1117;border-bottom:1px solid var(--rule)}.sn-in{max-width:1100px;margin:0 auto;padding:8px 16px;display:flex;gap:18px}.sitenav a{color:var(--muted);text-decoration:none;font-size:14px;font-weight:600}.sitenav a:hover{color:var(--ink)}.sitenav a.cur{color:var(--accent);border-bottom:2px solid var(--accent)}
.panwrap{overflow-x:auto;cursor:grab;border:1px solid var(--rule);border-radius:8px;background:var(--card2);padding:6px}
.panwrap:active{cursor:grabbing}
.panwrap::-webkit-scrollbar{height:8px}
.panwrap::-webkit-scrollbar-thumb{background:#3a4658;border-radius:4px}
</style>
</head>
<body>
<nav class="sitenav"><div class="sn-in"><a href="https://horace1171.github.io/panic-index/">恐慌指數</a><a href="https://horace1171.github.io/panic-index/ptt.html">PTT情緒</a><a href="https://horace1171.github.io/quant-alloc/">量化配置</a><a href="https://horace1171.github.io/quant-alloc/teachers.html">老師立場</a><a class="cur" href="https://horace1171.github.io/quant-alloc/analysts.html">立場研究版</a></div></nav>
<div class="wrap">

<h1>老師立場追蹤｜股癌・哲哲・昆仁 × 粉絲留言情緒 × 台股位置</h1>
<div class="sub">立場研究版｜與家用機 <a href="https://horace1171.github.io/quant-alloc/teachers.html">teachers.html</a> 並存：三頻道明細見該頁，本頁偏研究視角（共識卡／漂移快照／數值牆／跨圖／外站建議）｜最近 30 天（__W0__–__W1__）｜產生：__GENDATE__（__HOST__）｜⚠＝未核／ASR 破碎</div>

<div class="card">
<h3 style="margin-top:0">方法論（先讀）</h3>
<ul class="small">
<li><b>立場來源</b>：三頻道影片逐字稿／官方字幕（本地 ASR 之簡體破碎處一律標 ⚠ASR）；每條標日期＋集數出處。</li>
<li><b>情緒來源</b>：panic-index 站三頻道 YouTube 留言 AI 盲測（每日 06:00／18:00 更新）；情緒 as-of＝__SENSEASOF__。</li>
<li><b>位置來源</b>：Yahoo 日線（0050 至 __D0050__；加權至 __TWID__）；均線為收盘簡單平均。</li>
<li><b>判讀慣例</b>：n&lt;30 的百分比標誤差（±10–15pp）、不引用為結論；「他唸的消息」與「可核對事實」分層標；立場標籤＝偏多／偏慎／中立／被否定，是摘要、不是預測。</li>
</ul>
</div>

<h2>① 現在的位置（位置數值牆）</h2>
__KPIWALL__
<div class="note" style="margin-top:8px">__NOTE1__</div>

<h2>② 三老師共識卡（12/07–12/11 快照）</h2>
<div class="card">
<table>
<tr><th>老師</th><th>大盤立場</th><th>部位動作</th><th>可結算條件</th><th>30 天成績單</th></tr>
<tr><td><b>哲哲</b></td><td style="text-align:left">照樣喊多：「明年 6 萬」「台股五萬點 台積三千元」；暴跌日不翻空</td><td style="text-align:left">0050「100 以下一直加碼」（現已 100 以下）</td><td style="text-align:left">5 萬點需 +29.4%；他自己報勝率「不到 10%」</td><td style="text-align:left">✅ 11/30 四萬、❌ 11/26 明天四萬、❌ 12/04 非農、❌ 12/04 報復反彈</td></tr>
<tr><td><b>昆仁</b></td><td style="text-align:left">紀律型偏多：「逢低撿鑽石」＋「準備要逢低找買點」；不要 all in、不要開槓桿、保留現金</td><td style="text-align:left">燈號 SOP：紅燈反彈換股／黃燈去槓桿續抱（預留現金）／綠燈獲利續抱；「520 計畫」活化套牢庫存</td><td style="text-align:left">輝達 10-Q 壓線繳交 ✓；底部反轉 4 指標（Fed／輝達季報／台積營收／CPI）全落地→「第二隻腳、可能第三隻腳」</td><td style="text-align:left">定性翻轉一次（輝達遲報假→真利空）；「V 轉難」19 次自我結算（11/10 起 LINE）</td></tr>
<tr><td><b>股癌</b></td><td style="text-align:left">不表方向、表紀律：「看不懂就進入保守狀態」；市場「本質上的改變」</td><td style="text-align:left">留 15–20% 現金（最低八成以上）</td><td style="text-align:left">無價位條件；考卷＝反彈碰季線的表現</td><td style="text-align:left">台積電「便宜→變貴」自我推翻一次；連續兩集同一組現金數字</td></tr>
</table>
<div class="note" style="margin-top:8px">合成：<b>沒有共識的多頭</b>。哲哲用口號撐多、昆仁用條件做多、股癌用現金防守——三人對「現在該不買」給出三種答案，這頁的立場矩陣就是看這三種答案怎麼隨日期漂移。</div>
</div>

<h2>③ 立場漂移快照（日期 × 老師）</h2>
<div class="card">
<table>
<tr><th>日期</th><th>股癌</th><th>哲哲</th><th>昆仁</th></tr>
__SNAP__
</table>
<div class="note" style="margin-top:6px">標籤含意：<span class="tag t-h">偏多</span> 看多／加碼句式・<span class="tag t-p2">偏慎</span> 保守／提醒賣壓・<span class="tag t-n">中立</span> 框架性論述・<span class="tag t-p3">被否定</span> 可結算且錯。</div>
</div>

__CHANNELS__

<h2>⑤ 粉丝情绪 × 加權（30 天，跨頻道對照）</h2>
<div class="card">
__TWII_FEAR__
<div class="note" style="margin-top:6px">紅＝加權收盘（左軸）；紫虛線＝三頻道「恐慌」留言數合計（右軸）。11/20–11/27 加權崩落段恐慌數暴增（11/23 事件日 tot 2,377）；12/07 第二根黑K 恐慌數回升但遠低於 11 月 peak。各頻道拆分堆疊柱見上方各頻道卡。</div>
</div>

<div class="note">__TWIINOTE__</div>

<h2>⑥ 外站研究：這頁與姊妹頁可以怎麼改（2026-12-09 調研）</h2>
<div class="card"><ul class="small">
<li><b>已移植到本頁</b>：位置數值牆＋as-of（finviz）；立場變動 log（stockanalysis 的 analyst log）；方法論上移頁首（AAII）；情緒×加權對照圖（Investors Intelligence 標配）。</li>
<li><b>可以再加</b>：恐慌溫度圖加歷史均值線＋1 年高低標註（AAII）；「極端＝反向訊號」解讀框（AAII；本站全史掃描：高恐慌三分位後 60 日 +15.0% vs 低恐慌 +9.4%）；量化配置規則表加「目前觸發層」高亮欄。</li>
<li><b>不建議移植（無後端限制）</b>：即時報價、登入個人化、警報推播；改用「每次更新附 JSON 快照＋頁面標快照日期」。</li>
<li><b>來源</b>：finviz／stockanalysis.com／AAII／Yahoo Finance／Investors Intelligence 公開頁（2026-12-09）；Goodinfo／CMoney／TradingView 被擋或 JS 空殼＝缺口如實標。</li>
</ul></div>

<div class="sub" style="margin-top:30px">v1｜立場策展來自 Workspace 股票相關 三立場檔（每日覆寫更新）；情緒資料同源 panic-index 站；本頁由 __HOST__ 於 __GENDATE__ 產生（<code>python scripts\build_analysts.py</code>）｜內容為研究展示，不是投資建議。</div>
</div>
<script>
document.querySelectorAll(".panwrap").forEach(function(w){
  var down=false,sx=0,sl=0;
  w.addEventListener("pointerdown",function(e){down=true;sx=e.clientX;sl=w.scrollLeft;w.setPointerCapture(e.pointerId);});
  w.addEventListener("pointermove",function(e){if(down)w.scrollLeft=sl-(e.clientX-sx);});
  w.addEventListener("pointerup",function(){down=false;});
  w.addEventListener("pointercancel",function(){down=false;});
  w.scrollLeft=w.scrollWidth;
});
</script>
</body>
</html>
"""

# ---- per-channel sections ----
SENT_NOTE = {
"gooaye": "股癌頻道留言量極小且非日更（30 日內僅 11 天有資料、每日 n 5–67）→ 情緒只看事件日（11/23 恐慌佔比 29.9%、12/07 再看多又看空各半）；n&lt;30 的百分比不引用為結論。",
"s178": "哲哲粉絲情緒＝他敘事的鏡子：他喊多日（11/30、12/01、12/03）看多佔比 72–79% 同步走高；12/07 暴跌日留言放大到 144 則；12/08 起留言量骤降到個位數～23（n 小、比例僅供參考不引用為結論）。",
"daren888": "昆仁粉絲「焦慮＞恐慌」（多日焦慮 30–43%、恐慌多在 7% 以下）＝會員週報型受眾：怕套牢但不絕望；提問佔比＝求指南針。",
}
LEGEND = "".join(
    f'<span style="white-space:nowrap"><span style="display:inline-block;width:10px;height:10px;background:{c};border-radius:2px;margin-right:5px;vertical-align:-1px"></span>{seg}</span>'
    for seg, c in SEGC)

# ---- 動態數據牆（全部由最新資料計算，不寫死）----
def _md(d): return f"{d[4:6]}/{d[6:]}"
TWID = _md(TWII["d"])
_sof = f"{LATEST['d'][:4]}-{LATEST['d'][4:6]}-{LATEST['d'][6:]}"
_dd, _vx, _temp = TWII["dd60"], LATEST["vix"], LATEST["temp"]
if _dd <= -20 or (_dd <= -12 and _vx >= 30): _tier = "P3"
elif _dd <= -15: _tier = "P2"
elif _dd <= -10: _tier = "P1"
else: _tier = "—"
_TCLS = {"P3": "t-p3", "P2": "t-p2", "P1": "t-p1", "—": "t-n"}
_r = p0050["last"] < p0050["ma200"]
_p0ma = (p0050["last"] / p0050["ma200"] - 1) * 100
_tdown = {"P3": "P2", "P2": "P1", "P1": "—", "—": "—"}
_exec = _tdown[_tier] if _temp < 80 else _tier
_gate = "閘門達標（≥10%）" if LATEST.get("gate") else "閘門未達標"
_tagcls = "up" if TWII["chg"] >= 0 else "down"
KPIWALL = (
    '<div class="grid">'
    f'<div class="kpi"><div class="l">加權收盘 {TWID}</div><div class="v">{TWII["last"]:,.0f}</div><div class="l {_tagcls}">{TWII["chg"]:+.2f}%</div></div>'
    f'<div class="kpi"><div class="l">距 60 日高點</div><div class="v warn">{_dd:.1f}%</div><div class="l">{_gate}；0050 {p0050["dd60"]:.1f}%</div></div>'
    f'<div class="kpi"><div class="l">0050 vs 200日均線</div><div class="v {"down" if _p0ma < 0 else "up"}">{_p0ma:+.1f}%</div><div class="l">{p0050["last"]:.1f} vs {p0050["ma200"]:.2f}' + ('＝R 層條件成立' if _r else '') + '</div></div>'
    f'<div class="kpi"><div class="l">VIX（百分位）</div><div class="v">{_vx:.2f}（{LATEST["vixp"]:.0f}）</div><div class="l">as-of {_sof}</div></div>'
    f'<div class="kpi"><div class="l">恐慌溫度</div><div class="v">{_temp}</div><div class="l">' + ('＜80＝情緒未確認' if _temp < 80 else '≥80＝情緒確認') + '</div></div>'
    f'<div class="kpi"><div class="l">價格規則分層</div><div class="v"><span class="tag {_TCLS[_tier]}">{_tier}</span>' + (' <span class="tag t-r">R</span>' if _r else '') + '</div><div class="l">優先序 ' + (f'{_tier}＞R' if _r else _tier) + ('；情緒未確認→照規則降一層＝' if _temp < 80 else '；情緒確認＝') + f'<b>{_exec} 執行</b></div></div>'
    '</div>')
if _temp < 80:
    NOTE1 = (f'「價格已到 {_tier}、情緒只有 {_temp}」＝這頁最重要的矛盾點：恐慌加碼規則的雙重確認沒過，'
             f'所以照量化配置頁的規則是「降一層、保守執行」（{_exec} 執行）。完整規則見 <a href="https://horace1171.github.io/quant-alloc/">量化配置頁</a>。')
else:
    NOTE1 = (f'價格 {_tier} 與情緒 {_temp}（≥80）雙確認通過＝照 {_tier} 正常執行。'
             f'完整規則見 <a href="https://horace1171.github.io/quant-alloc/">量化配置頁</a>。')
TWIINOTE = (f'加權 {TWII["last"]:,.0f}（{TWID}）：MA20 {TWII["ma20"]:,.0f}（{(TWII["last"]/TWII["ma20"]-1)*100:+.1f}%）、'
            f'MA60 {TWII["ma60"]:,.0f}（{(TWII["last"]/TWII["ma60"]-1)*100:+.1f}%）、60 日高 {TWII["hi60"]:,.0f}。'
            f'各老師「他的線 vs 現價」見上方各頻道卡第 4 欄；「條件成立」＝老師自己給的線與收盤的對照，不是建議。')

sec = []
for k in ORDER:
    sec.append(f"""
<h2 style="margin-top:40px">④ 頻道：{CH_NAMES[k]}</h2>
<div class="card"><h3 style="margin-top:0">1｜最新節目重點</h3>{hl_block(k)}</div>
<div class="card"><h3 style="margin-top:0">2｜最近 30 天立場追蹤（變動 log）</h3>
<table><tr><th>日期</th><th>立場／出處</th><th>內容</th></tr>{timeline_rows(k)}</table>
<div class="note" style="margin-top:6px">完整舊輪次＝立場追蹤歸檔檔（本機）；本表只留 30 天內可追溯的變動。</div></div>
<div class="card"><h3 style="margin-top:0">3｜粉丝情緒變化分析</h3>
<div class="small" style="margin:6px 0">{CH_NAMES[k]} 留言情緒佔比（最近 90 個有留言日）｜按住圖表左右拖曳看其他天（預設停在最新）；滑鼠移到柱上看當天總數與佔比。</div>
{stacked_svg(k)}
<div style="display:flex;gap:14px;flex-wrap:wrap;margin-top:8px" class="small">{LEGEND}</div>
<div class="small" style="margin-top:6px">{SENT_NOTE[k]}</div></div>
<div class="card"><h3 style="margin-top:0">4｜對應台股位置（他的線 vs {TWID} 收盤）</h3>
<table><tr><th>主題</th><th>他的條件</th><th>{TWID} 對照</th></tr>{levels_rows(k)}</table></div>
""")
channels_html = "".join(sec)

levels_html = "".join(f"""
<div class="card"><h3 style="margin-top:0">{CH_NAMES[k]}</h3>
<table><tr><th>主題</th><th>他的條件</th><th>{TWID} 對照</th></tr>{levels_rows(k)}</table></div>""" for k in ORDER)

rep = {
 "__GENDATE__": GENDATE, "__HOST__": HOST,
 "__SENSEASOF__": _sof,
 "__D0050__": d0050,
 "__KPIWALL__": KPIWALL, "__NOTE1__": NOTE1, "__TWIINOTE__": TWIINOTE,
 "__W0__": _md(days[0]), "__W1__": _md(days[-1]), "__TWID__": TWID,
 "__SNAP__": snap_rows(),
 "__TWII_FEAR__": twii_fear_svg(),
 "__CHANNELS__": channels_html,
}
for key, val in rep.items():
    html = html.replace(key, val)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("written", OUT, len(html), "bytes")