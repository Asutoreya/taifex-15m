"""把每個國家都當成「台灣」：自己國家的股市走弱（跌破 10 個月線）時，下個月抱現金、抱自己、抱美國、抱全球平均、抱最強幾國，哪個好。
全部換成自己國家的錢。現金＝自己國家的政策利率（沒有就 0）。只算「下個月」，每個月底重新決定。"""
from combo import *
X = P["xru"].copy()
if "XM" in X:                                            # 歐元國家：有自己的就用自己的
    for c in U:
        if C[c][2] == "XM": X[c] = X[c].fillna(X["XM"]) if c in X else X["XM"]
ix = R.index; FX = X.reindex(ix); fxr = FX.pct_change(fill_method=None)      # 自己國家的錢 ÷ 美元；升＝自己的錢變薄
pol = P["pol"].reindex(ix).ffill(limit=3); H = [c for c in U if c in FX and FX[c].notna().sum() > 200]
S5 = mix(list(G)); MO = G["價格"]; M10 = F["離10月線"][U]; M12 = F["動能12月"][U]
B = [c for c in "US JP KR CN HK IN DE GB FR VN TW".split() if c in U]
nx = R[U].shift(-1)                                      # 下個月美元報酬


def pick(score, pool, home, n, trend):
    """home 不能選；trend：只抱在自己 10 個月線上、而且 12 個月有漲的，不夠就留現金。回傳權重（月×國家）。"""
    cs = [c for c in pool if c != home]; s = score[cs].where(nx[cs].notna() | (nx.index.values[:, None] == nx.index[-1]))
    w = (s.rank(axis=1, ascending=False, method="first") <= n).astype(float) / n
    if trend: w = w.where((M10[cs] > 0) & (M12[cs] > 0), 0.0)
    return w


def run(home, **o):
    w = pick(o["score"], o["pool"], home, o["n"], o["trend"]); f = fxr[home].shift(-1); r = (1 + nx[w.columns]).mul(1 + f, axis=0) - 1
    c = (pol[home] if home in pol else pd.Series(0.0, ix)).fillna(0) / 1200
    return (w * r.fillna(0)).sum(axis=1) + (1 - w.sum(axis=1)) * c


ALT = {"最強3國(價格)": dict(score=MO, pool=U, n=3, trend=False), "最強3國＋趨勢": dict(score=MO, pool=U, n=3, trend=True), "最強5國＋趨勢": dict(score=MO, pool=U, n=5, trend=True),
       "五類合計前3＋趨勢": dict(score=S5, pool=U, n=3, trend=True), "買得到的前3": dict(score=MO, pool=B, n=3, trend=False), "買得到的前3＋趨勢": dict(score=MO, pool=B, n=3, trend=True),
       "買得到的五類前3＋趨勢": dict(score=S5, pool=B, n=3, trend=True)}

if __name__ == "__main__":
    print("國家數", len(H), "沒匯率的", [c for c in U if c not in H])
    rows = {}
    for h in H:
        f = fxr[h]; me = (1 + R[h]) * (1 + f) - 1; e = (1 + me.fillna(0)).cumprod().where(me.notna())
        weak = e < e.rolling(10, min_periods=10).mean(); c = (pol[h] if h in pol else pd.Series(0.0, ix)).fillna(0) / 1200
        d = {"抱自己": me.shift(-1), "現金": c, "美國": (1 + nx["US"]) * (1 + f.shift(-1)) - 1, "全部國家平均": (1 + nx[[x for x in U if x != h]].mean(axis=1)) * (1 + f.shift(-1)) - 1}
        for k, o in ALT.items(): d[k] = run(h, **o)
        d = pd.DataFrame(d); d["weak"] = weak; d["e"] = e; d = d.loc["1998-12":][:-1]; d = d[d["抱自己"].notna()]; rows[h] = d
    pickle.dump(rows, open(SP + "/home.pkl", "wb")); K = [k for k in rows["TW"] if k not in ("weak", "e")]

    def tab(title, m):
        print(f"== {title}：下個月報酬換成每年 %（所有國家平均；括號＝比「現金」多的 t 值，同一個月的國家先平均再算）")
        cash = pd.DataFrame({h: rows[h]["現金"].where(m(rows[h])) for h in rows}).mean(axis=1)
        for k in K:
            x = pd.DataFrame({h: rows[h][k].where(m(rows[h])) for h in rows}).mean(axis=1); g = (x - cash).dropna()
            own = (x - pd.DataFrame({h: rows[h]["抱自己"].where(m(rows[h])) for h in rows}).mean(axis=1)).dropna()
            print(f"  {k:22s} {x.mean() * 1200:+6.1f}  比現金 {g.mean() * 1200:+5.1f} ({nw_t(g, 3):+.1f})  比抱自己 {own.mean() * 1200:+5.1f} ({nw_t(own, 3):+.1f})  " + "分段比現金 " + " ".join(f"{g.loc[a:b].mean() * 1200:+.0f}" for a, b in SEG) + f"  最差一個月 {x.min() * 100:.0f}%")
    tab("自己國家弱（10 個月線下）", lambda d: d["weak"]); tab("自己國家強", lambda d: ~d["weak"])
    wd = lambda d: d["weak"] & (d["e"] / d["e"].shift(12) < 1); tab("弱而且 12 個月是跌的", wd)
