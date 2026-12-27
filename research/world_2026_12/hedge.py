"""台灣掛牌的海外 ETF 有沒有匯率避險：每週報酬（台幣）對「當地指數（當地錢）」和「當地錢對台幣」做迴歸。匯率那一項接近 1＝沒避險，接近 0＝有避險。"""
from lib import *
RAW = SP + "/raw/"; fx = lambda c: clean(rd(f"{RAW}fx/{c}_X.csv")); tw = fx("TWD")
def ccy(c): return tw if c == "USD" else (tw / fx(c).reindex(tw.index, method="ffill")) if c not in ("EUR",) else tw * fx("EURUSD").reindex(tw.index, method="ffill")
T = [("00645", "idx/N225", "JPY"), ("00661", "idx/N225", "JPY"), ("00657", "idx/N225", "JPY"), ("00646", "idx/GSPC", "USD"), ("00662", "idx/NDX", "USD"), ("00652", "idx/NSEI", "INR"), ("00885", "etf/VNM", "USD"), ("00709", "idx/STOXX50E", "EUR"), ("00660", "idx/STOXX50E", "EUR"), ("00636", "etf/FXI", "USD"), ("006205", "idx/000001_SS", "CNY")]
if __name__ == "__main__":
    for t, i, c in T:
        import os
        if not os.path.exists(f"{RAW}{i}.csv") or not os.path.exists(f"{RAW}tw/{t}.csv"): print(t, "缺", i); continue
        a = clean(rd(f"{RAW}tw/{t}.csv")); b = clean(rd(f"{RAW}{i}.csv")); f = ccy(c); W = pd.DataFrame({"a": a, "b": b, "f": f}).ffill().loc["2021":].resample("W-WED").last(); L = np.log(W).diff().dropna(); L = L[(L.abs() < .25).all(axis=1)]
        # 台股收盤比當地早／晚：加上前一週指數，避免時差吃掉
        X = np.column_stack([np.ones(len(L) - 1), L["b"].values[1:], L["b"].values[:-1], L["f"].values[1:], L["f"].values[:-1]]); y = L["a"].values[1:]; k, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ k; s = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * e.var())
        print(f"{t} 指數係數 {k[1] + k[2]:.2f}  匯率係數 {k[3] + k[4]:.2f}（±{2 * np.hypot(s[3], s[4]):.2f}） R² {1 - e.var() / y.var():.2f} 週數 {len(y)} 到 {W.index[-1].date()}")
