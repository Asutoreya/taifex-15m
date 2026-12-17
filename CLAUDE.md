# 給 Claude 的專案說明

這個 repo 只做一件事：每天把期交所公開的台指期每筆成交資料合成 15 分K／1 小時K，給使用者的「均線型態交易日誌」用。

- `fetch.py`：下載、選近月、合成K線、算均線。夜盤屬於下一個交易日，程式會換回實際日曆時間。
- `analyze.py`：型態偵測。型態名稱必須和交易日誌（claude.ai artifact「均線型態交易日誌」）裡的名稱一字不差。
- GitHub Actions（`.github/workflows/update.yml`）負責排程；Claude 的雲端環境連不到期交所，只能讀這個 repo 的產出。
- `intraday.py`：盤中用期交所行情資訊網 getChartData1M（1 分K）補當天未收盤的 15 分K，輸出 data/intraday.json（`.github/workflows/intraday.yml`，交易時段每 15 分鐘）。測試：`python tests/test_intraday.py`。
- `nq.py`：小那（MNQ=F，Yahoo Finance，約延遲 10 分鐘）15 分K，均線與型態判斷和台指相同，輸出 data/nq.json；和 intraday.py 同一個 workflow。測試：`python tests/test_nq.py`。
- 資料讀取網址：https://raw.githubusercontent.com/Asutoreya/taifex-15m/main/data/latest.json
- 改程式後在本機用假資料測試再推；推上去會自動跑一次 Actions。
- `tools/bars_delta.py`：交易日誌互動K線圖用。輸出頁面已存最後一根（`--since15/--since60`）之後的 15分K／1小時K，每根一個字串 `YYYYMMDDHHMM,o,h,l,c,v[,1]`（`,1`＝沒走完）；不給 since 就輸出最後 360／300 根。技術面任務把輸出原樣寫進 meta/tech 的 `tech.newBars`，頁面自己併進 meta/bars15、meta/bars60。測試：`python tests/test_bars_delta.py`。
- `foreign.py`：外資期貨淨未平倉方向濾網（台指期＋小台/4，5 日變化 ÷ 近 60 日標準差＝z；z≥1.5 偏多、≤−1.5 偏空）。資料 FinMind（備援期交所），累積在 data/foreign.csv，輸出 data/foreign.json；fetch.py／intraday.py 放進 latest.json／intraday.json 的 `foreign`，tech_brief 帶 `foreign`／`foreignSignal`，notify 方向相反時加 ⚠。研究依據在 tools/trend_flow.py、tools/flow_robust.py。測試：`python tests/test_foreign.py`。
- `opt_foreign.py`：外資台指選擇權淨部位 z（買權淨未平倉金額−賣權淨，FinMind TXO；算法同 foreign.py），累積 data/opt_foreign.csv（起始 data/research/opt_inst.csv），輸出 data/opt_foreign.json。z≥+1.5 且台指收盤在 60 日線上時台指做多也進場（swing.py 用 tx_1d.csv 補長算 ma60、signals.py txLong）；費半不用（回測變差）。測試：`python tests/test_opt_foreign.py`。
- `tools/swing.py`：日線波段（外資期貨 z≥+1.5，或選擇權 z≥+1.5 且在季線上且期貨 z>−1.5，隔天開盤做多，初始停損 −2×ATR20，移動停損＝進場後最高 −3×ATR20，z≤−1.5 隔天開盤出場；口數上限 2.5 倍且停損一次≤資金 15%；美股濾網減半的單，收盤停損≥成本且賺≥+1R 隔天開盤補滿，只補一次）。日K由 tx_15m.csv 日盤合成，狀態 data/swing_state.json，輸出 data/swing.json；update.yml 收盤後跑、ntfy 推播（vars.NOTIFY_LIVE=1、vars.SWING_CAPITAL 資金）。測試：`python tests/test_swing.py`。
- `tools/signals.py`：「日線波段規則」artifact 的資料：台指做多、費半兩倍做多（外資 z≥+1.5 或美國散戶 CFTC 那斯達克 NonRept 2 週 z≤−1.5）、台指做空（散戶 z≥+1.5 且台指在 60 日線下），停損 2ATR／移動 3ATR。每次從 LIVE_START 空手重跑規則（不存部位），輸出 data/signals.json；費半與做空的進出場推播。空手部位：兩帳戶沒部位且 0050（還原）在 60 日線上 → 台灣抱 0050、美國抱 EWT（`sleeves`，0050 日K data/etf_0050.csv）；`txBars` 給頁面算使用者自填部位的停損；`postShort`：台指多單因外資 z≤−1.5 出場時同一開盤放空 2 天（pending/hold/cover/done，推播）。費半工具改用 USD（2 倍半導體 ETF）。費半日K data/sox_1d.csv（Yahoo）、CFTC data/cftc_nq.csv、台指日K data/tx_1d.csv。測試：`python tests/test_signals.py`。
- `tools/usmkt.py`：台指做多的美股濾網（2026/12 研究「波段規則總體檢」）。訊號日看台股日期前最後一個美股收盤：標普 500 二十天跌超過 5% → 不進場；否則費半距 200 日線不到 +10% → 口數減半（swing.py 推播口數、signals.py 的 `size`、`usFilter`、`systems.txLong.skipped`）。資料缺就不套用。日K data/spx_1d.csv、data/sox_1d.csv（update.yml 在 swing.py 前抓）。測試：`python tests/test_usmkt.py`。
- `tools/mypos.py`：使用者自己的台指部位提醒（不在規則裡的單）。部位在 repo secret `MY_POS`（repo 與 Actions 紀錄公開，用 secret 才會遮掉；紀錄只印標題，狀態檔只存雜湊），沒設就讀 data/my_pos.json（`{"dir":1,"mul":10,"qty":1,"px":30000,"date":"2026-01-05"}`，出場後刪掉）。停損算法同頁面「我自己的台指部位」（初始 ∓2ATR，之後進場後極值 ∓3ATR，日K用 signals.json 的 txBars）；`daily`（update.yml 收盤後）每天推一次狀態，`intraday`（intraday-loop 每 3 分鐘）碰停損、離停損 <0.3ATR、外資 z 轉向時推一次。狀態 data/mypos_state.json。測試：`python tests/test_mypos.py`。
- `tools/fair.py`：台股每日公道價（合理本益比×未來 12 個月 EPS；本益比由 2016～2025 平均 17.06 倍、10 年債 2.69% 出發，依美國 10 年債與「反映比例」p=1／0.5／0 調整）。指數 ^TWII、10 年債 ^TNX（Yahoo，data/twii_1d.csv、tnx_1d.csv），EPS 市場預估在 data/fair_inputs.json（頁面優先用 artifact 資料庫 live/eps，每週排程上網更新）。輸出 data/fair.json，signals.py 帶進 signals.json 的 `fair`。測試：`python tests/test_fair.py`。
- signals.py 的台指做多另有 `gap`（開盤跳空監測：訊號日收盤→進場開盤，ATR 單位，最近 8 筆平均 vs 回測 +0.13±0.64/√n，且進場後報酬差 → warn 推播）。
