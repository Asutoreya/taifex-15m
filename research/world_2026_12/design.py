"""備案的實際版本：台幣計、每天看均線、每月重排強國，用買得到的東西。
股（美國／最強幾國）、金、美債（20 年以上，00679B 那種）各自在 200 日線上才抱；沒抱的錢放美元短債（00864B 那種）或台幣現金。
sizing：每腳風險一樣（60 日波動），合計波動目標 tv，總曝險不超過 cap；超過 1 倍的部分付短率＋1%。成本：每次買賣 0.3%（ETF），每年內扣 0.5%。"""
from multi import *
import zipfile


def daily_fx(area):
    f = SP + f"/fxd_{area}.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    z = zipfile.ZipFile(RAW + "bis/WS_XRU.zip"); d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False)
    for a in ("TW", "KR", "IN", "HK", "CN", "JP", "XM", "GB"):
        x = d[(d["FREQ"] == "D") & (d["REF_AREA"] == a)]
        x = x.iloc[:, [i for i, c in enumerate(x.columns) if len(c) == 10 and c[:2] in ("19", "20")]].T.iloc[:, 0].apply(pd.to_numeric, errors="coerce").dropna()
        x.index = pd.to_datetime(x.index); x.to_pickle(SP + f"/fxd_{a}.pkl")
    return pd.read_pickle(f)


a, b = daily_fx("TW"), rd(f"{RAW}fx/TWD_X.csv", "close"); b = b[(b > 20) & (b < 45)]
TWD = pd.concat([a, b[b.index > a.index[-1]]]).reindex(X.index, method="ffill"); FXR = TWD.pct_change().fillna(0).clip(-.04, .04)
tb = X["短率"].ffill().clip(lower=0) / 100 / 252
D20 = X["美債"].index; y10 = rd(f"{RAW}idx/TNX.csv", "close"); y10 = y10.where(y10 < 20, y10 / 10).reindex(X.index, method="ffill")
bond = (y10.shift(1) / 100 / 252 - (y10.diff() / 100) * 15.0)                       # 20 年以上美債 ETF 的近似（存續期約 15～16）
tl = RET_TLT = ld("etf", "TLT").reindex(X.index, method="ffill").pct_change(fill_method=None); bond = tl.where(tl.notna(), bond)
U_ = {"金": RET["金"].fillna(0), "長債": bond.fillna(0), "美國": RET["US"].fillna(0), "那指": RET["QQQ"].fillna(0)}
PX = {"金": X["金"], "長債": (1 + bond.fillna(0)).cumprod(), "美國": X["US"], "那指": X["QQQ"]}
tw_ = lambda r: (1 + r) * (1 + FXR) - 1                                                  # 換成台幣
BILL = tw_(tb); CASH = pd.Series(.01 / 252, X.index)


def vol(r): return (r.replace(0, np.nan).ewm(span=60, min_periods=40, ignore_na=True).std().ffill() * 252 ** .5).clip(lower=.03)


def plan(eq=("美國", "強國"), prot=("金", "長債"), n=3, ma=200, tv=.12, cap=1.0, park="bill", tc=.003, fee=.005, pool=None, looks=(63, 126, 252), score=None, start="2001-07", trend=True, equal=False, every=21, detail=False, on_twd=False):
    pool = pool or CT; W = {}; R = {}
    for k in list(eq) + list(prot):
        if k == "強國":
            p = rank_pos(n, looks, pool, every) if score is None else score
            if trend: p = p * (X[pool] > X[pool].rolling(ma, min_periods=int(ma * .9)).mean())
            r = pd.DataFrame({c: tw_(RET[c].fillna(0)) for c in pool}); v = vol(r[pool].mean(axis=1))
            for c in pool: W["國:" + c] = p[c] / v; R["國:" + c] = r[c]
        else:
            q = PX[k] * (TWD if on_twd else 1); on = (q > sma(q, ma)).astype(float) if trend else 1.0; r = tw_(U_[k]); W[k] = on / vol(r); R[k] = r
    W, R = pd.DataFrame(W), pd.DataFrame(R)
    if equal: W = W.apply(np.sign) if False else W.mul(0).where(W <= 0, 1.0 / (len(eq) + len(prot))); 
    if equal:
        for c in [c for c in W if c.startswith("國:")]: W[c] /= n
        sc = 1.0
    else:
        full = pd.DataFrame({k: tw_(U_[k]) / vol(tw_(U_[k])) if k != "強國" else pd.DataFrame({c: tw_(RET[c].fillna(0)) for c in pool}).mean(axis=1) / vol(pd.DataFrame({c: tw_(RET[c].fillna(0)) for c in pool}).mean(axis=1)) for k in list(eq) + list(prot)}).sum(axis=1)
        sc = tv / (full.rolling(252, min_periods=120).std() * 252 ** .5)
    W = W.mul(sc, axis=0) if not equal else W
    s = W.sum(axis=1); W = W.mul((cap / s).clip(upper=1).fillna(0), axis=0)
    # 每天看開關，但只有開關變了、或權重差 25% 以上才動
    A = W.shift(1).fillna(0).values; H = np.zeros_like(A); h = np.zeros(A.shape[1]); T = np.zeros(len(A)); rv = R.fillna(0).values; pr = (BILL if park == "bill" else CASH).reindex(R.index).fillna(0).values; bor = (tb + .01 / 252).values; out = np.zeros(len(A))
    for i in range(len(A)):
        t = A[i]; mv = (np.abs(t - h) > np.maximum(.25 * np.maximum(t, h), .01)) | ((t == 0) & (h > 0)); g = np.where(mv, t, h); T[i] = np.abs(g - h).sum(); H[i] = g
        e = g @ rv[i] + max(0, 1 - g.sum()) * pr[i] - max(0, g.sum() - 1) * bor[i] - T[i] * tc - g.sum() * fee / 252; out[i] = e; h = g * (1 + rv[i]) / (1 + e)
    y = pd.Series(out, R.index).loc[start:]
    return (y, pd.DataFrame(H, R.index, R.columns).loc[start:], pd.Series(T, R.index).loc[start:]) if detail else y


TWX = (X["TW"] * TWD); WEAKD = (TWX < sma(TWX, 200)).astype(float).shift(1).fillna(0) > 0
EP = {"2000泡沫後": ("2001-07", "2002-10"), "2008": ("2007-10", "2008-11"), "2011": ("2011-04", "2011-12"), "2015": ("2015-04", "2016-01"), "2018Q4": ("2018-09", "2018-12"), "2020Q1": ("2020-01-15", "2020-03-20"), "2022": ("2022-01", "2022-10"), "2025春": ("2024-11", "2025-04-10"), "2026Q4": ("2026-10-06", "2026-12-23")}


def rep(lab, y, sub=True):
    s = stat(y); d = [stat(y.loc[a:b])["cagr"] for a, b in (("2001", "2005"), ("2006", "2010"), ("2011", "2015"), ("2016", "2020"), ("2021", "2026"))]; w = WEAKD.reindex(y.index)
    ep = " ".join(f"{((1 + y.loc[a:b]).prod() - 1) * 100:+.0f}" for a, b in EP.values()) if sub else ""
    print(f"{lab:30s} 年化 {s['cagr']:5.1f} 波動 {s['vol']:4.1f} 夏普 {s['sh']:4.2f} 回檔 {s['dd']:4.0f} ｜每五年 " + " ".join(f"{i:5.1f}" for i in d) + f" ｜台股200日線下 {y[w].mean() * 25200:+5.1f} 上 {y[~w].mean() * 25200:+5.1f} ｜各次台股大跌 {ep}"); return s


if __name__ == "__main__":
    print("台股大跌的段落：", " ".join(EP)); S = "2001-07"
    rep("台股一直抱（EWT 台幣）", tw_(RET["TW"].fillna(0)).loc[S:]); rep("美國一直抱", tw_(U_["美國"]).loc[S:]); rep("黃金一直抱", tw_(U_["金"]).loc[S:]); rep("美元短債", BILL.loc[S:])
    print("== 不開槓桿（最多 1 倍）")
    for lab, kw in (("只有美國", dict(eq=("美國",), prot=())), ("只有強國3", dict(eq=("強國",), prot=())), ("美國＋金", dict(eq=("美國",), prot=("金",))), ("美國＋金＋長債", dict(eq=("美國",))), ("強國＋金＋長債", dict(eq=("強國",))), ("美國＋強國＋金", dict(prot=("金",))), ("美國＋強國＋金＋長債", dict())):
        rep(lab, plan(tv=.25, **kw)); rep(lab + "（均分）", plan(equal=True, **kw))
    print("== 開到 2 倍、波動 15%／20%"); [rep(f"美國＋強國＋金＋長債 {int(t * 100)}%", plan(tv=t, cap=2)) for t in (.10, .15, .20)]; rep("美國＋強國＋金 15%", plan(prot=("金",), tv=.15, cap=2)); rep("沒抱的放台幣", plan(park="twd", tv=.25)); rep("均線用台幣價格", plan(on_twd=True, tv=.25))
