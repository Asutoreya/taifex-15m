"""核對：tools/world.py（正式程式）和 final.py（回測）每個月底選到的市場、有沒有站上 200 日線、淨值是不是一樣。用同一份原始檔。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from final import *
import world as T
S0 = lambda s: {d.strftime("%Y-%m-%d"): float(v) for d, v in s.dropna().items()}
raw = {k: S0(Z[k]) for k in P8}; raw["GOLD"] = S0(Z["金"]); raw["W"] = S0(ld("etf", "ACWI")); raw["_FX"] = S0(TWD); raw["_IR"] = S0(X["短率"])
raw = {k: {d: x for d, x in v.items() if d >= "2000-01-01"} for k, v in raw.items()}; ds, px = T.align(raw); tw, ir = px.pop("_FX"), px.pop("_IR")
H = T.history(ds, px, "2001-06"); y, log, _ = plan(detail=True); L = {d.strftime("%Y-%m-%d"): (h, w) for d, h, w in log}
same = [set(h["picks"]) == set(L[h["date"]][0]) for h in H if h["date"] in L]; on = [set(k for k in h["w"] if k != "BILL") == set({"金": "GOLD", "US*": "US"}.get(k, k) for k in L[h["date"]][1]) for h in H if h["date"] in L]
print("月底數", len(same), "選到的市場一樣", sum(same), "有抱的部位一樣", sum(on)); bad = [(h["date"], h["picks"], L[h["date"]][0]) for h, s in zip([h for h in H if h["date"] in L], same) if not s]; print("不一樣的", bad[:8])
e = T.equity(ds, px, H, tw, ir, 0); a = pd.Series({pd.Timestamp(d): v for d, v in e.items()}); b = (1 + y).cumprod(); n = (a.index[-1] - a.index[0]).days / 365.25
print("淨值（每年）：正式程式 %.2f%%、回測 %.2f%%；最大回檔 %.1f%%、%.1f%%；日報酬相關 %.4f" % ((a.iloc[-1] ** (1 / n) - 1) * 100, stat(y)["cagr"], (a / a.cummax() - 1).min() * 100, stat(y)["dd"], a.pct_change().corr(y.reindex(a.index))))
