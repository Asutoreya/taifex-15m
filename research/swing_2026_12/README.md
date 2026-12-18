# 日線波段規則改進研究（2026-12-17）

只做研究，線上的 swing.py／signals.py／usmkt.py 不會用到這裡的程式。
建議的 5 項已在 2026/12/17 全部上線（main）。上線後的回測改用「線上程式」那一節；下面的「基準」是改之前的規則。
報告：https://claude.ai/artifact/XciEJ2yPHwng4mdU5fDTcp

基準＝現行規則，40 萬全放台灣帳戶，2018/8/9～2026/12/15，整數口數，含成本：4,927 萬、Sharpe 2.24、最大回檔 −20.2%。
67 筆多單和 signals.py、swing.py 逐筆相同（live_check.py）。

## 怎麼跑
需要 `pip install numpy scipy numba`。在這個資料夾執行，資料都從 repo 讀；截止日固定在 2026-12-15（base.py 的 end、eng.py 的 S1）。

    python live_check.py   # 和線上程式逐筆核對
    python eng.py          # 基準與成本、換月的變化
    python boot.py         # 建議版：區塊重抽、81 組鄰近參數、成本壓力

## 上線後：直接用線上程式回測（頁面「日線波段規則」的數字從這裡來）
規則本體是 main 的 tools/signals.py `run_rules()`。這個分支已併入 2026/12/17 的 main；之後要用新資料，就再併一次 main。
測試用的部位都是虛構的；repo 是公開的，不要把自己的部位或資金寫進來。

    python live_backtest.py  # 舊規則→新規則逐項比較（account() 換算微台整數口、00631L 實際價格、0050 權重）
    python live_us.py        # 費半兩倍＋EWT、台指做空 2011 起、實戰追蹤的警戒線基準（signals.HIST）
    python page_data.py      # 產生 page_data.json（曲線、每年、最近交易、81 組鄰近參數）
    python page_notes.py     # 頁面文字裡的其他數字
    python late.py           # 晚幾天進場、等跌回再進
    python z6.py             # z 用 4～7 天的差別
    python agree.py          # swing.py（推播）和 signals.py（頁面）逐筆核對，含補倉、補口數

新規則（40 萬、今天的指數級距、算到 2026/12/17）：6,507 萬、年化 87.9%、Sharpe 2.40、回檔 −17.9%；舊規則 4,313 萬、78.6%、2.25、−20.1%。
page/：頁面原始檔。`python build.py` 組成 index.html；`shot.py`、`scen.py` 用假資料開 Chrome 測各種部位和訊號狀態（要 playwright）。

## 放空能不能抱超過 2 天（2026-12-17，結論：不行，沒加進規則）
ps1.py（回補後逐筆走勢）→ ps2.py（條件與出場的定義）→ ps3.py（2004～2018 樣本外，用現貨外資 z 代替）→ ps4.py（收緊停損；28 年全部交易日）→ ps5.py（兩條件組合、打亂檢定、整個帳戶）→ ps6.py（大波段次數與核對）。

## 進場 z 越大、槓桿越大？（2026-12-18，還沒加進規則）
zl.py（z 分組的 R、加大 vs 同平均槓桿）→ zl2.py（去極端值、81 組鄰近參數、隨機加大對照）→ zl3.py（期貨 z≥2 就不減半）。

## z 看幾天、分散、每 0.1 微調（2026-12-19，線上規則不變）
z56.py（5 天 vs 6 天差在哪幾筆）→ gz.py（同一套簡化模擬：現行／進場分級／出場分級／4～7 天分散）→ gz2.py（4～7 天平均 z；實際口數的 4 份帳戶）。

## 檔案
- 資料與引擎：data.py（讀資料）、base.py（Python 參考版，逐日照規則做）、eng.py（numba 快速引擎，和 base.py 逐日相同）、roll.py → rolls.json（換月價差）、sl.py（0050 部位的各種權重）、zvar.py（z 參數變化，81 組鄰居）
- 診斷：trades_vs_compounding.py（固定口數 vs 複利 vs 正2）、dd_source.py（回檔來源）、etf2.py（用 00631L 實際價格比較微台、正2、混搭）、small.py（小資金的整數口數問題）
- 掃描：risk_frontier.py（槓桿與風險）、exits.py（停損、停利、減碼）、sleeve.py（0050 部位）、filters.py（美股濾網、補倉、放空天數）
- 檢驗：grid.py（38,880 組改動）→ tests.py（PBO、DSR、前後半）→ wf.py（walk-forward）；ood.py、ood2.py（別的市場）；verify.py（偷看未來檢查、第二套程式核對）

## 建議版的參數（eng.run）
`run(mode=1, band=.1, addR=0, lock=0, SW=vs(.01))`：賺錢且實際槓桿低於目標 9 成就補口數；0050 權重＝min(1, 1%÷ATR%)。結果 5,750 萬、Sharpe 2.36、−17.9%。
