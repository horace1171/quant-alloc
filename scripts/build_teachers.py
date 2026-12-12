# -*- coding: utf-8 -*-
r"""建「老師立場與粉絲情緒追蹤」網頁（teachers.html）。
資料來源：
- data\twii.json                ＝ ^TWII 日線（export_teacher_data.py 抓）
- data\comments_sentiment.json  ＝ panic-index 三頻道留言 AI 判讀計數（近 45 天切片）
- 腳本內的事件內容＝彙整自 股票相關\\ 三份立場追蹤檔（股癌到 EP722 12/12、哲哲到 12/08、
  陳昆仁到 12/11 盤後；2026-12-12 版本）。往後更新：先更新立場檔，再改本腳本內容。
用法：python scripts\build_teachers.py
"""
import json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "teachers.html")
DATA = os.path.join(ROOT, "data")

with open(os.path.join(DATA, "twii.json"), encoding="utf-8") as f:
    TW = json.load(f)
with open(os.path.join(DATA, "comments_sentiment.json"), encoding="utf-8") as f:
    CS = json.load(f)

# ---------- 大盤指標 ----------
closes = [r["c"] for r in TW]
dates = [r["d"] for r in TW]
last, last_d = closes[-1], dates[-1]
def chg(n):
    return (closes[-1] / closes[-1 - n] - 1) * 100 if len(closes) > n else None
win = closes[-250:] if len(closes) >= 250 else closes
hi52 = max(win)
hi52_i = len(closes) - 1 - win[::-1].index(hi52)
hi52_d = dates[hi52_i]
hi60 = max(closes[-60:])
ma60 = sum(closes[-60:]) / 60
ma240 = sum(closes[-240:]) / 240 if len(closes) >= 240 else None
bear = hi52 * 0.8
off_high = (last / hi60 - 1) * 100
off_high52 = (last / hi52 - 1) * 100

# ---------- 情緒統計（近 30 天） ----------
def d2date(s):
    return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))
today = d2date(last_d.replace("-", ""))
cutoff30 = today - datetime.timedelta(days=30)
cutoff15 = today - datetime.timedelta(days=15)

CH_NAME = {"s178": "哲哲", "gooaye": "股癌", "daren888": "陳昆仁"}

def sentiment_series(ch):
    rows = []
    for dstr, day in sorted(CS["by_day"].items()):
        dt = d2date(dstr)
        v = day.get(ch)
        if not v or v.get("tot", 0) <= 0 or dt < cutoff30:
            continue
        tot = v["tot"]
        neg = v.get("看空", 0) + v.get("恐慌", 0)
        rows.append({
            "d": dt, "tot": tot,
            "net": (v.get("看多", 0) - v.get("看空", 0)) / tot * 100,
            "negshare": neg / tot * 100,
            "bull": v.get("看多", 0), "bear": v.get("看空", 0),
        })
    return rows

def half_split(rows):
    h1 = [r for r in rows if r["d"] < cutoff15]
    h2 = [r for r in rows if r["d"] >= cutoff15]
    def avg(x):
        return sum(r["net"] for r in x) / len(x) if x else None
    return avg(h1), avg(h2), len(h1), len(h2)

# ---------- SVG  helpers ----------
def twii_chart(n=45):
    seg = TW[-n:]
    vals = [r["c"] for r in seg]
    W, H, PL, PR, PT, PB = 1060, 300, 60, 20, 16, 30
    vmin = min(vals + [x for x in (ma240, bear) if x and min(vals) * 0.97 < x < max(vals) * 1.03])
    vmax = max(vals + [x for x in (ma240, bear) if x and min(vals) * 0.97 < x < max(vals) * 1.03])
    pad = (vmax - vmin) * 0.08
    vmin, vmax = vmin - pad, vmax + pad
    X = lambda i: PL + (W - PL - PR) * i / max(len(seg) - 1, 1)
    Y = lambda v: PT + (H - PT - PB) * (1 - (v - vmin) / (vmax - vmin))
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
    parts = [f'<polyline points="{pts}" fill="none" stroke="#5aa9ff" stroke-width="2.5"/>']
    for lv, c, lab in [(ma240, "#e6b055", f"年線 MA240 {ma240:,.0f}"),
                       (bear, "#c792ea", f"空頭線 {bear:,.0f}")]:
        if lv and vmin < lv < vmax:
            parts.append(f'<line x1="{PL}" y1="{Y(lv):.1f}" x2="{W-PR}" y2="{Y(lv):.1f}" stroke="{c}" stroke-width="1.5" stroke-dasharray="6 4"/>')
            parts.append(f'<text x="{W-PR-4}" y="{Y(lv)-6:.1f}" fill="{c}" font-size="12" text-anchor="end">{lab}</text>')
    parts.append(f'<text x="{PL}" y="{H-8}" fill="#9aa4b2" font-size="11">{seg[0]["d"]}</text>')
    parts.append(f'<text x="{W-PR}" y="{H-8}" fill="#9aa4b2" font-size="11" text-anchor="end">{seg[-1]["d"]}（收 {last:,.0f}）</text>')
    parts.append(f'<text x="{PL-8}" y="{PT+10}" fill="#9aa4b2" font-size="11" text-anchor="end">{vmax:,.0f}</text>')
    parts.append(f'<text x="{PL-8}" y="{H-PB}" fill="#9aa4b2" font-size="11" text-anchor="end">{vmin:,.0f}</text>')
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{"".join(parts)}</svg>'

def sentiment_chart(rows):
    """左軸＝每日留言數（長條），右軸＝淨情緒 net%（折線）；頂部加圖例與軸註解。"""
    if not rows:
        return '<div class="note">這 30 天沒有留言資料。</div>'
    W, H, PL, PR, PT, PB = 1060, 300, 56, 104, 46, 34
    maxtot = max(r["tot"] for r in rows)
    n = len(rows)
    bw = (W - PL - PR) / n * 0.62
    X = lambda i: PL + (W - PL - PR) * (i + 0.5) / n
    Yb = lambda v: PT + (H - PT - PB) * (1 - v / maxtot)
    Yn = lambda v: PT + (H - PT - PB) * (1 - (v + 100) / 200)
    parts = []
    # 頂部圖例：柱狀（依當天情緒方向上色）＋折線（淨情緒）
    parts.append(f'<rect x="{PL}" y="9" width="16" height="11" fill="#a34a3f" rx="2"/>')
    parts.append(f'<text x="{PL+22}" y="19" fill="#e8eaed" font-size="12">柱狀＝當日留言數（左軸 0～{maxtot} 則）：<tspan fill="#f2705f" font-weight="700">紅柱＝當天偏多</tspan>、<tspan fill="#3fbf85" font-weight="700">綠柱＝當天偏空</tspan>、藍＝持平</text>')
    parts.append(f'<line x1="{PL}" y1="33.5" x2="{PL+30}" y2="33.5" stroke="#e0a33c" stroke-width="2.5"/>')
    parts.append(f'<circle cx="{PL+15}" cy="33.5" r="3" fill="#e0a33c"/>')
    parts.append(f'<text x="{PL+38}" y="38" fill="#e8eaed" font-size="12">折線＝淨情緒%（右軸）＝(<tspan fill="#f2705f" font-weight="700">看多</tspan>−<tspan fill="#3fbf85" font-weight="700">看空</tspan>)／當日留言數×100</text>')
    # 0 軸
    parts.append(f'<line x1="{PL}" y1="{Yn(0):.1f}" x2="{W-PR}" y2="{Yn(0):.1f}" stroke="#3a4658" stroke-width="1"/>')
    # 右軸：看多／看空大字級方向標籤
    parts.append(f'<text x="{W-PR+8}" y="{Yn(100)+5:.1f}" fill="#f2705f" font-size="16" font-weight="700">看多 +100</text>')
    parts.append(f'<text x="{W-PR+8}" y="{Yn(0)+4:.1f}" fill="#9aa4b2" font-size="11">持平 0</text>')
    parts.append(f'<text x="{W-PR+8}" y="{Yn(-100)+5:.1f}" fill="#3fbf85" font-size="16" font-weight="700">看空 −100</text>')
    parts.append(f'<text x="{PL-8}" y="{PT+2}" fill="#9aa4b2" font-size="10" text-anchor="end">留言數</text>')
    for i, r in enumerate(rows):
        bar_c = "#a34a3f" if r["net"] > 5 else ("#2e6b52" if r["net"] < -5 else "#2d4a73")
        parts.append(f'<rect x="{X(i)-bw/2:.1f}" y="{Yb(r["tot"]):.1f}" width="{bw:.1f}" height="{max(H-PB-Yb(r["tot"]),1):.1f}" fill="{bar_c}" rx="1"/>')
    pts = " ".join(f"{X(i):.1f},{Yn(r['net']):.1f}" for i, r in enumerate(rows))
    parts.append(f'<polyline points="{pts}" fill="none" stroke="#e0a33c" stroke-width="2"/>')
    for i, r in enumerate(rows):
        parts.append(f'<circle cx="{X(i):.1f}" cy="{Yn(r["net"]):.1f}" r="2.5" fill="#e0a33c"/>')
    parts.append(f'<text x="{PL}" y="{H-10}" fill="#9aa4b2" font-size="11">{rows[0]["d"]:%m/%d}</text>')
    parts.append(f'<text x="{W-PR}" y="{H-10}" fill="#9aa4b2" font-size="11" text-anchor="end">{rows[-1]["d"]:%m/%d}</text>')
    parts.append(f'<text x="{PL-8}" y="{PT+14}" fill="#9aa4b2" font-size="10" text-anchor="end">{maxtot}</text>')
    parts.append(f'<text x="{PL-8}" y="{H-PB}" fill="#9aa4b2" font-size="10" text-anchor="end">0</text>')
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{"".join(parts)}</svg>'

# ---------- Q 版牛與熊（用戶自己判看多／看空） ----------
BULL_SVG = """<svg viewBox="0 0 120 120" class="mascot" aria-label="Q版牛">
<path d="M33 45 Q13 36 20 13 Q40 20 45 37 Z" fill="#f6c66b"/>
<path d="M87 45 Q107 36 100 13 Q80 20 75 37 Z" fill="#f6c66b"/>
<ellipse cx="60" cy="67" rx="36" ry="32" fill="#e8574a"/>
<ellipse cx="25" cy="56" rx="8" ry="6" fill="#c74438"/>
<ellipse cx="95" cy="56" rx="8" ry="6" fill="#c74438"/>
<circle cx="48" cy="61" r="4.2" fill="#1b2230"/><circle cx="49.6" cy="59.4" r="1.5" fill="#fff"/>
<circle cx="72" cy="61" r="4.2" fill="#1b2230"/><circle cx="73.6" cy="59.4" r="1.5" fill="#fff"/>
<ellipse cx="60" cy="81" rx="16" ry="11" fill="#f8b0a4"/>
<ellipse cx="54" cy="81" rx="2.6" ry="3.6" fill="#7a2d24"/>
<ellipse cx="66" cy="81" rx="2.6" ry="3.6" fill="#7a2d24"/>
<circle cx="60" cy="92" r="6" fill="none" stroke="#f6c66b" stroke-width="2.6"/>
<ellipse cx="38" cy="75" rx="5" ry="3" fill="#f8b0a4" opacity=".75"/>
<ellipse cx="82" cy="75" rx="5" ry="3" fill="#f8b0a4" opacity=".75"/>
</svg>"""

BEAR_SVG = """<svg viewBox="0 0 120 120" class="mascot" aria-label="Q版熊">
<circle cx="36" cy="28" r="13" fill="#2fa06a"/><circle cx="36" cy="28" r="6.5" fill="#7fd6ae"/>
<circle cx="84" cy="28" r="13" fill="#2fa06a"/><circle cx="84" cy="28" r="6.5" fill="#7fd6ae"/>
<ellipse cx="60" cy="67" rx="36" ry="32" fill="#2fa06a"/>
<circle cx="48" cy="61" r="4.2" fill="#12251b"/><circle cx="49.6" cy="59.4" r="1.5" fill="#fff"/>
<circle cx="72" cy="61" r="4.2" fill="#12251b"/><circle cx="73.6" cy="59.4" r="1.5" fill="#fff"/>
<ellipse cx="60" cy="79" rx="14" ry="10" fill="#a7e3c6"/>
<ellipse cx="60" cy="74.5" rx="5" ry="3.6" fill="#123f2c"/>
<path d="M53 82 Q60 88 67 82" stroke="#123f2c" stroke-width="2.2" fill="none" stroke-linecap="round"/>
<ellipse cx="38" cy="75" rx="5" ry="3" fill="#7fd6ae" opacity=".8"/>
<ellipse cx="82" cy="75" rx="5" ry="3" fill="#7fd6ae" opacity=".8"/>
</svg>"""

def judge_widget(key):
    return f"""
 <div style="margin-top:14px;border-top:1px dashed var(--rule);padding-top:12px">
  <h3 style="margin:0 0 4px">牛熊裁判｜這個由你判</h3>
  <div class="sub">上面的數據只供參考；看多還是看空，你自己按——選完會記在瀏覽器裡（localStorage，不上傳）。</div>
  <div style="display:flex;gap:14px;margin-top:10px;flex-wrap:wrap">
   <button class="jbtn" id="judge-btn-{key}-bull" onclick="judgePick('{key}','bull')">{BULL_SVG}<span>我判：牛（看多）</span></button>
   <button class="jbtn" id="judge-btn-{key}-bear" onclick="judgePick('{key}','bear')">{BEAR_SVG}<span>我判：熊（看空）</span></button>
  </div>
  <div class="note" id="judge-out-{key}" style="margin-top:10px">還沒選。</div>
 </div>"""

# ---------- 內容（彙整自三份立場檔，2026-12-12 EP722 版本） ----------
T_GOO = {
    "key": "gooaye", "name": "股癌", "handle": "gooaye",
    "asof": "EP722（12/12）",
    "ep": "EP722（2026-12-12，無官方字幕→本地 ASR ⚠）＋EP721／EP720 主軸",
    "tone": "供應鏈視角（長料／短料、漲價故事、bottleneck）＋信用風險盯哨；不喊指數點位、只給解讀節點（季線警報線、有沒有破 7 月低點）。EP705 起無官方字幕→本地 ASR，引文一律 ⚠（單路）。",
    "latest": [
        ("明說「未來一段時間應該都還是會持續站在多方」、這波不上那麼多空單", "「如果我們真的是在 Singularity 裡面……在這裡面爆仓是非常好笑的一件事情」⚠；「現在做多像額外送你一個 option、權利金＝扛波動」「要的不是做空的幾十%、是往上的幾百倍」⚠；原規劃「摸季線再掉甚至破底→往 2022 規劃」但這波空單少放、恐慌來「做多的力量小一點、不要買太多」扛過去⚠。", ),
        ("大盤定性＝季線之下、反彈上不去，「先當空手（空方式）看待」", "已抱持「吃一些回檔」的心情；12/11（五）「完全閃不掉、只能硬吃」、自述回了十几%⚠；「現在的回檔只是小痛」——資產變大後每天震盪＝好幾年年薪，「心情維持好＝投資裡最重要的事」⚠。"),
        ("修正原因：AI 採購中記憶體占三成多、「記憶體引爆這一波」", "加上民主黨「資料中心大改革」宣稱——美國 GDP 成長一大部分是 AI、拿掉掉到 1% 以下近衰退邊緣⚠；他定性先前輝達風波「只是催化剂、不是主因」⚠。"),
        ("Nscale／Neo Cloud＝「不會先往悲觀方向看」", "引馬斯克貼文：高階算力不是 commodity、還在漲價（5,000 卡以下確實有降價）⚠；最大瓶頸＝permit／土地／電力＝「瓶頸中的瓶頸」、記憶體可能已變長料⚠；Neo Cloud 倒掉→巨头承接土地與採購→「中性、甚至對一些公司是利多」；但供應鏈是壞消息（獨立雷射廠少一家，Marvell–Lumentum 類比⚠）。"),
        ("NVIDIA 東南亞「只租不賣」＝後續觀察題", "在意＝算力掛哪個主體——掛本體「財務架構跟估值全部要重新做過」、應掛東南亞子公司；東南亞 up to 20% 算力、多數在美→影響有限但值得看；「為了政治存活，老黃這樣做很合理」⚠。"),
        ("CSP 砍單訊號：rack 數不變、部分零組件下修", "樂觀解＝先前囤料過度＋中國算力被卡死可接手餘料；「盤跌成這樣、某個程度上已反应」⚠；晶片／封裝／substrate 無大調整，零組件已跌到很便宜＝「不是超级大利空」；「我自己是在閃，但沒叫大家一定要閃」⚠。"),
        ("下週看 Fed 流動性表態有沒有被接住", "Fed 重啟短債買進⚠（ASR 破碎）＝類似國安基金護盤＝「莊家釋出的我要做多訊號」；「下週沒看到反攻會蠻可怕的」；Broadcom⚠ 財報好股價鳥樣→「這個盤基本面分析不一定帶來報酬」；他自述美股 7 月後沒創新高、「放推」⚠。"),
    ],
    "timeline": [
        ("11 月中下旬（EP715–718）", "Semi 視為反彈來做、「Semi 裡還是不少便宜好東西」；AI＝「小型中場休息」→目光移向 AMD／ASIC chain；老黃回任＝不確定性降低、屬 value add。", ""),
        ("11/25 前後", "回任後的漲停＋大跌「＝浮額與槓桿洗乾淨、信仰消失→通常可期待反彈」⚠；無新點位。", ""),
        ("12/02（EP719）", "台積電相對轉「貴」＝向來把台積電當「不是價值陷阱」的他第一次相對估值轉口径。", "anomaly"),
        ("12/02–12/05（EP719–720）", "「把預期報酬整個降下來」＋現金 15–20%「極度保守」＝本期最保守的自述；軟體股「渣男」警語＝第一次對本波最強主軸講這種等級的警語。", "anomaly"),
        ("12/09（EP721）", "無明確立場變化：本集以生活閒聊＋QA 為主、市場內容偏輕（留言側面觀察）；立場檔六條（現金 15–20%、台積電＝變貴、CAPEX／OPEX 座標、市場本質改變、ETF＝0050／VOO／全球配置、記憶體還是缺）皆未更新。無官方字幕→本地 ASR ⚠。", ""),
        ("12/12（EP722）", "從前幾集「極度保守」→明說「持續站在多方」、這波空單不上那麼多（「要的是往上幾百倍、不是做空幾十%」）＝方向口風轉折，但他同時說「不要買太多」＝部位管理、非加碼宣言⚠；大盤定性「季線之下、先當空手看待」；Nscale 不走悲觀解；CSP 零組件砍單訊號「我在閃」。無官方字幕→本地 ASR ⚠。", "anomaly"),
        ("大盤框架（期間不變）", "季線＝警報線：「反彈摸到季線附近立刻又軟掉＝這次可能真的就是要干大的」⚠；危險解除定義＝站上季線→橫行→再突破→幾天內沒掉下來。12/05 他自述指數「完全收復」⚠、季線測試尚未觸發。", ""),
        ("待驗證", "12 月 FOMC；「摸季線再軟掉」測試尚未觸發；檔內所有 ⚠＝單路 ASR 未回影片核對。", "pend"),
    ],
    "levels_note": "股癌不喊點位，他的「位置」是節點式的：",
    "levels": [
        ("季線（MA60）", f"{ma60:,.0f} 點", f"現在 {last:,.0f} 點、{('在季線下方 ' + format(abs(last/ma60-1)*100, '.1f') + '%') if last < ma60 else '在季線上方'}——他的「摸季線再軟掉」測試尚未觸發。"),
        ("危險解除定義", "站上季線→橫行→再突破→幾天內沒掉下來", "在那之前策略偏保守（他自己也說先求怎麼活過去）。"),
        ("7 月低點基準", "11 月低點沒破 7 月低點→延續機率相對高", "「技術面破底＝底還沒出現」；不在同一位置建立太多部位。"),
        ("他自己的部位", "現金 15–20% ⚠、最低持仓八成", "底線規則＝「就算现在是股灾」也這樣拿。"),
    ],
}

T_JJ = {
    "key": "s178", "name": "哲哲", "handle": "s178",
    "asof": "12/08 字幕版",
    "ep": "2026-12-08 字幕版【國安基金沒錢 擋不住了!】（12/09–12/11 皆「瘋狂股市福利社」多人場、無哲哲個人集）",
    "tone": "四人中唯一把台股個股當主戰場、直接給價位者：對折／半價法（52 週高對折、「X 元以下＝老天爺送的禮物」）；同時喊大盤目標＋口號（1121 多頭歸隊、「賣股票＝輸」）。短線預測落空多次→引用他的預測先看結算、預設打折扣。",
    "latest": [
        ("「政府準備加碼國安基金」⚠＋自述「哲哲護盤小組近期要加碼0050」", "新聞轉述未覆核；自述救護車資金約 4～500 萬 ⚠。"),
        ("記憶體明確可買宣言", "「記憶體最爛的時代已經過了」「記憶體相關可以買了」「明年記憶體的價格都已經確定了」⚠（未覆核）；「要不是三星的ETF成交量太少，不然我現在早就叫會員去買三星ETF」。"),
        ("環球晶改等大盤", "「這個就看大盤哪天漲1000點的時候」＋強弱判準＝「前波黃仁勳漲停的價位要站上去」（點名環球晶、欣興、台達電）。"),
        ("首次評 CPO（異常）", "「CPO這是我看過最唬爛的夢」「CPO是趨勢，不代表你那時候你買的CPO股票是對的」⚠；同一框架用於解釋新日興為何一直跌＝摺疊機還沒真正發酵。"),
    ],
    "timeline": [
        ("11/20", "「這次真的台股比較慘」「跌6000點、1個月跌15000點、打7折」；呼籲救市「今天又砸了3000萬買台灣50」。", ""),
        ("11/23", "黃仁勳回任「台股有救了」；護盤標的假設「拉聯發科 比較好拉一點點」。", ""),
        ("11/24→11/25", "預測「明天很多股票會直接跳空漲停板」→11/25 大盤收跌 1,926.92 點（−4.80%）❌已破產；他全場不回應、直接換新論據。", "bad"),
        ("12/01", "宣布 V 型反轉完成：「這一次漲6800點……我們已經完成V型反轉」；口號「1121多頭歸隊」照喊。", ""),
        ("12/04", "目標口風首次軟化：「年底要5萬很難啦」（與他 12/02「明年5萬或年底5萬」相左）。", "anomaly"),
        ("12/07", "雞排賭注（年底 5 萬）「勝率不到10%」（對照 12/03 自述 70% ⚠，連續降權）；「真正崩盤是真的跌到3萬點，但我覺得不到1%」⚠；「台股整組壞掉了」是自嘲（當日仍喊明年 6 萬）。", "anomaly"),
        ("12/08", "「5萬點不太可能」；明年 6 萬不變「我喊6萬，六六六起來」；3 年後 10 萬點續喊；記憶體可買宣言＋CPO 首評。", ""),
        ("12/09～12/11", "無個人新集：三集全是「瘋狂股市福利社」多人節目（12/09／12/10／12/11），哲哲未出現（12/11 場主持人提及「哲哲老師最近很久沒有看到」）＝個人立場停在 12/07–12/08 版。同集來賓說法 ⚠ 不代表哲哲：江江「想砍股票先等一等，有族群小心被錯殺」＋口訣「2 到 3 天不再創新低」守前低 35,442；「簡單來看底部應該就是 40,000 點」；台積電「2,000 塊的保衛戰」（明年 EPS 法人估 156 元 ⚠）。", ""),
    ],
    "levels_note": "哲哲的點位與口號，對照現在的大盤：",
    "levels": [
        ("年底 5 萬點（已降權）", f"50,000 點", f"現在 {last:,.0f} 點、差 {format((50000/last-1)*100, '.0f')}%；他 12/07 自給勝率「不到10%」⚠、12/08「不太可能」。"),
        ("明年 6 萬點", f"60,000 點", f"差 {format((60000/last-1)*100, '.0f')}%；「明年台股代表字就六」。"),
        ("3 年內 10 萬點", f"100,000 點", f"差 {format((100000/last-1)*100, '.0f')}%；口號「台股五萬點 台積三千元」。"),
        ("「真正崩盤＝跌到 3 萬點」", f"30,000 點", f"他給的機率「不到1%」⚠；現在距空頭線 {bear:,.0f}（52週高×0.8）。"),
        ("短線預測結算（引用前必讀）", "「明天絕對破低點」✓／「1120或1123瘋狂起漲」✓／「跳空漲停」❌／「星期五必跌」❌／「拉到4萬點以上」❌", "他自誇「每次預告100%正確」→與結算直接衝突，預設打折扣。"),
    ],
}

T_CKR = {
    "key": "daren888", "name": "陳昆仁（仁哥）", "handle": "daren888",
    "asof": "12/11 盤後",
    "ep": "2026-12-11 盤後（每交易日盤前＋盤後各一支；官方字幕）",
    "tone": "籌碼面優先（外資／投信／自營、融資餘額＝散戶溫度計）＋季線位階＋紅／黃／綠燈三分法＋「主力預判你的預判」五階段；結論主要以燈號與條件給出、具體買點區極少給。口頭禪＝「不要開槓桿、不要用融資、不要 all in」＋「留一些現金、你會有撿便宜的機會」。官方繁中字幕→引文照錄。",
    "latest": [
        ("Nscale 融資停工＝AI 債務危機首次落地（12/11 盤後）", "輝達投資的 neocloud Nscale 因融資問題暫停西維吉尼亞州資料中心建設；馬斯克說債務危機「already here」。他的判讀＝「工程暫停、不是訂單取消」「財力沒有了，可是算力沒有消失、AI 需求也沒有消失」；AI 進入整併期、200 多家 neocloud 會被淘汰；Nscale 預計 2027 Q1 完成融資後加速施工 ⚠。"),
        ("張忠謀罕見專訪：「AI 不是泡沫」（12/11 盤後引用）", "哈佛商業評論 Podcast 專訪：AI 將長期存在於人類社會、「目前的全球化已經死了」、半導體加速區域化；亞利桑那廠單位成本約為台灣廠 2 倍（較 3 年前縮小）；不認同矽盾論；「台積電突然停產，全球經濟一定會大幅下滑」。"),
        ("「520 翻倍計畫」取代「333」（12/10 盤後首提）", "一檔賺 20%、五檔翻倍，活化套牢庫存、降低持股成本（舊法 333＝一趟 30% 做三次）；紅燈股不适用、黃燈股可做但要預留現金；例＝環球晶 1000→410（-45% 回本要漲約 80%）。", ),
        ("燈號 SOP 更新（12/11）", "紅燈＝融資籌碼亂掉／純題材／無基本面→反彈換股；黃燈＝好公司短線籌碼亂（南亞／南電／欣興／智邦／技嘉／志聖／力成）→去槓桿、現股續抱、不要亂殺低；綠燈＝穩懋／世芯-KY→獲利續抱。「融資已經快殺乾淨，現在殺的是主動式 ETF／投信——等他們殺到殺不下去、認錯回補，就是很好的低接機會」。"),
        ("出口管制傳言：「聽聽就好」（12/11 盤後）", "輝達財報點名特定台廠但沒說是誰→市場亂傳（技嘉／緯穎／鴻海）；技嘉 12/10 晚公告澄清「本公司澄清媒體有關 NVIDIA 輝達季報所刊載的出口管制的事項」；他：「這個聽聽就好，不要聽他們亂講」「就像前一陣子我說 2357 的華碩就真的不是他的」；台積電／聯發科／台達電「想買的眼睛閉起來、放 3 個月」。"),
    ],
    "timeline": [
        ("11/20", "限空令 2.0 上路；「主力預判你的預判」五階段框架成型（鎖定目標→提前佈局→觸發壓力→投信承壓→多殺多→空單獲利了結）。", ""),
        ("11/21～11/25", "紅／黃／綠燈三分法起手→定案為選股框架：紅燈＝反彈果斷減碼或換股、黃燈＝降槓桿後續抱、綠燈＝續抱。", ""),
        ("11/28", "「選後國安基金不會不護盤」；「留一些現金，因為你會有撿便宜的機會」。", ""),
        ("11/30～12/04", "定性「V轉很難……目前看起來就是打底」；目標口風＝「至少看 5-6 萬沒有問題」「十萬點是我說的中長期的目標」。", ""),
        ("12/01", "外資期貨空單近 11 萬口歷史新高＝套利新機制「吃投信的 ETF 的豆腐」→「外資空單不用怕」「不要以為可以去把外資軋空」。", ""),
        ("12/02", "首次對單一給出具體買點區（健策 3653：跌破 3000 買→看 6000–7000）——他平常只給條件、不給價位。", "anomaly"),
        ("12/05", "輝達延遲繳 10-Q＝他首次承認「這一次真的會是輝達的一個利空」（鬼故事框架第一個例外）；定調「內控重大缺失≠財報造假」；燈號：創意／南亞⚠／台燿＝黃燈。", "anomaly"),
        ("12/07", "「台股再次失守了年線」（38,886）；補兩條規則＝投信高持股籌碼凌亂股要尊重賣壓、個股跌逾 30%＝主動式 ETF 被迫停損。", ""),
        ("12/08", "「漲過 40～80% 的個股都會遇到短線獲利了結／解套賣壓」；底部反轉 4 指標；「趁反彈趕快換股票」⚠。", ""),
        ("12/09", "HVDC 論點翻面；「逢低彎腰撿鑽石」重引；台積電營收公告前最後提醒。", "anomaly"),
        ("12/10", "盤前：輝達 10-Q 壓線繳交（財務數字不變、確認內控重大缺失＋出口合規風險、黃仁勳降薪 1 美元、CFO 25 萬津貼＋3 高層各 1500 萬限制型股票＝他稱「封口費」「保護費」）；他的定調「大事化小、罰錢了事」「V 轉？不可能，非常非常難」，打底第二隻腳進行中；Fed 升息 1 碼至 4–4.25% 確認、點陣圖 2027 再升 2 碼 ⚠。盤後：台積電 11 月營收 5,619 億＝月減 4.3% 但年增 63.5% 創歷史次高＝季節性（iPhone 拉貨尾聲）合乎預期；「跌破季線以下的 AI 受惠股要不要亂殺低，你自己考慮——我都在等這種股票」；首提「520 翻倍計畫」（取代 333）；技嘉 GB300 出口走私傳聞、公司否認＝黃燈。", "anomaly"),
        ("12/11", "盤前：美股全面重挫（費半 -4.69%、輝達 -5.46%、台積電 ADR -4.73%、台指夜盤 -1273 點）；「成交量沒有大幅放大＝震盪打底、第二隻腳、有可能第三隻腳」；持股 3 件事＝紅燈換股／黃燈去槓桿預留現金／綠燈續抱；聯發科 11 月營收 715 億創新高、世芯-KY AWS Trillium 量產「掉單通通亂講」。盤後：台股 -2,065 點（Nscale 融資停工＋馬斯克 AI 債務危機論）；「工程暫停不是訂單取消」「越多利空、底部越扎實」「我們準備要逢低找買點」「不要 all in、不要開槓桿、保留現金」；引用張忠謀「AI 不是泡沫」。", ""),
    ],
    "levels_note": "仁哥的線與目標，對照現在的大盤：",
    "levels": [
        ("年線（MA240）", f"{ma240:,.0f} 點", f"12/07 他報「再次失守年線」（38,886）；現在 {last:,.0f} 點、{('仍在年線下方 ' + format(abs(last/ma240-1)*100, '.1f') + '%') if ma240 and last < ma240 else '已站回年線上方'}。"),
        ("目標「至少看 5-6 萬」", f"50,000–60,000 點", f"差 {format((50000/last-1)*100, '.0f')}–{format((60000/last-1)*100, '.0f')}%；十萬點＝中長期目標；12/10「要看 5 萬點比較遙遠一點」。"),
        ("健策 3653 買點區", "跌破 3,000 買→看 6,000–7,000", "12/10 盤後他稱健策「還在 6、7 千塊以上，已經翻倍」→買點區達成、他當 520 案例引。"),
        ("底部反轉 4 指標（本週全數驗證）", "Fed／FOMC、輝達季報、台積電營收、CPI", "12/10 前全數落地：FOMC 升息 1 碼 ✓、輝達 10-Q 壓線繳交 ✓、台積電營收月減但年增 63.5% ✓、11 月 CPI 符合預期但僵固 ✓——他的「利空測試」結論＝打底第二隻腳、可能第三隻腳。"),
        ("6488 環球晶（你該追的一題）", "他未給明確買點區 ⚠", "他拿環球晶當 520 教材：1000→410 前低（-45% 回本要漲約 80%）「比登天還難」；燈號＝黃燈（基本面很好、籌碼／技術面整理）；「台勝科、合晶都是很好很棒的」。"),
    ],
}

TEACHERS = [T_GOO, T_JJ, T_CKR]

# ---------- 渲染 ----------
def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def render_latest(t):
    items = "".join(
        f'<li><b>{esc(h)}</b><br><span class="note">{esc(b)}</span></li>' for h, b in t["latest"])
    return f'<ul style="margin-top:4px">{items}</ul>'

TAGCLS = {"anomaly": "tag t-a", "bad": "tag t-x", "pend": "tag t-n"}
TAGTXT = {"anomaly": "異常", "bad": "結算❌", "pend": "待驗證"}

def render_timeline(t):
    rows = []
    for d, txt, tag in t["timeline"]:
        tg = f' <span class="{TAGCLS[tag]}">{TAGTXT[tag]}</span>' if tag else ""
        rows.append(f"<tr><td style='text-align:left;white-space:nowrap'>{esc(d)}{tg}</td><td style='text-align:left'>{esc(txt)}</td></tr>")
    return f"<table><tr><th style='width:220px'>日期</th><th>立場變化（照立場檔，⚠＝未覆核）</th></tr>{''.join(rows)}</table>"

def render_sentiment(t):
    rows = sentiment_series(t["handle"])
    ch = t["handle"]
    tot_all = sum(r["tot"] for r in rows)
    if rows:
        avg_net = sum(r["net"] for r in rows) / len(rows)
        avg_neg = sum(r["negshare"] for r in rows) / len(rows)
        h1, h2, n1, n2 = half_split(rows)
    else:
        avg_net = avg_neg = h1 = h2 = None
    cov = f"{len(rows)} 個有留言的日子" if rows else "無資料"
    src = CS.get("source_generated_at", "?")
    chart = sentiment_chart(rows)
    if h1 is not None and h2 is not None:
        diff = h2 - h1
        trend = "前半月比後半月%s" % ("情緒走高" if diff > 0 else "情緒走低")
        trend_txt = (f"前 15 天平均淨情緒 {h1:+.1f} → 後 15 天 {h2:+.1f}（{diff:+.1f}）＝{esc(trend)}。"
                     f"近 30 天平均淨情緒 {avg_net:+.1f}、看空＋恐慌佔比平均 {avg_neg:.1f}%。")
    else:
        trend_txt = f"近 30 天平均淨情緒 {avg_net:+.1f}、看空＋恐慌佔比平均 {avg_neg:.1f}%（{cov}）。" if avg_net is not None else ""
    net_cls = "" if avg_net is None else ("up" if avg_net > 0 else "down")
    note = ""
    if ch == "gooaye":
        note = ("⚠ 股癌一週只有一集、留言量少（圖表長條很矮＝樣本小），淨情緒折線噪訊比差，"
                "解讀以「方向感」為主、不要單日引用。")
    return f"""
<div class="card">
 <div class="sub">統計窗口＝近 30 天（{cov}）｜資料＝panic-index 每日 AI 判讀（來源更新至 {esc(str(src)[:16])}）｜判讀類別＝看多／看空／焦慮／恐慌／中立</div>
 {chart}
 <div class="grid" style="margin-top:10px">
  <div class="kpi"><div class="l">留言總數（近30天）</div><div class="v">{tot_all:,}</div></div>
  <div class="kpi"><div class="l">平均淨情緒：<b style="color:#f2705f">看多</b>−<b style="color:#3fbf85">看空</b> %</div><div class="v big {net_cls}">{('%+.1f' % avg_net) if avg_net is not None else '—'}</div></div>
  <div class="kpi"><div class="l"><b style="color:#3fbf85">看空</b>＋恐慌佔比 %</div><div class="v big">{('%.1f' % avg_neg) if avg_neg is not None else '—'}</div></div>
 </div>
 <p class="note" style="margin-top:10px">{trend_txt}{note}</p>
 <p class="note">怎麼讀：你的 panic-index 全史掃描（2026-12-09）顯示「情緒與當日漲跌相關弱＝溫度計非預測器」，但<b>高恐慌三分位組後 60 日平均 +15.0%（89% 為正）vs 低恐慌 +9.4%（74%）</b>＝恐慌留言有反向參考價值。淨情緒極低＋留言量爆量＝留意反向訊號。</p>
  {judge_widget(ch)}
</div>"""

def render_levels(t):
    rows = "".join(
        f"<tr><td style='text-align:left'>{esc(a)}</td><td style='text-align:left;white-space:nowrap'>{esc(b)}</td><td style='text-align:left'>{esc(c)}</td></tr>"
        for a, b, c in t["levels"])
    return f"""<div class="sub" style="margin-bottom:6px">{esc(t["levels_note"])}</div>
<table><tr><th style="width:230px">他的線／目標</th><th style="width:250px">數值</th><th>現在的位置</th></tr>{rows}</table>"""

def teacher_panel(t, idx):
    return f"""
<div class="tabpanel" id="panel-{t['key']}" style="display:{'block' if idx==0 else 'none'}">
 <div class="card" style="border-left:4px solid var(--accent)">
  <h3 style="margin:0">{esc(t["name"])}｜最新：{esc(t["ep"])}</h3>
  <div class="sub" style="margin-top:6px">{esc(t["tone"])}</div>
 </div>
 <h2>① 最新節目重點</h2>
 <div class="card">{render_latest(t)}</div>
 <h2>② 最近 30 天立場追蹤</h2>
 <div class="card">{render_timeline(t)}
  <div class="note" style="margin-top:8px">彙整自本機立場追蹤檔（截至 {esc(t["asof"])}）；「異常」＝立場檔異常記錄節＝他講了比較不一樣的話。</div>
 </div>
 <h2>③ 粉絲情緒變化分析</h2>
 {render_sentiment(t)}
 <h2>④ 對應台股位置</h2>
 <div class="card">{render_levels(t)}</div>
</div>"""

def host_label():
    h = os.environ.get("QUANT_HOST")
    if h:
        return h.strip()
    lbl = os.path.join(ROOT, "scripts", "host_label.txt")
    if os.path.exists(lbl):
        with open(lbl, encoding="utf-8") as f:
            t = f.read().strip()
            if t:
                return t
    return os.environ.get("COMPUTERNAME", "unknown")

gen = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
tabs = "".join(
    f'<button class="tabbtn{" cur" if i==0 else ""}" onclick="showTab(\'{t["key"]}\')">{esc(t["name"])}</button>'
    for i, t in enumerate(TEACHERS))
panels = "".join(teacher_panel(t, i) for i, t in enumerate(TEACHERS))

ma240_txt = f"{ma240:,.0f}" if ma240 else "資料不足"
html = f"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>老師立場與粉絲情緒追蹤｜股癌・哲哲・陳昆仁</title>
<style>
:root{{--bg:#12161d;--card:#1b2230;--card2:#202939;--ink:#e8eaed;--muted:#9aa4b2;--accent:#5aa9ff;--up:#f2705f;--down:#3fbf85;--warn:#e6b055;--rule:#2a3446}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif;line-height:1.65}}
.wrap{{max-width:1100px;margin:0 auto;padding:24px 16px 60px}}
h1{{font-size:26px;margin:8px 0 4px}}
h2{{font-size:19px;margin:34px 0 10px;border-left:4px solid var(--accent);padding-left:10px}}
h3{{font-size:15px;margin:16px 0 6px}}
.sub{{color:var(--muted);font-size:13px}}
.card{{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:16px;margin:12px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}}
.kpi{{background:var(--card2);border-radius:10px;padding:10px 12px}}
.kpi .v{{font-size:22px;font-weight:700}}
.kpi .v.big{{font-size:32px}}
.kpi .l{{font-size:12px;color:var(--muted)}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
th,td{{padding:7px 9px;border-bottom:1px solid var(--rule);text-align:right}}
th:first-child,td:first-child{{text-align:left}}
th{{color:var(--muted);font-weight:600;background:var(--card2)}}
tr:hover td{{background:rgba(90,169,255,.05)}}
.tag{{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600}}
.t-a{{background:#3a1d24;color:#ff8f7d}}.t-x{{background:#33243a;color:#c792ea}}.t-n{{background:#232b3a;color:#9aa4b2}}
.up{{color:var(--up)}}.down{{color:var(--down)}}.warn{{color:var(--warn)}}
.note{{color:var(--muted);font-size:12.5px}}
.small{{font-size:12.5px;color:var(--muted)}}
a{{color:var(--accent)}}
code{{background:var(--card2);padding:1px 5px;border-radius:4px;font-size:12.5px}}
ul{{margin:6px 0;padding-left:20px}}
li{{margin:8px 0}}
.tabbtn{{background:var(--card2);color:var(--muted);border:1px solid var(--rule);border-radius:10px 10px 0 0;padding:10px 22px;font-size:15px;font-weight:700;cursor:pointer;margin-right:6px}}
.tabbtn.cur{{background:var(--card);color:var(--accent);border-bottom:2px solid var(--accent)}}
.sitenav{{background:#0d1117;border-bottom:1px solid var(--rule)}}.sn-in{{max-width:1100px;margin:0 auto;padding:8px 16px;display:flex;gap:18px}}.sitenav a{{color:var(--muted);text-decoration:none;font-size:14px;font-weight:600}}.sitenav a:hover{{color:var(--ink)}}.sitenav a.cur{{color:var(--accent);border-bottom:2px solid var(--accent)}}
.jbtn{{background:var(--card2);border:1px solid var(--rule);border-radius:12px;padding:10px 14px;cursor:pointer;display:flex;flex-direction:column;align-items:center;gap:6px;color:var(--ink);font-size:14px;font-weight:700}}
.jbtn:hover{{border-color:var(--accent)}}
.jbtn.sel{{outline:2px solid var(--warn);background:#2a2417}}
.jbtn .mascot{{width:84px;height:84px}}
</style>
</head>
<body>
<nav class="sitenav"><div class="sn-in"><a href="https://horace1171.github.io/panic-index/">恐慌指數</a><a href="https://horace1171.github.io/panic-index/ptt.html">PTT情緒</a><a href="https://horace1171.github.io/quant-alloc/">量化配置</a><a class="cur" href="https://horace1171.github.io/quant-alloc/teachers.html">老師立場</a><a href="https://horace1171.github.io/quant-alloc/analysts.html">立場研究版</a></div></nav>
<div class="wrap">

<h1>老師立場與粉絲情緒追蹤</h1>
<div class="sub">股癌・哲哲・陳昆仁｜立場彙整自本機立場追蹤檔（股癌 EP722／哲哲 12/08／陳昆仁 12/11 盤後）｜留言情緒＝panic-index 每日 AI 判讀｜產生：{gen}</div>

<h2>大盤位置快照</h2>
<div class="card">
 <div class="grid">
  <div class="kpi"><div class="l">加權指數（{last_d} 收盤）</div><div class="v">{last:,.2f}</div></div>
  <div class="kpi"><div class="l">近 20 個交易日</div><div class="v {'up' if chg(20) and chg(20)>0 else 'down'}">{chg(20):+.1f}%</div></div>
  <div class="kpi"><div class="l">距 60 日高點</div><div class="v">{off_high:+.1f}%</div></div>
  <div class="kpi"><div class="l">距 52 週高（{hi52_d}）</div><div class="v">{off_high52:+.1f}%</div></div>
 </div>
 <div class="grid" style="margin-top:10px">
  <div class="kpi"><div class="l">季線 MA60</div><div class="v">{ma60:,.0f}（{(last/ma60-1)*100:+.1f}%）</div></div>
  <div class="kpi"><div class="l">年線 MA240</div><div class="v">{ma240_txt}（{(last/ma240-1)*100:+.1f}%）</div></div>
  <div class="kpi"><div class="l">空頭線（52週高×0.8）</div><div class="v">{bear:,.0f}</div></div>
  <div class="kpi"><div class="l">52 週高點</div><div class="v">{hi52:,.0f}</div></div>
 </div>
 <div style="margin-top:14px">{twii_chart()}</div>
 <div class="note" style="margin-top:6px">資料＝Yahoo ^TWII 日線（data/twii.json，export_teacher_data.py 抓取）。三位老師的線位與目標在各自分頁④對照。</div>
</div>

<h2>分頁</h2>
<div style="margin-top:8px">{tabs}</div>
{panels}

<div class="sub" style="margin-top:30px">⚠＝立場檔標記的「未覆核／單路 ASR」引文，引用前要回影片核對｜本頁彙整版本日＝2026-12-12｜由 <code>{host_label()}</code> 於 {gen} 產生（scripts\\build_teachers.py）｜內容為影片分析整理，不是投資建議。</div>
</div>
<script>
function judgePick(key,who){{
  localStorage.setItem("judge-"+key,who+"|"+Date.now());
  paintJudge(key);
}}
function paintJudge(key){{
  const el=document.getElementById("judge-out-"+key);
  if(!el)return;
  const raw=localStorage.getItem("judge-"+key)||"";
  const parts=raw.split("|");
  const bb=document.getElementById("judge-btn-"+key+"-bull"),rb=document.getElementById("judge-btn-"+key+"-bear");
  if(bb)bb.classList.toggle("sel",parts[0]==="bull");
  if(rb)rb.classList.toggle("sel",parts[0]==="bear");
  if(!parts[0]){{el.textContent="還沒選。";return;}}
  const t=new Date(+parts[1]);
  el.innerHTML="你的判斷：<b>"+(parts[0]==="bull"?"牛（看多）":"熊（看空）")+"</b>（"+t.toLocaleString("zh-TW")+"）——已記在這台瀏覽器，重載不會消失。";
}}
["gooaye","s178","daren888"].forEach(paintJudge);
function showTab(k){{
  document.querySelectorAll('.tabpanel').forEach(p=>p.style.display='none');
  document.querySelectorAll('.tabbtn').forEach(b=>b.classList.remove('cur'));
  document.getElementById('panel-'+k).style.display='block';
  const names={{'gooaye':'股癌','s178':'哲哲','daren888':'陳昆仁（仁哥）'}};
  document.querySelectorAll('.tabbtn').forEach(b=>{{if(b.textContent===names[k])b.classList.add('cur');}});
}}
</script>
</body>
</html>
"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("written", OUT, len(html), "bytes")
