"""備案回測（台幣、每月底換一次、扣成本）：選哪幾國、要不要趨勢過濾、隨機選國家當對照、鄰近參數。"""
from home import *
twd = fxr["TW"]; ru = (1 + R[U]).mul(1 + twd, axis=0) - 1; nxt = ru.shift(-1)          # 每國下個月台幣報酬
A0, A1 = "1999-12", "2026-10"
FEE, TC = .009, .003             # 每年內扣和追蹤誤差 0.9%；每次買或賣 0.3%（手續費、稅、價差）
POOL = [c for c in B if c != "TW"]; ALLP = [c for c in U if c != "TW"]


def weights(score, pool, n, ma=10, m12=True, trend=True, world=False):
    s = score[pool].where(R[pool].notna()); w = (s.rank(axis=1, ascending=False, method="first") <= n).astype(float) / n
    if trend:
        lv = (1 + R[pool]).cumprod(); ok = lv > lv.rolling(ma, min_periods=ma).mean()
        if m12: ok &= (lv / lv.shift(12) > 1)
        w = w.where(ok, 0.0)
    if world:
        g = (1 + R[ALLP].mean(axis=1)).cumprod(); w = w.mul((g > g.rolling(ma).mean()).astype(float), axis=0)
    return w


def bt(w, lev=1.0, fund=.02):
    """w：月底決定的權重（列＝月底）。回傳每月淨報酬，日期＝報酬那個月的月底。"""
    w = w * lev; r = nxt[w.columns]; g = (w * r.fillna(0)).sum(axis=1); drift = w * (1 + r.fillna(0)); prev = drift.div(1 + g, axis=0).shift(1).fillna(0)
    t = (w - prev).abs().sum(axis=1); x = g - t * TC - w.sum(axis=1) * FEE / 12 - (w.sum(axis=1) - 1).clip(lower=0) * fund / 12
    x = x.loc[A0:A1]; x.index = x.index + pd.offsets.MonthEnd(1); return x, t.loc[A0:A1]


def mom(ls):
    lv = (1 + R[U]).cumprod(); return sum(((lv / lv.shift(l)).rank(axis=1, pct=True)) for l in ls)


e = (1 + ((1 + R["TW"]) * (1 + twd) - 1)).cumprod(); TWK = e < e.rolling(10).mean(); TWK.index = TWK.index + pd.offsets.MonthEnd(1)       # 上個月底台股在 10 個月線下


def rep(lab, x, t=None):
    s = stats(x); w = TWK.reindex(x.index).fillna(False); y = (1 + x).rolling(12).apply(np.prod, raw=True) - 1
    d = [stats(x.loc[a:b]) for a, b in (("2000", "2009"), ("2010", "2018"), ("2019", "2026"))]
    print(f"{lab:26s} 年化 {s['cagr']:5.1f} 波動 {s['vol']:4.1f} 夏普 {s['sh']:4.2f} 回檔 {s['dd']:5.0f} 最差一年 {y.min() * 100:4.0f} ｜分段年化/回檔 " + " ".join(f"{i['cagr']:5.1f}/{i['dd']:4.0f}" for i in d) +
          f" ｜台股弱時每年 {x[w].mean() * 1200:+5.1f} 強時 {x[~w].mean() * 1200:+5.1f}" + (f" ｜每年換手 {t.mean() * 12:.1f} 倍" if t is not None else ""))
    return s


if __name__ == "__main__":
    one = lambda c, tr: weights(pd.DataFrame(1.0, ix, U), [c], 1, trend=tr)
    print("期間", A0, A1, "台股弱的月份", f"{TWK.loc['2000':].mean() * 100:.0f}%")
    rep("台股一直抱", bt(weights(pd.DataFrame(1.0, ix, U), ["TW"], 1, trend=False))[0]); rep("台股＋趨勢", bt(one("TW", True))[0])
    rep("美國一直抱", bt(one("US", False))[0]); rep("美國＋趨勢", bt(one("US", True))[0])
    eq = pd.DataFrame(1 / len(ALLP), ix, ALLP); rep("全球平均一直抱", bt(eq)[0])
    for lab, sc in (("價格動能", MO), ("五類合計", S5), ("價格＋利率＋景氣", mix(["價格", "利率政策", "景氣"]))):
        for pn, p in (("買得到", POOL), ("全部", ALLP)):
            rep(f"{lab}前3 {pn}", *bt(weights(sc, p, 3, trend=False))); rep(f"{lab}前3＋趨勢 {pn}", *bt(weights(sc, p, 3)))
    print("== 鄰近參數（買得到的，＋趨勢）")
    for lab, sc in (("價格動能", MO), ("五類合計", S5)):
        for n in (1, 2, 3, 4, 5):
            for ma in (8, 10, 12): rep(f"{lab} 前{n} 均線{ma}月", *bt(weights(sc, POOL, n, ma)))
    for l in ((1, 3, 6), (3, 6), (6,), (6, 12), (9,), (12,), (3, 6, 9, 12)): rep(f"動能 {l} 前3", *bt(weights(mom(l), POOL, 3)))
    rng = np.random.default_rng(1); Z = []
    for k in range(400):
        s = pd.DataFrame(rng.random((len(ix), len(U))), ix, U)
        s = s.ewm(halflife=3).mean()                       # 換手率和真的差不多
        a = stats(bt(weights(s, POOL, 3))[0]); b = stats(bt(weights(s, ALLP, 3))[0]); Z.append((a["cagr"], a["sh"], a["dd"], b["cagr"], b["sh"], b["dd"]))
    Z = np.array(Z); print("== 隨機選 3 國＋趨勢（400 次）：年化／夏普／回檔 中位數 [5%, 95%]")
    for n, j in (("買得到", 0), ("全部", 3)): print(" ", n, " ".join(f"{np.median(Z[:, j + i]):.2f} [{np.percentile(Z[:, j + i], 5):.2f}, {np.percentile(Z[:, j + i], 95):.2f}]" for i in range(3)))
    for lab, sc in (("價格動能", MO), ("五類合計", S5)):
        for n, p, j in (("買得到", POOL, 0), ("全部", ALLP, 3)):
            s = stats(bt(weights(sc, p, 3))[0]); print(f"  {lab} {n}：年化贏過 {np.mean(Z[:, j] < s['cagr']) * 100:.0f}% 的隨機、夏普贏過 {np.mean(Z[:, j + 1] < s['sh']) * 100:.0f}%")
