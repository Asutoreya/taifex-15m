"""完整備案（日資料）：股市腳（美國／最強幾國）＋黃金＋美元＋美債，各自站上均線才抱，每腳風險一樣。
訊號看當天收盤，隔一天收盤才換（保守）。扣成本：每次買賣 0.15%、每年 0.5% 內扣。美元報酬＝期貨的算法；twd=True 再換成台幣（ETF 的算法）。"""
from lib import *
import sys
RAW = SP + "/raw/"
ld = lambda g, n: clean(rd(f"{RAW}{g}/{n}.csv"))


def px():
    """日資料，美元計。國家：美國掛牌 ETF（還原），更早用當地指數×匯率接上。"""
    D = {}
    fx = {k: rd(f"{RAW}fx/{k}_X.csv", "close") for k in ("JPY", "KRW", "HKD", "INR", "TWD", "CNY")}
    def chain(a, b):
        a, b = a.dropna(), b.dropna(); s = a.index[0]; b0 = b[b.index <= s]
        return a if len(b0) < 50 else pd.concat([b0.iloc[:-1] / b0.iloc[-1] * a.iloc[0], a])
    loc = lambda i, c: (lambda x, f: (x / f.reindex(x.index, method="ffill")).dropna())(ld("idx", i), fx[c])
    D["US"] = ld("etf", "SPY"); D["JP"] = ld("etf", "EWJ"); D["KR"] = chain(ld("etf", "EWY"), loc("KS11", "KRW")); D["CN"] = chain(ld("etf", "FXI"), loc("HSCE", "HKD"))
    D["HK"] = ld("etf", "EWH"); D["IN"] = chain(ld("etf", "INDY"), loc("BSESN", "INR")); D["DE"] = ld("etf", "EWG"); D["GB"] = ld("etf", "EWU"); D["FR"] = ld("etf", "EWQ")
    D["VN"] = ld("etf", "VNM"); D["TW"] = chain(ld("etf", "EWT"), loc("TWII", "TWD")); D["QQQ"] = ld("etf", "QQQ"); D["SMH"] = chain(ld("etf", "SMH"), ld("idx", "SOX"))
    D["金"] = ld("fx", "GC_F"); D["美元"] = ld("fx", "DX_Y_NYB"); D["銅"] = ld("fx", "HG_F"); D["油"] = ld("fx", "CL_F")
    y = rd(f"{RAW}idx/TNX.csv", "close"); y = y.where(y < 20, y / 10)               # 殖利率 %
    r = -(y.diff() / 100) * 8.0 + (y.shift(1) - rd(f"{RAW}idx/IRX.csv", "close").reindex(y.index, method="ffill").shift(1)) / 100 / 252     # 10 年債期貨的近似：存續期 8、扣短率
    D["美債"] = (1 + r.fillna(0)).cumprod(); D["短率"] = rd(f"{RAW}idx/IRX.csv", "close")
    cal = D["US"].index; X = pd.DataFrame({k: v[~v.index.duplicated()].reindex(cal, method="ffill", limit=6) for k, v in D.items()})
    X["TWDUSD"] = 1 / fx["TWD"].reindex(cal, method="ffill"); return X.loc["1998":]


X = px(); RET = X.pct_change(fill_method=None).clip(-.35, .35); CT = [c for c in "US JP KR CN HK IN DE GB FR VN".split()]
CASHY = X["短率"].ffill() / 100 / 252


def sma(s, n): return s.rolling(n, min_periods=int(n * .9)).mean()


def stat(r):
    r = r.dropna(); e = (1 + r).cumprod(); return dict(cagr=(e.iloc[-1] ** (252 / len(r)) - 1) * 100, vol=r.std() * 252 ** .5 * 100, sh=r.mean() / r.std() * 252 ** .5, dd=((e / e.cummax()) - 1).min() * 100)


def rank_pos(n, looks=(63, 126, 252), pool=CT, every=21):
    s = sum((X[pool] / X[pool].shift(l)).rank(axis=1, pct=True) for l in looks); p = (s.rank(axis=1, ascending=False, method="first") <= n).astype(float) / n
    k = np.arange(len(p)) % every == 0; return p.where(pd.Series(k, p.index), np.nan).ffill().fillna(0)


def legs(eq="US", ma=200, prot=("金", "美元", "美債"), n=3, trend=True, pool=CT, looks=(63, 126, 252), every=21, mb=None):
    """每一腳的部位（0～1）和每日報酬。"""
    L = {}; mb = mb or ma
    if eq in X:
        L["股"] = ((X[eq] > sma(X[eq], ma)).astype(float) if trend else pd.Series(1.0, X.index), RET[eq])
    elif eq:
        p = rank_pos(n, looks, pool, every); on = (X[pool] > X[pool].rolling(ma, min_periods=int(ma * .9)).mean()).astype(float) if trend else 1.0; p = p * on
        r = (p.shift(2) * RET[pool].fillna(0)).sum(axis=1); L["股"] = (p, r)
    for k in prot: L[k] = ((X[k] > sma(X[k], mb)).astype(float), RET[k])
    return L


def port(L, tv=.15, cap=3.0, sleeve=None, tc=.0015, fee=.005, start="2001-09"):
    """每腳風險一樣：單腳權重＝1/波動（60 日指數），全部開著的時候合計波動≈tv（用過去 1 年的共變異估）。"""
    R = {}; W = {}; T = 0
    for k, (p, r) in L.items():
        basket = isinstance(p, pd.DataFrame)
        raw = (RET[p.columns].fillna(0) * (1 / p.shape[1])).sum(axis=1) if basket else r
        v = (r if basket else raw).replace(0, np.nan).ewm(span=60, min_periods=40, ignore_na=True).std() * 252 ** .5; v = v.ffill().clip(lower=.04)
        w = 1 / v; s = p.shift(2) if not basket else None
        x = (w.shift(2) * (r if basket else s * r)); R[k] = x; W[k] = w * (p.sum(axis=1) if basket else p)
        q = (p.mul(w, axis=0) if basket else (p * w)); q = q.where(pd.Series(np.arange(len(q)) % 5 == 0, q.index), np.nan).ffill()          # 一週調一次
        T = T + ((q.diff().abs().sum(axis=1)) if basket else q.diff().abs())
    x = pd.DataFrame(R).fillna(0).sum(axis=1); full = pd.DataFrame({k: (1 / (r.replace(0, np.nan).ewm(span=60, min_periods=40, ignore_na=True).std().ffill().clip(lower=.04 / 252 ** .5) * 252 ** .5)).shift(2) * r.fillna(0) for k, (p, r) in L.items()}).sum(axis=1)
    sc = (tv / (full.rolling(252, min_periods=126).std() * 252 ** .5)).shift(2); g = pd.DataFrame(W).sum(axis=1).shift(2) * sc; lim = (cap / g).clip(upper=1).fillna(1)
    y = x * sc * lim - T.shift(1).fillna(0) * sc * lim * tc - g * lim * fee / 252
    return y.loc[start:], (g * lim).loc[start:]


def show(lab, y, g=None):
    s = stat(y); d = [stat(y.loc[a:b]) for a, b in (("2001", "2005"), ("2006", "2010"), ("2011", "2015"), ("2016", "2020"), ("2021", "2026"))]
    tw = X["TW"] * 1; weak = (X["TW"] < sma(X["TW"], 200)).astype(float).shift(1).reindex(y.index).fillna(0) > 0
    print(f"{lab:34s} 年化 {s['cagr']:5.1f} 波動 {s['vol']:4.1f} 夏普 {s['sh']:4.2f} 回檔 {s['dd']:4.0f} ｜每五年 " + " ".join(f"{i['cagr']:5.1f}" for i in d) + f" ｜台股200日線下 {y[weak].mean() * 25200:+5.1f} 上 {y[~weak].mean() * 25200:+5.1f} ｜和台股相關 {np.corrcoef(y, RET['TW'].reindex(y.index).fillna(0))[0, 1]:+.2f}" + (f" ｜平均曝險 {g.mean():.1f} 倍" if g is not None else ""))
    return s


if __name__ == "__main__":
    print(X.apply(lambda c: c.first_valid_index()).to_dict()); P0 = ("金", "美元", "美債")
    print("== 單腳（波動調到 10%）"); [show(k, *port(legs(None, prot=(k,)), .10)) for k in ("金", "美元", "美債", "銅", "油")]; [show("股：" + k, *port(legs(k, prot=()), .10)) for k in ("US", "QQQ", "TW")]; show("股：最強3國", *port(legs("rank", prot=()), .10)); show("股：最強5國", *port(legs("rank", prot=(), n=5), .10))
    print("== 組合（波動 15%）"); show("避險三腳", *port(legs(None), .15)); show("美國＋三腳", *port(legs("US"), .15)); show("最強3國＋三腳", *port(legs("rank"), .15)); show("最強5國＋三腳", *port(legs("rank", n=5), .15)); show("美國＋三腳＋銅油", *port(legs("US", prot=P0 + ("銅", "油")), .15))
    L = legs("US"); L["國"] = legs("rank", prot=())["股"]; show("美國＋最強3國＋三腳", *port(L, .15)); show("股市不看均線：美國＋三腳", *port(legs("US", trend=False), .15))
    print("== 均線天數"); [show(f"最強3國＋三腳 均線{m}", *port(legs("rank", ma=m), .15)) for m in (75, 100, 125, 150, 200, 250)]; [show(f"美國＋三腳 均線{m}", *port(legs("US", ma=m), .15)) for m in (75, 100, 125, 150, 200, 250)]
