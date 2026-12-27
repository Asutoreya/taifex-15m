"""規則失效時，什麼條件切到備案最划算：台灣（60 份）、日本、香港、中國、韓國（各 24 份）2001/7～2026 真的行情＋沒用的外資訊號；備案用同一天的真報酬，換成各自的錢。每 21 天檢查一次換不換。"""
from trig import *
from design import daily_fx, FXR


@njit
def pol(r, b, p, up, kind, line=-.25, red=.4, cost=.005, step=21):
    n = len(r); f = 1.; v = 1.; pk = 1.; mx = 0.; lr = np.cumsum(np.log1p(r)); lb = np.cumsum(np.log1p(b)); pe = 0.; out = np.empty(n); tb = 0.; sw = 0; tr = False
    for t in range(n):
        if t > 0:
            pe = max(pe, lr[t - 1]); dd = np.exp(lr[t - 1] - pe) - 1; q = p[t - 1]
            if (q < red and kind != 6) or (dd <= line and kind != 7): tr = True
            elif q >= .6 and dd > line + .10: tr = False
        g = f
        if t % step == 0 and t > 0:
            u = up[t - 1]; g = 1.
            if kind == 1 and tr: g = 0.
            elif kind in (2, 6, 7) and tr and not u: g = 0.
            elif kind == 3 and tr: g = 1. if (t > 252 and lr[t - 1] - lr[t - 253] > lb[t - 1] - lb[t - 253]) else 0.
            elif kind == 4 and tr: g = .5
            elif kind == 5 and not u: g = 0.
            elif kind == 8 and tr: g = 1. if u and t > 126 and lr[t - 1] > lr[t - 127] else 0.
            elif kind == 9 and tr: g = 1. if (t > 126 and lr[t - 1] - lr[t - 127] > lb[t - 1] - lb[t - 127]) else 0.
        x = g * r[t] + (1 - g) * b[t] - abs(g - f) * cost; sw += abs(g - f) > 0; f = g; v *= 1 + x; out[t] = x; tb += g < .75
    return out, tb / n, sw


KIND = {"硬撐": 0, "紅燈或−25% 就換": 1, "紅燈或−25%，而且指數在200日線下": 2, "只看−25%＋200日線下": 6, "只看紅燈＋200日線下": 7, "紅燈或−25% → 近12月誰強做誰": 3, "紅燈或−25% → 近6月誰強做誰": 9, "紅燈或−25% → 線上且近6月有賺才做規則": 8, "紅燈或−25% → 各半": 4, "不管訊號，200日線下就換": 5}


def load():
    pbt = pd.read_pickle(SP + "/planb_daily.pkl"); O = {}
    x, F, bars = pickle.load(open(SP + "/ep1.pkl", "rb")); tx = pd.Series({pd.Timestamp(a): c for a, c in bars}); d = pd.to_datetime(F[0]["d"]); O["台灣"] = (d, np.array([f["r10"] for f in F]), tx.reindex(d).values, tx.rolling(200).mean().reindex(d).values, None)
    for k, v in pickle.load(open(SP + "/decl.pkl", "rb")).items(): O[k] = (pd.to_datetime(v["d"]), v["F"], np.array(v["c"], float), np.array([y or np.nan for y in v["ma200"]], float), {"日本": "JP", "香港": "HK", "中國": "CN", "韓國": "KR"}[k])
    R = {}
    for k, (d, F, c, ma, a) in O.items():
        q = (1 + pbt) / (1 + FXR.reindex(pbt.index)) - 1 if a else pbt; e = (1 + q).cumprod()
        if a: fx = daily_fx(a); e = (e * fx.reindex(e.index, method="ffill"))
        e = e.reindex(e.index.union(d)).ffill().reindex(d); m = d >= "2001-07-05"; b = e.pct_change().fillna(0).values; n60 = len(F); M = F.mean(axis=0)
        P = np.array([conf(F[j] - (M * n60 - F[j]) / (n60 - 1), .9, 1.1, .1, .1) for j in range(n60)]); R[k] = (d[m], F[:, m], b[m], P[:, m], (c > ma)[m], c[m])
    return R


if __name__ == "__main__":
    A = load(); ann = lambda r: (np.prod(1 + r) ** (252 / len(r)) - 1) * 100
    for k, (d, F, b, P, up, c) in A.items(): print(f"{k}：指數每年 {((c[-1] / c[0]) ** (252 / len(c)) - 1) * 100:.1f}%、備案（換成當地錢）每年 {ann(b):.1f}% 回檔 {mdd(b):.0f}%、{d[0].date()}～{d[-1].date()}")
    print("每格＝整段每年中位／回檔中位／在備案的時間"); print(f"{'':28s}" + " | ".join(f"{k:14s}" for k in A) + " | 五個市場平均"); RES = {}
    for nm, kd in KIND.items():
        o = []; z0 = []
        for k, (d, F, b, P, up, c) in A.items():
            z = [pol(F[j], b, P[j], up, kd) for j in range(len(F))]; RES[nm, k] = [q[0] for q in z]; a = np.median([ann(q[0]) for q in z]); m = np.median([mdd(q[0]) for q in z]); o.append(f"{a:+5.1f}/{m:4.0f}/{np.mean([q[1] for q in z]) * 100:3.0f}%"); z0.append((a, m))
        print(f"{nm:28s}" + " | ".join(o) + f" | {np.mean(z0, axis=0)[0]:+.1f} / {np.mean(z0, axis=0)[1]:.0f}")
    print("== 慢慢跌的那幾年：每年中位／回檔中位"); W = [("日本", "2006-05-01", "2012-11-14"), ("香港", "2018-02-01", "2024-01-31"), ("中國", "2009-08-04", "2014-06-30"), ("中國", "2015-06-15", "2019-01-04"), ("中國", "2021-02-19", "2024-02-05"), ("韓國", "2011-05-02", "2016-06-30"), ("韓國", "2021-07-07", "2024-12-31"), ("台灣", "2011-01-28", "2016-01-31")]
    for nm in KIND:
        o = []; z0 = []
        for k, a, e in W:
            d = A[k][0]; m = (d >= a) & (d <= e); z = [r[m] for r in RES[nm, k]]; x = np.median([ann(r) for r in z]); y = np.median([mdd(r) for r in z]); o.append(f"{x:+4.0f}/{y:4.0f}"); z0.append((x, y))
        print(f"{nm:28s}" + " | ".join(o) + f" | 平均 {np.mean(z0, axis=0)[0]:+.1f} / {np.mean(z0, axis=0)[1]:.0f}")
