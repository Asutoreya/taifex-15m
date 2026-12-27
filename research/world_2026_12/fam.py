"""整族參數比較（每月看一次、台幣計、扣成本）：哪些設計真的有差，哪些只是運氣。
股市＝一部分固定抱美國＋一部分抱最強 n 國（換股有緩衝：掉出前 n＋buf 名才換）；各自在 ma 個月線上才抱；金也一樣；沒抱的放美元短債或台幣。"""
from home import *
import itertools
import multi as M
twd = fxr["TW"].copy(); G_ = M.X["金"].resample("ME").last().reindex(ix); SR = M.X["短率"].resample("ME").last().reindex(ix).ffill() / 100
lvU = (1 + R[U]).cumprod().where(R[U].notna()); ALLP = [c for c in U if c != "TW"]; POOL = [c for c in B if c != "TW"]
TWr = (1 + twd).fillna(1)
RU = (1 + R[U]).mul(TWr, axis=0) - 1; RG = G_.pct_change(fill_method=None).add(1).mul(TWr) - 1; RB = (1 + SR.shift(1) / 12) * TWr - 1; RC = pd.Series(.01 / 12, ix)
gl = G_; A0, A1 = "2001-07-31", "2026-11-30"; T0 = ix.get_loc(pd.Timestamp(A0)); T1 = ix.get_loc(pd.Timestamp(A1))


def bt(looks=(3, 6, 12), n=3, ma=10, buf=2, us=.5, gold=.2, park="bill", trend=True, pool=None, tc=.002, fee=.006, score=None, rng=None, lev=1.0, ret=False, home="TW", gtrend=None):
    pool = pool or POOL; cs = list(pool); S = score[cs].values if score is not None else sum((lvU[cs] / lvU[cs].shift(l)).rank(axis=1, pct=True) for l in looks).values
    if rng is not None: S = pd.DataFrame(rng.random((len(ix), len(cs)))).ewm(halflife=4).mean().values * np.where(np.isfinite(S), 1, np.nan)
    on = ((lvU[cs] > lvU[cs].rolling(ma, min_periods=ma).mean()).values if trend else np.isfinite(lvU[cs].values)); uo = (lvU["US"] > lvU["US"].rolling(ma, min_periods=ma).mean()).values if trend else np.ones(len(ix), bool)
    go = (gl > gl.rolling(ma, min_periods=ma).mean()).values if (trend if gtrend is None else gtrend) else gl.notna().values
    f = TWr if home == "TW" else (1 + fxr[home]).fillna(1)
    r = (1 + R[cs]).mul(f, axis=0).values - 1; ru = ((1 + R["US"]) * f - 1).values; rg = ((1 + G_.pct_change(fill_method=None)) * f - 1).values; rb = ((1 + SR.shift(1) / 12) * f - 1).values if park == "bill" else RC.values
    held = []; h = np.zeros(len(cs) + 2); out = []; tt = []
    for t in range(T0, T1):
        s = S[t]; rk = np.argsort(np.argsort(-np.where(np.isfinite(s), s, -9))); held = [i for i in held if rk[i] < n + buf and np.isfinite(s[i])]
        for i in np.argsort(rk):
            if len(held) >= n: break
            if i not in held and np.isfinite(s[i]): held.append(i)
        w = np.zeros(len(cs) + 2); eq = 1 - gold
        for i in held: w[i] = eq * (1 - us) / n * on[t, i]
        w[-2] = eq * us * uo[t]; w[-1] = gold * go[t]; w *= lev
        mv = (np.abs(w - h) > .25 * np.maximum(w, h)) ; g = np.where(mv, w, h); tr = np.abs(g - h).sum()
        x = np.append(np.nan_to_num(r[t + 1]), [ru[t + 1], np.nan_to_num(rg[t + 1])]); c = 1 - g.sum(); e = g @ x + (c * rb[t + 1] if c >= 0 else c * (SR.iloc[t] + .01) / 12) - tr * tc - g.sum() * fee / 12
        out.append(e); tt.append(tr); h = g * (1 + x) / (1 + e)
    y = pd.Series(out, ix[T0 + 1:T1 + 1]); return (y, np.mean(tt) * 12) if ret else y


def rp(lab, y, t=None):
    s = stats(y); d = [stats(y.loc[a:b])["cagr"] for a, b in (("2001", "2005"), ("2006", "2010"), ("2011", "2015"), ("2016", "2020"), ("2021", "2026"))]; e = (1 + RU["TW"]).cumprod(); w = (e < e.rolling(10).mean()).shift(1).reindex(y.index).astype(float).fillna(0) > 0
    print(f"{lab:36s} 年化 {s['cagr']:5.1f} 波動 {s['vol']:4.1f} 夏普 {s['sh']:4.2f} 回檔 {s['dd']:4.0f} ｜每五年 " + " ".join(f"{i:5.1f}" for i in d) + f" ｜台股弱 {y[w].mean() * 1200:+5.1f} 強 {y[~w].mean() * 1200:+5.1f}" + (f" ｜換手 {t:.1f}" if t is not None else "")); return s


if __name__ == "__main__":
    a = pd.DataFrame({"抱": [stats(R[c].dropna())["sh"] for c in U], "過濾": [stats((R[c] * (lvU[c] > lvU[c].rolling(10).mean()).astype(float).shift(1)).loc[R[c].dropna().index[11]:])["sh"] for c in U], "抱DD": [stats(R[c].dropna())["dd"] for c in U], "過濾DD": [stats((R[c] * (lvU[c] > lvU[c].rolling(10).mean()).astype(float).shift(1)).loc[R[c].dropna().index[11]:])["dd"] for c in U],
                      "抱年化": [stats(R[c].dropna())["cagr"] for c in U], "過濾年化": [stats((R[c] * (lvU[c] > lvU[c].rolling(10).mean()).astype(float).shift(1)).loc[R[c].dropna().index[11]:])["cagr"] for c in U]}, index=U)
    print("各國 10 個月線過濾（美元、不含成本），43 國中位：", a.median().round(2).to_dict(), "夏普變好", f"{(a['過濾'] > a['抱']).mean() * 100:.0f}%", "回檔變淺", f"{(a['過濾DD'] > a['抱DD']).mean() * 100:.0f}%")
    rp("台股一直抱", RU["TW"].loc["2001-08":A1]); rp("美國一直抱", RU["US"].loc["2001-08":A1]); rp("金一直抱", RG.loc["2001-08":A1]); rp("美元短債", RB.loc["2001-08":A1]); rp("美國8金2不擇時", bt(us=1, gold=.2, trend=False)); rp("美國6金4不擇時", bt(us=1, gold=.4, trend=False))
    rp("中間設計（預先定的）", *bt(ret=True)); rp("  不看均線", *bt(ret=True, trend=False)); rp("  全部放強國", *bt(ret=True, us=0)); rp("  全部放美國", *bt(ret=True, us=1)); rp("  不放金", *bt(ret=True, gold=0)); rp("  沒抱的放台幣", *bt(ret=True, park="twd")); rp("  五類分數選國家", *bt(ret=True, score=S5)); rp("  43 國裡選", *bt(ret=True, pool=ALLP)); rp("  1.5 倍", *bt(ret=True, lev=1.5)); rp("  2 倍", *bt(ret=True, lev=2))
    rows = []
    for lo, n, ma, buf, us, go, tr in itertools.product(((3, 6, 12), (6, 12), (12,), (6,)), (1, 2, 3, 5), (8, 10, 12), (0, 2), (0, .5, 1), (0, .2, .4), (True, False)):
        if us == 1 and (n != 3 or lo != (6,) or buf): continue
        if not tr and ma != 10: continue
        y = bt(lo, n, ma, buf, us, go, trend=tr); s = stats(y); rows.append(dict(動能=str(lo), 國數=n, 均線=ma, 緩衝=buf, 美國=us, 金=go, 過濾=tr, **{k: s[k] for k in ("cagr", "sh", "dd")}, 前=stats(y.loc[:"2013"])["cagr"], 後=stats(y.loc["2014":])["cagr"]))
    D = pd.DataFrame(rows); D.to_pickle(SP + "/fam.pkl"); print("組數", len(D))
    for k in ("過濾", "美國", "金", "國數", "動能", "均線", "緩衝"): print(D[(D["美國"] < 1) | (k in ("美國", "過濾", "金"))].groupby(k)[["cagr", "sh", "dd", "前", "後"]].median().round(2).to_string())
