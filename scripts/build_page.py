# -*- coding: utf-8 -*-
"""建「0050×0050正二×現金 量化配置 v1」網頁"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "index.html")

with open(os.path.join(ROOT, "bt_result.json"), encoding="utf-8") as f:
    R = json.load(f)

# ---- 畫三條 Equity Curve（SVG polyline）----
W, H, PAD_L, PAD_R, PAD_T, PAD_B = 1060, 340, 56, 120, 16, 30
def make_svg(series_list, colors, labels):
    # series_list: list of (values, dates)
    allv = [v for vals, _ in series_list for v in vals]
    vmin, vmax = min(allv), max(allv)
    def X(i, n): return PAD_L + (W - PAD_L - PAD_R) * i / max(n - 1, 1)
    def Y(v): return PAD_T + (H - PAD_T - PAD_B) * (1 - (v - vmin) / (vmax - vmin or 1))
    parts = []
    # 格線與 Y 軸標籤
    import math
    lo = math.floor(vmin); hi = math.ceil(vmax)
    step = 10 ** math.floor(math.log10(max(hi - lo, 1)))
    gv = lo
    while gv <= hi:
        if gv >= vmin:
            y = Y(gv)
            parts.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{W-PAD_R}" y2="{y:.1f}" stroke="#2a3446" stroke-width="1"/>')
            parts.append(f'<text x="{PAD_L-8}" y="{y+4:.1f}" fill="#9aa4b2" font-size="11" text-anchor="end">{gv:g}×</text>')
        gv += step if step >= 1 else 0.5
    for (vals, dates), c, lab in zip(series_list, colors, labels):
        n = len(vals)
        pts = " ".join(f"{X(i,n):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2"/>')
        lasty = Y(vals[-1])
        parts.append(f'<text x="{W-PAD_R+8}" y="{lasty+4:.1f}" fill="{c}" font-size="12">{lab} {vals[-1]:.2f}×</text>')
    # X 軸日期（起訖）
    dates = series_list[0][1]
    parts.append(f'<text x="{PAD_L}" y="{H-8}" fill="#9aa4b2" font-size="11">{dates[0]}</text>')
    parts.append(f'<text x="{W-PAD_R}" y="{H-8}" fill="#9aa4b2" font-size="11" text-anchor="end">{dates[-1]}</text>')
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{"".join(parts)}</svg>'

curve_svg = make_svg(
    [(R["curve"], R["curve_dates"]), (R["b1curve"], R["curve_dates"]), (R["bfixcurve"], R["curve_dates"])],
    ["#5aa9ff", "#f2705f", "#9aa4b2"],
    ["分層策略 v1", "100% 0050", "固定 40/25/35"])

sweep = R["sweep"]
shs = sorted(s["sharpe"] for s in sweep)

NOW = R["now"]
fmt_now = json.dumps(NOW, ensure_ascii=False)

html = r"""<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0050 × 0050正二 × 現金｜恐慌加碼・高點降槓桿（量化配置 v1）</title>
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
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}
.kpi{background:var(--card2);border-radius:10px;padding:10px 12px}
.kpi .v{font-size:22px;font-weight:700}
.kpi .l{font-size:12px;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{padding:7px 9px;border-bottom:1px solid var(--rule);text-align:right}
th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:600;background:var(--card2)}
tr:hover td{background:rgba(90,169,255,.05)}
.tag{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600}
.t-p3{background:#3a1d24;color:#ff8f7d}.t-p2{background:#3a2c1d;color:#e6b055}.t-p1{background:#1d2c3a;color:#5aa9ff}
.t-n{background:#232b3a;color:#9aa4b2}.t-h{background:#1d3a2c;color:#3fbf85}.t-r{background:#2a2233;color:#c792ea}
.up{color:var(--up)}.down{color:var(--down)}.warn{color:var(--warn)}.acc{color:var(--accent)}
.note{color:var(--muted);font-size:12.5px}
.wbar{display:flex;height:26px;border-radius:8px;overflow:hidden;font-size:12px;font-weight:700;margin:8px 0}
.wbar div{display:flex;align-items:center;justify-content:center;white-space:nowrap}
.w50{background:#2d4a73}.wL{background:#7a3d34}.wc{background:#3a4150}
.small{font-size:12.5px;color:var(--muted)}
a{color:var(--accent)}
code{background:var(--card2);padding:1px 5px;border-radius:4px;font-size:12.5px}
ul{margin:6px 0;padding-left:20px}
li{margin:3px 0}
.sitenav{background:#0d1117;border-bottom:1px solid var(--rule)}.sn-in{max-width:1100px;margin:0 auto;padding:8px 16px;display:flex;gap:18px}.sitenav a{color:var(--muted);text-decoration:none;font-size:14px;font-weight:600}.sitenav a:hover{color:var(--ink)}.sitenav a.cur{color:var(--accent);border-bottom:2px solid var(--accent)}</style>
</head>
<body>
<nav class="sitenav"><div class="sn-in"><a href="https://horace1171.github.io/panic-index/">恐慌指數</a><a href="https://horace1171.github.io/panic-index/ptt.html">PTT情緒</a><a class="cur" href="https://horace1171.github.io/quant-alloc/">量化配置</a><a href="https://horace1171.github.io/quant-alloc/teachers.html">老師立場</a><a href="https://horace1171.github.io/quant-alloc/analysts.html">立場研究版</a></div></nav>
<div class="wrap">

<h1>0050 × 0050正二 × 現金｜恐慌加碼・高點降槓桿</h1>
<div class="sub">量化交易派收斂後的三資產配置規則 v1｜回測區間 __PERIOD__（00631L 上市日起）｜資料：Yahoo adjusted close＋VIX｜產生：__GENDATE__</div>

<h2>① 現在該擺哪個比例（即時）</h2>
<div class="card" id="livecard">
<div class="grid" id="kpis">
<div class="kpi"><div class="l">恐慌溫度（panic-index）</div><div class="v" id="k-temp">—</div></div>
<div class="kpi"><div class="l">加權距 60 日高點</div><div class="v" id="k-dd">—</div></div>
<div class="kpi"><div class="l">前一晚 VIX（百分位）</div><div class="v" id="k-vix">—</div></div>
<div class="kpi"><div class="l">價格規則分層</div><div class="v" id="k-tier">—</div></div>
</div>
<h3 style="margin-top:14px">綜合建議目標比例</h3>
<div class="wbar" id="wbar"></div>
<div class="small" id="liveadvice">載入中…（資料來源：你的 panic-index 站 <code>data/panic.json</code>；載入失敗時顯示 __NOWDATE__ 快照）</div>
</div>
<div class="note">「價格規則」＝只看出價量（距 60 日高點回撤、200 日均線、VIX）；「綜合建議」＝再疊加你 panic-index 的留言情緒溫度做雙重確認。兩套訊號不同步時，下面規則表寫怎麼處理。</div>

<h2>② 加碼規則（恐慌端，沿用你 panic-index 的閘門慣例）</h2>
<div class="card">
<table>
<tr><th>分層</th><th>觸發條件（0050 距 60 日高點）</th><th>0050</th><th>0050正二</th><th>現金</th><th>情緒雙確認（panic-index）</th></tr>
<tr><td><span class="tag t-p1">P1 偏恐慌</span></td><td style="text-align:left">回撤 ≥10%</td><td>35%</td><td>35%</td><td>30%</td><td style="text-align:left" rowspan="3">溫度 ≥80＝留意、≥90＝確認加碼、≥95＝加好加滿；<b>價格閘門達標但溫度 &lt;80 → 降一層執行</b>（保守半級）；雙重確認（閘門＋留言百分位 ≥90）＝直接照表執行</td></tr>
<tr><td><span class="tag t-p2">P2 恐慌</span></td><td style="text-align:left">回撤 ≥15%</td><td>30%</td><td>45%</td><td>25%</td></tr>
<tr><td><span class="tag t-p3">P3 極度恐慌</span></td><td style="text-align:left">回撤 ≥20%，或 ≥12% 且 VIX ≥30</td><td>25%</td><td>55%</td><td>20%</td></tr>
</table>
<div class="note" style="margin-top:8px">加碼的錢全部從現金移入，且優先移進 0050正二（恐慌端的報復反彈最大，你站上的回測：溫度 ≥95 事件後 60 日平均 +21.7%）。你的歷史教訓（2026-11-20、2026-03 系列）都是「不設頂」＝恐慌不錨定前高，所以 P3 用「幾倍尾端」而不是「跌幾個百分點」來定加好加滿。</div>
</div>

<h2>③ 出場・降槓桿規則（高點端——你 panic-index 站缺的那半套——這是本頁補足的部分）</h2>
<div class="card">
<table>
<tr><th>分層</th><th>觸發條件</th><th>0050</th><th>0050正二</th><th>現金</th><th style="text-align:left">為什麼</th></tr>
<tr><td><span class="tag t-h">H1 偏熱</span></td><td style="text-align:left">距 60 日高點 ≥-3%（近高點）＋ VIX ≤16 ＋ 高出 200 日均線 ≥8%</td><td>45%</td><td>15%</td><td>40%</td><td style="text-align:left">槓桿報酬最高的階段通常也最擁擠；先把正二從 25% 降到 15%，鎖一部分利潤進現金</td></tr>
<tr><td><span class="tag t-h">H2 過熱</span></td><td style="text-align:left">距高點 ≥-1.5% ＋ 高出年線 ≥15% ＋ VIX ≤15</td><td>50%</td><td>10%</td><td>40%</td><td style="text-align:left">典型的「最後一段」：漲最快、波動最小、意見最一致——正是每日重置 2 倍槓桿磨損最重的區間</td></tr>
<tr><td><span class="tag t-r">R 破年線</span></td><td style="text-align:left">0050 收盤跌破 200 日均線</td><td>55%</td><td><b>0%</b></td><td>45%</td><td style="text-align:left">動能派最老牌的時序動能濾網：空頭裡持有 2 倍＝雙倍磨損＋雙倍下跌；先全部退出正二，等重新站上年線再說</td></tr>
</table>
<div class="note" style="margin-top:8px">優先序：<b>P3＞P2＞P1＞R＞H2＞H1＞中性</b>（恐慌層永遠蓋過降槓桿層——跌深時不會因為「破年線」就把剛加好的槓桿砍掉；降槓桿只在沒有恐慌閘門時生效）。反手規則：從 H/R 層回到中性層＝靠價格重新站上規則自然觸發，不另設「賣準點」。</div>
</div>

<h2>④ 回測（本地實跑，非文獻數字）</h2>
<div class="card">
__CURVE_SVG__
<table style="margin-top:12px">
<tr><th>策略</th><th>年化報酬</th><th>年化波動</th><th>Sharpe</th><th>最大回撤</th><th>總報酬</th></tr>
<tr><td><b>分層策略 v1（本頁規則）</b></td><td>__S_CAGR__</td><td>__S_VOL__</td><td>__S_SH__</td><td>__S_MDD__</td><td>__S_TOT__</td></tr>
<tr><td>基準：100% 0050</td><td>__B1_CAGR__</td><td>__B1_VOL__</td><td>__B1_SH__</td><td>__B1_MDD__</td><td>__B1_TOT__</td></tr>
<tr><td>基準：固定 40/25/35</td><td>__B2_CAGR__</td><td>__B2_VOL__</td><td>__B2_SH__</td><td>__B2_MDD__</td><td>__B2_TOT__</td></tr>
<tr><td>基準：100% 0050正二</td><td>__B3_CAGR__</td><td>__B3_VOL__</td><td>__B3_SH__</td><td>__B3_MDD__</td><td>__B3_TOT__</td></tr>
</table>
<h3>消融實驗（哪半套規則有貢獻）</h3>
<table>
<tr><th>變體</th><th>年化報酬</th><th>Sharpe</th><th>最大回撤</th><th style="text-align:left">結論</th></tr>
<tr><td>只留恐慌加碼（無 H/R）</td><td>__A1_CAGR__</td><td>__A1_SH__</td><td>__A1_MDD__</td><td style="text-align:left">長期報酬的主要來源＝恐慌加碼；但沒有降槓桿時回撤最深（空頭期扛住 2 倍）</td></tr>
<tr><td>拿掉高點降槓桿（H+R）</td><td>__A2_CAGR__</td><td>__A2_SH__</td><td>__A2_MDD__</td><td style="text-align:left">在這 12 年多頭為主的樣本裡，H/R 是「保險」：少賺約 1 個百分點/年，換取空頭與過熱期的保護</td></tr>
<tr><td>拿掉恐慌加碼（只留 H/R）</td><td>__A3_CAGR__</td><td>__A3_SH__</td><td>__A3_MDD__</td><td style="text-align:left">回撤最淺但報酬最低——防守半套的代價</td></tr>
</table>
<h3>穩健性（不是單一參數湊出來的）</h3>
<div class="card2 small">P1/P2/P3 閘門各試 3 組共 27 種組合：Sharpe 最小 __SW_MIN__、中位 __SW_MED__、最大 __SW_MAX__——結果對閘門位置不敏感，規則不是過擬合湊出來的。</div>
<div class="note" style="margin-top:8px">假設：交易成本單邊 0.1425%、現金年化 1.2%、用 adjusted close（含股息調整）、權重偏離 >5 個百分點才再平衡、00631L 為「單日 2 倍」每日重置（所以長持會磨損——100% 正二總報酬僅 +21%、最深 -96.9% 就是證據）。樣本含 2015／2020／2022／2026 四次回撤。<b>歷史統計不代表未來；這是 v1，未做 p 值。</b></div>
</div>

<h2>⑤ 「量化交易」派的定義收斂（中、英文圈搜尋結果）</h2>
<div class="card">
<h3>定義</h3>
<ul>
<li><b>中文圈</b>：量化交易＝利用數學模型、統計方法與演算法來識別並執行交易機會的系統化方法（策略大致分五類：趨勢追蹤、均值回歸、套利、多因子選股、事件驅動；CTA 與 AI 為進階變體）。</li>
<li><b>英文圈</b>（QuantInsti 分類框架）：策略沿兩個軸分類——①交易觀點／風險因子（動能、均值回歸、carry、事件驅動）②風格（基本面／技術／量化）。同一個動能概念，量化派會區分「時序動能」（自己跟自己比）與「橫斷面動能」（跟同類比）。</li>
</ul>
<h3>這個派的任務鏈（任何策略都無可避免的五步）</h3>
<ul>
<li>① 定義策略 DNA：超額報酬从哪來（風險溢酬／流動性補償／行為偏差）→ ② 寫成可回測的訊號規則 → ③ 驗證（Sharpe、最大回撤、換手率，防過擬合）→ ④ 風控與部位計算 → ⑤ 執行與監控。</li>
</ul>
<h3>收斂到你這台機器、這三個標的：任務縮減成兩個問題</h3>
<ul>
<li>你不需要選股、不需要高頻、不需要橫斷面比較。三資產配置派的分類落點＝<b>均值回歸（跌深加碼）× 時序動能／波動管理（高點與空頭降槓桿）</b>的混合。</li>
<li>所以全部任務只剩：①<b>何時把現金換成槓桿</b>（恐慌端＝本頁②）②<b>何時把槓桿換回現金</b>（高點端＝本頁③）。其餘都是這兩條規則的執行細節（再平衡頻寬、成本、情緒雙確認）。</li>
</ul>
</div>

<h2>⑥ 這台 5090 能做什麼（本頁就是範例）</h2>
<div class="card">
<ul>
<li><b>已完成（本機跑）</b>：抓取 0050 自 2009、00631L 自 2014、VIX 自 1990 的全史日資料 → 12 年回測 → 27 組參數穩健性掃描 → 消融實驗。全部在本機一次完成，没有外部服務。</li>
<li><b>順手可做</b>：數千～數萬組參數掃描、蒙地卡羅重取樣（bootstrap 信賴區間）、walk-forward 滾動驗證、盤中天級別資料回測、以及<b>本地 LLM 情緒判讀</b>——你的 panic-index 三頻道留言管線本身就是這條路線的既有用法。</li>
<li><b>誠實的界線</b>：這個策略只有三條日線序列，運算量極小，單純 CPU 也秒級跑完；5090 的價值不是「必要」，而是「大規模掃描＋本地模型推論」時不用排隊、不用外傳資料。真正吃 GPU 的是上面那兩類工作，不是這個配置規則本身。</li>
</ul>
</div>

<h2>⑦ 來源</h2>
<div class="card small">
<ul>
<li>恐慌溫度／閘門／事件回測：<a href="https://horace1171.github.io/panic-index/">horace1171.github.io/panic-index</a>（你自己的站，本頁即時資料同源）</li>
<li>英文分類框架：QuantInsti〈Types of Trading Strategies: Momentum, Mean Reversion, and Style Differences〉</li>
<li>中文五類分法：騰雲developer社區／知乎專欄等中文圈量化入門文的共同分類（趨勢追蹤、均值回歸、套利、多因子、事件驅動）</li>
<li>0050正二＝元大臺灣50正二（00631L，2014-10-31 上市，單日 2 倍每日重置）：pttstock.tw、etfinfo.tw、今周刊等共同口徑</li>
<li>價格資料：Yahoo Finance chart API（adjusted close）；VIX：同一來源</li>
</ul>
</div>

<div class="sub" style="margin-top:30px">v1｜規則與回測腳本在本 repo 的 <code>scripts\</code>（重跑＝先 <code>python scripts\backtest.py</code> 再 <code>python scripts\build_page.py</code>）｜本頁由 <code>__HOST__</code> 於 __GENDATE__ 產生｜規則與研究展示，不是投資建議。</div>
</div>

<script>
const FALLBACK = __NOWJSON__;
function pct(x,d){return (x*100).toFixed(d===undefined?1:d)+"%"}
function priceTier(dd,vix,vixp){
  if(dd<=-0.20||(dd<=-0.12&&vix>=30))return["P3 極度恐慌","t-p3",[0.25,0.55,0.20]];
  if(dd<=-0.15)return["P2 恐慌","t-p2",[0.30,0.45,0.25]];
  if(dd<=-0.10)return["P1 偏恐慌","t-p1",[0.35,0.35,0.30]];
  if(vixp!==null&&vixp<=30&&dd>=-0.03)return["H1 偏熱（近高點・低波動）","t-h",[0.45,0.15,0.40]];
  return["N 中性","t-n",[0.40,0.25,0.35]];
}
function render(live){
  const dd=live.dd60/100, temp=live.temp, vix=live.vix, vixp=live.vixp!==undefined?live.vixp:null, dual=!!live.dual;
  document.getElementById("k-temp").textContent=temp;
  document.getElementById("k-dd").textContent=live.dd60.toFixed(2)+"%"+(live.gate?"（閘門達標）":"");
  document.getElementById("k-vix").textContent=vix.toFixed(2)+(vixp!==null?"（"+Math.round(vixp)+"）":"");
  const[name,cls,w]=priceTier(dd,vix,vixp);
  document.getElementById("k-tier").innerHTML='<span class="tag '+cls+'">'+name+"</span>";
  // 綜合建議：價格層＋情緒確認；閘門達標但溫度<80 → 降一層
  let fw=w.slice(), advice;
  const panic=name[0]==="P";
  if(panic){
    const order=[["P3 極度恐慌",[0.25,0.55,0.20]],["P2 恐慌",[0.30,0.45,0.25]],["P1 偏恐慌",[0.35,0.35,0.30]],["N 中性",[0.40,0.25,0.35]]];
    let idx=order.findIndex(o=>o[0]===name);
    if(dual||temp>=90){advice="溫度確認（≥90 或雙重確認）→ 照價格規則全額執行";}
    else if(temp>=80){advice="溫度留意（≥80）→ 照表執行，但分批（例如隔 3 個交易日分兩次進）。";}
    else{idx=Math.min(idx+1,order.length-1);fw=order[idx][1].slice();advice="價格閘門達標但留言溫度 <80（情緒未確認）→ <b>降一層、保守執行</b>："+order[idx][0]+"的比例。";}
  }else{
    advice=name[0]==="H"?"近高點＋低波動：開始把正二換回現金（H1）。破年線（R）與過熱（H2）條件請用完整規則表判斷。":"中性：維持基準比例，不動。";
  }
  const bar=document.getElementById("wbar");
  bar.innerHTML='<div class="w50" style="width:'+(fw[0]*100)+'%">0050 '+(fw[0]*100).toFixed(0)+"%</div>"+
    '<div class="wL" style="width:'+(fw[1]*100)+'%">正二 '+(fw[1]*100).toFixed(0)+"%</div>"+
    '<div class="wc" style="width:'+(fw[2]*100)+'%">現金 '+(fw[2]*100).toFixed(0)+"%</div>";
  document.getElementById("liveadvice").innerHTML=(live.live?"<b>即時資料（"+live.d+"）</b>：":"<b>快照（"+live.date+"）</b>：")+advice+
    "<br><span class='note'>規則：恐慌端＝距60日高點回撤分層＋情緒雙確認；高點端＝近高點低波動降槓桿、破年線歸零正二。完整條件見②③。</span>";
}
(async()=>{
  try{
    const r=await fetch("https://horace1171.github.io/panic-index/data/panic.json?t="+Date.now());
    const j=await r.json();const L=j.latest;
    render({d:L.d,dd60:L.dd60,temp:L.temp,vix:L.vix,vixp:L.vixp,dual:L.dual,gate:L.gate,live:true});
  }catch(e){
    render({date:FALLBACK.date,dd60:FALLBACK.dd60*100,temp:60,vix:21.67,vixp:84,dual:false,gate:true,live:false});
  }
})();
</script>
</body>
</html>
"""

def f2(x): return f"{x*100:.2f}%"

def _host():
    r"""頁尾盖章用：QUANT_HOST 環境變數 ＞ scripts\host_label.txt（本機檔、不進 git）＞ 電腦名稱。"""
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

R_ = R
rep = {
 "__PERIOD__": R["period"][0] + " ～ " + R["period"][1],
 "__GENDATE__": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
 "__HOST__": _host(),
 "__NOWDATE__": R["now"]["date"],
 "__CURVE_SVG__": curve_svg,
 "__S_CAGR__": f2(R["strat"]["cagr"]), "__S_VOL__": f"{R['strat']['vol']*100:.1f}%",
 "__S_SH__": f"{R['strat']['sharpe']:.2f}", "__S_MDD__": f2(R["strat"]["mdd"]), "__S_TOT__": f2(R["strat"]["total"]),
 "__B1_CAGR__": f2(R["b10050"]["cagr"]), "__B1_VOL__": f"{R['b10050']['vol']*100:.1f}%", "__B1_SH__": f"{R['b10050']['sharpe']:.2f}", "__B1_MDD__": f2(R["b10050"]["mdd"]), "__B1_TOT__": f2(R["b10050"]["total"]),
 "__B2_CAGR__": f2(R["bfix"]["cagr"]), "__B2_VOL__": f"{R['bfix']['vol']*100:.1f}%", "__B2_SH__": f"{R['bfix']['sharpe']:.2f}", "__B2_MDD__": f2(R["bfix"]["mdd"]), "__B2_TOT__": f2(R["bfix"]["total"]),
 "__B3_CAGR__": f2(R["bLever"]["cagr"]), "__B3_VOL__": f"{R['bLever']['vol']*100:.1f}%", "__B3_SH__": f"{R['bLever']['sharpe']:.2f}", "__B3_MDD__": f2(R["bLever"]["mdd"]), "__B3_TOT__": f2(R["bLever"]["total"]),
 "__A1_CAGR__": f2(R["ablation"]["Ponly"]["cagr"]), "__A1_SH__": f"{R['ablation']['Ponly']['sharpe']:.2f}", "__A1_MDD__": f2(R["ablation"]["Ponly"]["mdd"]),
 "__A2_CAGR__": f2(R["ablation"]["noH"]["cagr"]), "__A2_SH__": f"{R['ablation']['noH']['sharpe']:.2f}", "__A2_MDD__": f2(R["ablation"]["noH"]["mdd"]),
 "__A3_CAGR__": f2(R["ablation"]["noP"]["cagr"]), "__A3_SH__": f"{R['ablation']['noP']['sharpe']:.2f}", "__A3_MDD__": f2(R["ablation"]["noP"]["mdd"]),
 "__SW_MIN__": f"{shs[0]:.2f}", "__SW_MED__": f"{shs[len(shs)//2]:.2f}", "__SW_MAX__": f"{shs[-1]:.2f}",
 "__NOWJSON__": json.dumps(R["now"], ensure_ascii=False),
}
for k, v in rep.items():
    html = html.replace(k, str(v))

import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("written", OUT, len(html), "bytes")
