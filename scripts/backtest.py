# -*- coding: utf-8 -*-
"""0050/00631L(0050正二)/現金 三資產分層配置回測 v1
訊號：60日高點回撤 + 200日均線 + VIX
恐慌加碼（沿用 panic-index 閘門慣例：距60日高點>=10%）＋高點降槓桿（本研究的補足）
"""
import json, math, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data")

def load(name):
    with open(DIR + "\\" + name + ".json", encoding="utf-8") as f:
        return json.load(f)

e50 = {r["d"]: (r["a"] if r["a"] else r["c"]) for r in load("e0050")}
eL  = {r["d"]: (r["a"] if r["a"] else r["c"]) for r in load("e00631L")}
vix = {r["d"]: r["c"] for r in load("evix")}

# 以 00631L 上市日起、三者都有資料的交易日為回測區間
dates = sorted(d for d in e50 if d in eL and d in vix and d >= "2014-11-03")
p50 = [e50[d] for d in dates]
pL  = [eL[d] for d in dates]
pv  = [vix[d] for d in dates]
n = len(dates)

# 前視序列：dd60（距60日高點）、ma200Above、vix_pct250
dd60 = [None]*n; ma200 = [None]*n; vixpct = [None]*n
hi60 = -1e18; win50 = []; winv = []
for i in range(n):
    win50.append(p50[i])
    if len(win50) > 60: win50.pop(0)
    hi60 = max(hi60, p50[i])
    dd60[i] = p50[i]/hi60 - 1.0
    winv.append(pv[i])
    if len(winv) > 250: winv.pop(0)
    if len(winv) >= 100:
        vixpct[i] = sum(1 for x in winv if x <= pv[i])/len(winv)
    if i >= 199:
        ma200[i] = sum(p50[i-199:i+1])/200.0

def tier(i):
    """回傳 (tier名, 目標權重 0050/正二/現金)"""
    dd = dd60[i]; v = pv[i]; mp = vixpct[i]
    above = ma200[i] is not None and p50[i] > ma200[i]
    stretch = ma200[i] is not None and p50[i]/ma200[i] - 1.0
    # 恐慌加碼（閘門：距60日高點；強度分層）
    if dd <= -0.20 or (dd <= -0.12 and v >= 30):
        return ("P3 極度恐慌", (0.25, 0.55, 0.20))
    if dd <= -0.15:
        return ("P2 恐慌", (0.30, 0.45, 0.25))
    if dd <= -0.10:
        return ("P1 偏恐慌", (0.35, 0.35, 0.30))
    # 趨勢破壞：跌破200日均線 → 降槓桿到零
    if not above:
        return ("R 破年線", (0.55, 0.00, 0.45))
    # 高點降槓桿：贴近高點＋低波動＋明顯超漲
    if dd >= -0.015 and stretch >= 0.15 and v <= 15:
        return ("H2 過熱", (0.50, 0.10, 0.40))
    if dd >= -0.03 and v <= 16 and stretch >= 0.08:
        return ("H1 偏熱", (0.45, 0.15, 0.40))
    return ("N 中性", (0.40, 0.25, 0.35))

COST = 0.001425          # 買進賣出各 0.1425%
CASH_RATE = 0.012        # 現金年化 1.2%（假設）
TD = 244.0

def wof(f, i):
    r = f(i)
    if isinstance(r, tuple) and len(r) == 2 and isinstance(r[0], str):
        return list(r[1])
    return list(r)

def backtest(weights_fn, cost=COST):
    """weights_fn(i) -> (w50,wL,wc) 或 (名稱,(w50,wL,wc))；權重偏離>5pp 才動。"""
    w = wof(weights_fn, 0)
    eq = 1.0
    vals = []
    prev_ret = [p50[0], pL[0], 0.0]
    for i in range(1, n):
        r50 = p50[i]/p50[i-1] - 1.0
        rL  = pL[i]/pL[i-1] - 1.0
        rc  = (1.0+CASH_RATE)**(1.0/TD) - 1.0
        port_r = w[0]*r50 + w[1]*rL + w[2]*rc
        eq *= (1.0 + port_r)
        # 漂移後再平衡（>5pp）
        tw = wof(weights_fn, i)
        gross = w[0]*(1+r50) + w[1]*(1+rL) + w[2]*(1+rc)
        nw = [w[0]*(1+r50)/gross, w[1]*(1+rL)/gross, w[2]*(1+rc)/gross]
        traded = sum(abs(nw[k]-tw[k]) for k in range(3))
        if traded > 0.05 or i == 1:
            eq *= (1.0 - COST*traded/2.0)
            w = list(tw)
        vals.append(eq)
    return eq, vals

def metrics(eq, vals):
    yrs = n/TD
    cagr = eq**(1.0/yrs) - 1.0
    rets = [vals[0]/1.0] + [vals[i]/vals[i-1]-1 for i in range(1,len(vals))]
    mean = sum(rets)/len(rets)
    var = sum((r-mean)**2 for r in rets)/(len(rets)-1)
    vol = math.sqrt(var)*math.sqrt(TD)
    sharpe = (mean*TD)/vol if vol>0 else 0
    peak = -1e18; mdd = 0
    for v in vals:
        peak = max(peak, v)
        mdd = min(mdd, v/peak-1)
    return dict(cagr=cagr, vol=vol, sharpe=sharpe, mdd=mdd, total=eq-1.0)

def run(name, wfn, cost=COST):
    eq, vals = backtest(wfn, cost)
    m = metrics(eq, vals)
    m["name"] = name
    print(f"{name}: CAGR={m['cagr']*100:.2f}% vol={m['vol']*100:.1f}% Sharpe={m['sharpe']:.2f} MaxDD={m['mdd']*100:.1f}% 總報酬={m['total']*100:.0f}%")
    return m, vals

# 分層策略
m_strat, vals_strat = run("分層策略 v1", tier)
# 基準1：100% 0050
m_b1, vals_b1 = run("基準：100% 0050", lambda i: (1.0, 0.0, 0.0), cost=0.0)
# 基準2：固定 40/25/35 不再平衡以外動作
fixed = (0.40, 0.25, 0.35)
m_b2, vals_b2 = run("基準：固定 40/25/35", lambda i: fixed)
# 基準3：100% 正二
m_b3, _ = run("基準：100% 0050正二", lambda i: (0.0, 1.0, 0.0), cost=0.0)

# 各層天數統計
from collections import Counter
cnt = Counter(tier(i)[0] for i in range(n))
print("\n各層天數：", dict(cnt))

# 穩健性掃描：P1/P2/P3 閘門各試 3 組
def make_tier(t1, t2, t3):
    def f(i):
        dd = dd60[i]; v = pv[i]
        above = ma200[i] is not None and p50[i] > ma200[i]
        stretch = ma200[i] is not None and p50[i]/ma200[i]-1.0 if ma200[i] else 0
        if dd <= -t3 or (dd <= -(t3-0.08) and v >= 30): return (0.25,0.55,0.20)
        if dd <= -t2: return (0.30,0.45,0.25)
        if dd <= -t1: return (0.35,0.35,0.30)
        if not above: return (0.55,0.0,0.45)
        if dd >= -0.015 and stretch >= 0.15 and v <= 15: return (0.50,0.10,0.40)
        if dd >= -0.03 and v <= 16 and stretch >= 0.08: return (0.45,0.15,0.40)
        return (0.40,0.25,0.35)
    return f

print("\n穩健性掃描（P1/P2/P3 閘門）：")
sweep = []
for t1 in (0.08, 0.10, 0.12):
    for t2 in (0.12, 0.15, 0.18):
        for t3 in (0.18, 0.20, 0.25):
            m, _ = run(f"P1={t1:.0%} P2={t2:.0%} P3={t3:.0%}", make_tier(t1,t2,t3))
            sweep.append((t1,t2,t3,m["sharpe"],m["cagr"],m["mdd"]))
sh = [s[3] for s in sweep]
print(f"\n掃描 {len(sweep)} 組：Sharpe min={min(sh):.2f} max={max(sh):.2f} 中位={sorted(sh)[len(sh)//2]:.2f}")

# 消融實驗：哪些規則有贡献
def tier_noH(i):
    dd = dd60[i]; v = pv[i]
    above = ma200[i] is not None and p50[i] > ma200[i]
    if dd <= -0.20 or (dd <= -0.12 and v >= 30): return (0.25,0.55,0.20)
    if dd <= -0.15: return (0.30,0.45,0.25)
    if dd <= -0.10: return (0.35,0.35,0.30)
    if not above: return (0.55,0.0,0.45)
    return (0.40,0.25,0.35)
def tier_noP(i):
    dd = dd60[i]; v = pv[i]
    above = ma200[i] is not None and p50[i] > ma200[i]
    stretch = ma200[i] is not None and p50[i]/ma200[i]-1.0 if ma200[i] else 0
    if not above: return (0.55,0.0,0.45)
    if dd >= -0.015 and stretch >= 0.15 and v <= 15: return (0.50,0.10,0.40)
    if dd >= -0.03 and v <= 16 and stretch >= 0.08: return (0.45,0.15,0.40)
    return (0.40,0.25,0.35)
def tier_Ponly(i):
    dd = dd60[i]
    if dd <= -0.20: return (0.25,0.55,0.20)
    if dd <= -0.15: return (0.30,0.45,0.25)
    if dd <= -0.10: return (0.35,0.35,0.30)
    return (0.40,0.25,0.35)
print("\n消融實驗：")
mA,_ = run("只留恐慌加碼", tier_Ponly)
mB,_ = run("拿掉高點降槓桿(H+R)", tier_noH)
mC,_ = run("拿掉恐慌加碼(只留H+R)", tier_noP)

# 今日狀態
i = n-1
above = ma200[i] is not None and p50[i] > ma200[i]
stretch = p50[i]/ma200[i]-1.0 if ma200[i] else None
tn, tw = tier(i)
print("\n今日狀態 %s: 0050=%s dd60=%.1f%% VIX=%s 百分位=%s 距年線=%s → %s 權重=%s" % (
    dates[i], p50[i], dd60[i]*100, pv[i], ("%.0f%%"%(vixpct[i]*100)) if vixpct[i] else "?",
    ("%.1f%%"%(stretch*100)) if stretch is not None else "?", tn, tw))
out_now = dict(date=dates[i], p50=p50[i], dd60=dd60[i], vix=pv[i],
               vixpct=vixpct[i], stretch=stretch, tier=tn, weights=tw)

# 存結果給網頁用
out = {
    "period": [dates[0], dates[-1]], "n_days": n,
    "strat": m_strat, "b10050": m_b1, "bfix": m_b2, "bLever": m_b3,
    "tier_days": dict(cnt),
    "sweep": [{"t1":s[0],"t2":s[1],"t3":s[2],"sharpe":s[3],"cagr":s[4],"mdd":s[5]} for s in sweep],
    "curve": [round(v,4) for v in vals_strat[::5]],
    "curve_dates": [dates[i] for i in range(0,n,5)],
    "b1curve": [round(v,4) for v in vals_b1[::5]],
    "bfixcurve": [round(v,4) for v in vals_b2[::5]],
}
# 基準曲線（100% 0050）
eq1 = p50[-1]/p50[0]
out["b1_total_mult"] = eq1
out["ablation"] = {"Ponly": mA, "noH": mB, "noP": mC}
out["now"] = out_now
with open(os.path.join(ROOT, "bt_result.json"), "w", encoding="utf-8") as f:
    json.dump(out,f,ensure_ascii=False,indent=1)
print("\nsaved bt_result.json")