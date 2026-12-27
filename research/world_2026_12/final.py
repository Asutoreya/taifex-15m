"""備案定案版（日資料、每月底決定、隔一個交易日收盤換）：
美國 40%＋最強 3 個市場 40%（8 個買得到的市場裡選，含台灣；掉出前 5 名才換）＋黃金 20%；每一份都要站在自己的 10 個月線（200 日）上，沒站上的那份放美元短債。和目標差不到四分之三份（定案一份 13.3%，也就是 10 個百分點）的不動。
台幣計、扣成本（每次買賣 0.2%；每年：美國 1.2%、其他市場 1.6%、黃金 0.5%、美元短債 0.4%，照台灣掛牌 ETF 實際落後的幅度抓）。"""
from multi import *
from design import daily_fx, TWD, FXR, BILL, tb
Z = X.copy(); loc = lambda i, a: (lambda x, f: (x / f.reindex(x.index, method="ffill")).dropna())(ld("idx", i), daily_fx(a))


def ch(a, b):
    a, b = a.dropna(), b.dropna(); s = a.index[0]; b0 = b[b.index <= s]; return a if len(b0) < 50 else pd.concat([b0.iloc[:-1] / b0.iloc[-1] * a.iloc[0], a])


cal = X.index; al = lambda s: s[~s.index.duplicated()].reindex(cal, method="ffill", limit=6)
Z["KR"] = al(ch(ld("etf", "EWY"), loc("KS11", "KR"))); Z["IN"] = al(ch(ld("etf", "INDY"), loc("BSESN", "IN"))); Z["CN"] = al(ch(ld("etf", "FXI"), loc("HSCE", "HK"))); Z["TW"] = al(ch(ld("etf", "EWT"), loc("TWII", "TW"))); Z["EU"] = al(ld("etf", "EZU"))
P8 = ["US", "JP", "KR", "CN", "IN", "VN", "EU", "TW"]; RT = {k: (1 + Z[k].pct_change(fill_method=None).fillna(0).clip(-.35, .35)).values * (1 + FXR.values) - 1 for k in P8 + ["金", "QQQ"]}
rb = BILL.fillna(0).values; bor = (tb + .01 / 252).fillna(0).values; ME = [i for i in range(len(cal) - 1) if cal[i].month != cal[i + 1].month]        # 每月最後一個交易日（最後一個月還沒走完不算）


def feat(cs, looks, ma):
    V = Z[cs]; s = sum((V / V.shift(l)).rank(axis=1, pct=True) for l in looks) + 1e-6 * (V / V.shift(sorted(looks)[len(looks) // 2])).rank(axis=1, pct=True); s = s.where(V.shift(max(looks)).notna()); on = V > V.rolling(ma, min_periods=int(ma * .95)).mean(); return s.values, on.values


FEES = {"US": .012, "金": .005}


def plan(cs=P8, looks=(63, 126, 252), n=3, buf=2, ma=200, us=.4, rot=.4, gold=.2, lev=1.0, trend=True, tc=.002, fee=None, start="2001-06", rng=None, core="US", detail=False, lag=1, score=None, usd=False):
    s, on = feat(cs, looks, ma); g1, o1 = feat([core, "金"], (1,), ma); keys = cs + [core + "*", "金"]; RM = np.column_stack([RT[c] for c in cs] + [RT[core], RT["金"]])
    if score is not None: s = score
    if rng is not None: q = pd.DataFrame(rng.random((len(ME), len(cs)))).ewm(halflife=4).mean().values; s = s.copy(); s[ME] = np.where(np.isfinite(s[ME]), q, np.nan)
    i0 = next(k for k, i in enumerate(ME) if cal[i] >= pd.Timestamp(start)); fv = np.array([FEES.get(k.strip("*"), .016) if fee is None else fee for k in keys]); v = 1.0; out = np.full(len(cal), np.nan); h = np.zeros(len(keys)); held = []; log = []; TT = 0
    for k in range(i0, len(ME)):
        i = ME[k]; a = i + lag; b = ME[k + 1] + lag if k + 1 < len(ME) else len(cal) - 1; x = s[i]; r = np.argsort(np.argsort(-np.where(np.isfinite(x), x, -9))); held = [j for j in held if r[j] < n + buf and np.isfinite(x[j])]
        for j in np.argsort(r):
            if len(held) >= n: break
            if j not in held and np.isfinite(x[j]): held.append(int(j))
        w = np.zeros(len(keys))
        for j in held: w[j] = rot / n * (on[i, j] if trend else 1)
        w[-2] = us * (o1[i, 0] if trend else 1); w[-1] = gold * (o1[i, 1] if trend else 1); w *= lev; mv = np.abs(w - h) > (.75 * rot / n if rot else .10) * lev; g = np.where(mv, w, h); tr = np.abs(g - h).sum(); TT += tr; v *= 1 - tr * tc
        c = 1 - g.sum(); cr = np.cumprod(1 + RM[a + 1:b + 1], axis=0); cc = np.cumprod(1 + (rb if c >= 0 else bor)[a + 1:b + 1]); path = cr @ g + c * cc - (g @ fv + max(c, 0) * .004) / 252 * np.arange(1, b - a + 1); out[a + 1:b + 1] = v * path
        log.append((cal[i], [cs[j] for j in held], {keys[j]: round(float(g[j]), 3) for j in range(len(keys)) if g[j] > 0})); h = g * cr[-1] / path[-1] if len(path) else g; v = out[b] if b > a else v
    y = pd.Series(out, cal).dropna(); y = y.pct_change().fillna(y.iloc[0] - 1); return (y, log, TT / max(1, len(ME) - i0) * 12) if detail else y


WK = ((Z["TW"] * TWD) < (Z["TW"] * TWD).rolling(200).mean()).astype(float).shift(1).fillna(0) > 0
EP = {"2002": ("2002-04-20", "2002-10-10"), "2008": ("2007-10-29", "2008-11-20"), "2011": ("2011-01-28", "2011-12-19"), "2015": ("2015-04-27", "2015-08-24"), "2018": ("2018-10-01", "2018-10-25"), "2020": ("2020-01-14", "2020-03-19"), "2022": ("2022-01-04", "2022-10-25"), "2024/11～": ("2024-11-08", "2025-04-09"), "2026/10～": ("2026-10-06", "2026-12-24")}


def rep(lab, y, t=None):
    s = stat(y); d = [stat(y.loc[a:b])["cagr"] for a, b in (("2001", "2005"), ("2006", "2010"), ("2011", "2015"), ("2016", "2020"), ("2021", "2026"))]; w = WK.reindex(y.index); r1 = (1 + y).rolling(252).apply(np.prod, raw=True) - 1
    print(f"{lab:32s} 年化 {s['cagr']:5.1f} 波動 {s['vol']:4.1f} 夏普 {s['sh']:4.2f} 回檔 {s['dd']:4.0f} 最差一年 {r1.min() * 100:4.0f} ｜每五年 " + " ".join(f"{i:5.1f}" for i in d) + f" ｜台股大跌時 " + " ".join(f"{((1 + y.loc[a:b]).prod() - 1) * 100:+.0f}" for a, b in EP.values()) + (f" ｜換手 {t:.1f}" if t is not None else "")); return s


if __name__ == "__main__":
    print("台股大跌：", " ".join(EP)); S = "2001-07"; hold = lambda k: pd.Series(RT[k], cal).loc[S:]
    rep("台股一直抱", hold("TW")); rep("美國一直抱", hold("US")); rep("那斯達克一直抱", hold("QQQ")); rep("黃金一直抱", hold("金")); rep("美元短債", BILL.loc[S:])
    y, log, t = plan(detail=True); rep("★ 定案 4:4:2", y, t); [rep(f"  {l} 倍", *plan(lev=l, detail=True)[::2]) for l in (1.5, 2)]
    for lab, kw in (("不看均線", dict(trend=False)), ("美國 80 金 20", dict(us=.8, rot=0)), ("強國 80 金 20", dict(us=0, rot=.8)), ("美國 50 強國 50", dict(us=.5, rot=.5, gold=0)), ("美國 60 金 40", dict(us=.6, rot=0, gold=.4)), ("候選不含台灣", dict(cs=[c for c in P8 if c != "TW"])), ("候選不含美國", dict(cs=[c for c in P8 if c != "US"])), ("核心改那斯達克", dict(core="QQQ")), ("成本更高", dict(tc=.005, fee=.02)), ("晚 5 天才換", dict(lag=5))): rep(lab, *plan(detail=True, **kw)[::2])
    print("== 最近 8 次月底"); [print(d.date(), h, w) for d, h, w in log[-8:]]
    y.to_pickle(SP + "/planb_daily.pkl"); plan(lev=1.5).to_pickle(SP + "/planb_daily15.pkl")
