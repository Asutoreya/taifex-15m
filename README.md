# taifex-15m

台指期（TX 近月）15 分K／1 小時K，每天自動從臺灣期貨交易所公開的
「[前30個交易日期貨每筆成交資料](https://www.taifex.com.tw/cht/3/dlFutPrevious30DaysSalesData)」合成，
不需要券商帳號或 API 金鑰。

| 檔案 | 內容 |
|---|---|
| `data/tx_15m.csv` | 15 分K＋5/20/60/120/200/240MA（夜盤、日盤連續） |
| `data/tx_60m.csv` | 1 小時K（日盤 08:45 起算、夜盤 15:00 起算） |
| `data/latest.json` | 最新一根K的均線位置、支撐壓力、1小時方向、交易日誌各型態是否成立 |
| `data/bars/*.csv` | 每個交易日的 15 分K（期交所只保留 30 天，這裡會一直累積） |

更新時間（GitHub Actions，可能延遲 10–30 分鐘）：台北 05:30（含前一晚夜盤）、16:50（含當天日盤）。
這是收盤後的完整資料，不是盤中即時報價。

## 盤中即時（data/intraday.json）

`intraday.py` 在交易時段每 15 分鐘（GitHub 排程，常延遲 5–30 分鐘）從
[期交所行情資訊網](https://mis.taifex.com.tw/futures/) 的 1 分K 合成當天還沒收盤的 15 分K，
接在 data/bars 的歷史後面重算均線、1 小時方向、型態，格式和 latest.json 相同，另有 `intraday` 欄位：

| 欄位 | 意思 |
|---|---|
| `asOf` | 抓資料的台北時間 |
| `barsAdded` / `firstAdded` | 補上幾根（歷史還沒有的）K、從哪一根開始 |
| `lastBarPartial` | 最後一根還沒走完；型態只用走完的K判斷，均線位置含最新價 |

讀取網址：https://raw.githubusercontent.com/Asutoreya/taifex-15m/main/data/intraday.json
（raw 網址有約 5 分鐘快取）。測試：`python tests/test_intraday.py`

- 近月判斷：每個盤別取成交量最大的一般月份契約（結算日自動換月），排除週契約與價差單。
- 成交量：期交所的成交數量是買賣合計，這裡已除以 2。

手動更新：GitHub 上 Actions → 更新台指期K線 → Run workflow。
