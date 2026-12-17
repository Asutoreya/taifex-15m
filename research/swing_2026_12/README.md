# 日線波段規則改進研究（2026-12-17）

只做研究，線上的 swing.py／signals.py／usmkt.py 不會用到這裡的程式。
報告：https://claude.ai/artifact/XciEJ2yPHwng4mdU5fDTcp

基準＝現行規則，40 萬全放台灣帳戶，2018/8/9～2026/12/15，整數口數，含成本：4,927 萬、Sharpe 2.24、最大回檔 −20.2%。
67 筆多單和 signals.py、swing.py 逐筆相同（live_check.py）。

## 怎麼跑
需要 `pip install numpy scipy numba`。在這個資料夾執行，資料都從 repo 讀；截止日固定在 2026-12-15（base.py 的 end、eng.py 的 S1）。

    python live_check.py   # 和線上程式逐筆核對
    python eng.py          # 基準與成本、換月的變化
    python boot.py         # 建議版：區塊重抽、81 組鄰近參數、成本壓力

## 檔案
- 資料與引擎：data.py（讀資料）、base.py（Python 參考版，逐日照規則做）、eng.py（numba 快速引擎，和 base.py 逐日相同）、roll.py → rolls.json（換月價差）、sl.py（0050 部位的各種權重）、zvar.py（z 參數變化，81 組鄰居）
- 診斷：trades_vs_compounding.py（固定口數 vs 複利 vs 正2）、dd_source.py（回檔來源）、etf2.py（用 00631L 實際價格比較微台、正2、混搭）、small.py（小資金的整數口數問題）
- 掃描：risk_frontier.py（槓桿與風險）、exits.py（停損、停利、減碼）、sleeve.py（0050 部位）、filters.py（美股濾網、補倉、放空天數）
- 檢驗：grid.py（38,880 組改動）→ tests.py（PBO、DSR、前後半）→ wf.py（walk-forward）；ood.py、ood2.py（別的市場）；verify.py（偷看未來檢查、第二套程式核對）

## 建議版的參數（eng.run）
`run(mode=1, band=.1, addR=0, lock=0, SW=vs(.01))`：賺錢且實際槓桿低於目標 9 成就補口數；0050 權重＝min(1, 1%÷ATR%)。結果 5,750 萬、Sharpe 2.36、−17.9%。
