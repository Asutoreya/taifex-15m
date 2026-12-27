"""規則每天的報酬拆成環境＋訊號（同 tools/health.py decompose，2018/8～2026/12/23），存 SP/decomp.pkl，給 switch.py 用。用研究分支的 live_backtest 讀資料。"""
import sys, os, pickle, time
SP = os.environ.get("SP", "/tmp/claude-0/s/928989875439/scratchpad"); RS = SP + "/rs/research/swing_2026_12"
sys.path.insert(0, RS); os.chdir(RS); t0 = time.time()
from live_backtest import *
import health as H
P2, P3 = "2018-08-20", "2026-12-23"; fnew, onew = foreign.load(R + "data/foreign.csv"), opt_foreign.load(R + "data/opt_foreign.csv")
TX = S.add_ma([dict(b) for b in TX], 200, "ma200"); FL = H.filters(TX, SPX, SOX, VIX)
if __name__ == "__main__":
    x = H.decompose(TX, ES, FL["all"], fnew, onew, P2, P3); pickle.dump({k: x[k] for k in ("dates", "rule", "env", "nb", "fakes")}, open(SP + "/decomp.pkl", "wb")); print("done", round(time.time() - t0), "s", len(x["dates"]), len(x["fakes"]))
