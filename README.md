# 量化配置站（0050 × 0050正二 × 現金）

兩台電腦共同維護的規則網頁。上線後＝`https://horace1171.github.io/<repo-name>/`。
即時訊號直接讀 panic-index 站的 `data/panic.json`（跨 repo、唯讀），所以 panic-index 的每日更新管線不動，它也會保持新鮮。

## 檔案結構

- `index.html` — 成品頁（由 scripts\build_page.py 產生，不要手改）
- `teachers.html` — 老師立場與粉絲情緒頁（由 scripts\build_teachers.py 產生，不要手改）
- `scripts\fetch_prices.py` — 抓 0050／00631L／VIX 全史日線到 `data\`（任何有 Python 的機器可跑）
- `scripts\export_teacher_data.py` — 抓 ^TWII 日線＋從 panic-index 的 channels.json 切片留言情緒計數到 `data\`
- `scripts\backtest.py` — 回測＋參數掃描＋消融實驗 → `bt_result.json`
- `scripts\build_page.py` — 產生 `index.html`（頁尾自動蓋「哪台電腦＋何時產生」）
- `scripts\build_teachers.py` — 產生 `teachers.html`（立場內容彙整在腳本內；更新流程＝先更新立場檔→改腳本內容→重跑）
- `data\` — 價格資料 JSON（e0050／e00631L／evix／twii）＋ comments_sentiment.json（留言情緒切片）
- `bt_result.json` — 回測結果（由 backtest.py 產生）

## 重跑流程（任何一台）

```
python scripts\fetch_prices.py      # 更新價格資料（可選）
python scripts\export_teacher_data.py  # 更新 ^TWII 與留言情緒資料（老師立場頁用）
python scripts\backtest.py          # 重跑回測
python scripts\build_page.py        # 重新產生 index.html
python scripts\build_teachers.py    # 重新產生 teachers.html
git add -A && git commit -m "..." && git push
```

## 兩台共同維護規則

每台各自設 git 身分，commit 記錄就會標明哪台送的：

```
git config user.name  "horace-X870E"   # 這台（5090 家用大腦）
git config user.name  "horace-Z790"    # 公司那台
```

頁尾盖章名稱：`scripts\host_label.txt`（本機檔、不進 git）。這台放 `X870E`；另一台放它自己的電腦名。盖章優先序＝`QUANT_HOST` 環境變數 ＞ `host_label.txt` ＞ 電腦名稱。

### 公司那台（Z790）一鍵設定

repo 裡附 `setup_other_machine.cmd`：雙擊就會 clone repo、依那台的電腦名設好 git 身分與盖章標籤。不用另外傳檔案——clone 下來全部都在裡面。手動版＝上面三行 git config＋把電腦名寫進 `scripts\host_label.txt`。

修改規則的正確順序：改 `scripts\backtest.py`（參數）或 `scripts\build_page.py`（文字）→ 重跑 → push。**不要手改 index.html**（下次重跑會被蓋掉）。

## 規則 v1 摘要

- 恐慌加碼：P1（距60日高點≥10%）35/35/30、P2（≥15%）30/45/25、P3（≥20%或≥12%且VIX≥30）25/55/20（0050/正二/現金）；疊加 panic-index 溫度雙確認，閘門達標但溫度<80 → 降一層。
- 高點降槓桿：H1（近高點+VIX≤16+高出年線≥8%）45/15/40、H2（過熱）50/10/40、R（破200日均線）正二歸零 55/0/45。
- 優先序：P3＞P2＞P1＞R＞H2＞H1＞中性。