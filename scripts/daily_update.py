# -*- coding: utf-8 -*-
"""quant-alloc 每日自動更新：抓價格→抓 ^TWII＋留言情緒→回測→重建三頁→commit+push。
排程：Strata_QuantAlloc_Update_1930（週一～五 19:30，panic-index 18:00 更新之後）。
Log：%TEMP%\agent_scratch\quant_alloc_daily\run.log（append）。
手動跑：python scripts\daily_update.py（本檔無 __main__ 守衛問題，可放心 import 常數以外的使用）。
"""
import subprocess, sys, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGDIR = os.path.join(os.environ.get("TEMP", "."), "agent_scratch", "quant_alloc_daily")
os.makedirs(LOGDIR, exist_ok=True)
LOG = os.path.join(LOGDIR, "run.log")
PY = sys.executable
GIT = r"C:\Program Files\Git\cmd\git.exe"
CHANNELS = r"E:\Pair\03_work\panic-index\data\channels.json"


def log(msg):
    line = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)


def run(args, label):
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, timeout=1800)
        out = (p.stdout or b"").decode("utf-8", "replace").strip()
        err = (p.stderr or b"").decode("utf-8", "replace").strip()
        tail = (out.splitlines() or [""])[-1]
        log(f"{label}: rc={p.returncode} {tail[:200]}")
        if p.returncode != 0:
            log(f"{label} STDERR: {err[-400:]}")
        return p.returncode == 0
    except Exception as e:
        log(f"{label}: EXCEPTION {e}")
        return False


def git(*args, check=False):
    p = subprocess.run([GIT] + list(args), cwd=ROOT, capture_output=True, timeout=600)
    out = (p.stdout or b"").decode("utf-8", "replace").strip()
    err = (p.stderr or b"").decode("utf-8", "replace").strip()
    if p.returncode != 0:
        log(f"git {' '.join(args)}: rc={p.returncode} {err[-300:]}")
    return p.returncode == 0, out


def main():
    log("=== daily update start ===")
    steps = [
        ([PY, os.path.join(ROOT, "scripts", "fetch_prices.py")], "fetch_prices"),
        ([PY, os.path.join(ROOT, "scripts", "export_teacher_data.py"), "--channels", CHANNELS], "export_teacher_data"),
        ([PY, os.path.join(ROOT, "scripts", "backtest.py")], "backtest"),
        ([PY, os.path.join(ROOT, "scripts", "build_page.py")], "build_page"),
        ([PY, os.path.join(ROOT, "scripts", "build_teachers.py")], "build_teachers"),
        ([PY, os.path.join(ROOT, "scripts", "build_analysts.py")], "build_analysts"),
    ]
    ok = True
    for args, label in steps:
        if not run(args, label):
            ok = False
    if not ok:
        log("有步驟失敗：仍尝试 commit 已完成的更新（失败步骤的资料维持旧档）")

    git("fetch", "origin")
    git("add", "-A")
    no_diff, _ = git("diff", "--cached", "--quiet")  # rc=0＝無變更；rc=1＝有變更
    if not no_diff:
        today = datetime.date.today().strftime("%Y-%m-%d")
        git("commit", "-m", f"daily: auto data refresh {today}")
        git("pull", "--rebase", "origin", "main")
        pushed, _ = git("push", "origin", "main")
        log("commit+push: " + ("OK" if pushed else "PUSH FAILED（检查 gh token／网路）"))
    else:
        git("pull", "--rebase", "origin", "main")
        log("no changes, skip commit")
    log("=== daily update end ===")


if __name__ == "__main__":
    main()