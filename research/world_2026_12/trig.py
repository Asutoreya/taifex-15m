"""什麼條件該切到備案：把握度紅燈、規則帳戶從高點掉幾 %、規則近 6／12 個月輸給 0 或輸給備案，和它們的組合。用 switch.py 的模擬世界（先存起來），全部改做備案（平均 6%／年）。"""
from switch import *
import itertools
N = 1200


@njit
def sim(r, b, p, red, line, look, thr, half, cost=.005):
    """red：把握度低於多少切走（0＝不看）；line：帳戶回檔（負數，0＝不看）；look/thr：近 look 天規則報酬低於 thr 切走（0＝不看）；half：黃燈先移一半。回來：把握度 ≥60%、近 look 天 >thr、回檔回到 line+10 個百分點以內（全部成立）。"""
    n = len(r); f = 1.; v = 1.; pk = 1.; mx = 0.; lr = np.cumsum(np.log1p(r)); pe = 0.; first = -1; e = np.zeros(n + 1); out = 0
    for t in range(n):
        dd = 0.; m = 1.; q = .9
        if t > 0:
            pe = max(pe, lr[t - 1]); dd = np.exp(lr[t - 1] - pe) - 1; q = p[t - 1]
            if look > 0 and t > look: m = np.exp(lr[t - 1] - (lr[t - 1 - look])) - 1 - thr
        bad = (red > 0 and q < red) or (line < 0 and dd <= line) or (look > 0 and m < 0)
        ok = (red == 0 or q >= .6) and (line == 0 or dd > line + .10) and (look == 0 or m >= 0)
        g = 0. if bad else (1. if (ok or f == 1.) else f)
        if half and g == 1. and q < .6: g = .5
        x = g * r[t] + (1 - g) * b[t] - abs(g - f) * cost
        if g == 0 and first < 0: first = t
        out += g == 0; f = g; v *= 1 + x; pk = max(pk, v); mx = min(mx, v / pk - 1)
    return v, mx, first, out / n


SC = (("有效・環境照舊", None, None), ("有效・緩跌", -.10, None), ("失效・6%", .06, 0), ("失效・緩跌", -.10, 0), ("一年後失效・緩跌", -.10, 252), ("每年10%失效・6%", .06, "r"))
if __name__ == "__main__":
    rng = np.random.default_rng(5); WW = {}
    for lab, mu, die in SC:
        W = [world(rng, mu, int(rng.exponential(10) * 252) if die == "r" else die) for _ in range(N)]; WW[lab] = [(r, b, conf(np.r_[sig[:60], s], .9, 1.1, .1, .1)[60:]) for s, r, b in W]
    TR = {"硬撐": (0, 0, 0, 0, False), "紅燈": (.4, 0, 0, 0, False), "回檔20": (0, -.20, 0, 0, False), "回檔25": (0, -.25, 0, 0, False), "回檔30": (0, -.30, 0, 0, False), "回檔35": (0, -.35, 0, 0, False), "12月<0": (0, 0, 252, 0, False), "9月<0": (0, 0, 189, 0, False), "6月<0": (0, 0, 126, 0, False), "12月<−10%": (0, 0, 252, -.10, False), "6月<−10%": (0, 0, 126, -.10, False), "6月<−15%": (0, 0, 126, -.15, False),
          "紅燈或回檔25": (.4, -.25, 0, 0, False), "紅燈或回檔30": (.4, -.30, 0, 0, False), "紅燈或回檔35": (.4, -.35, 0, 0, False), "紅燈或12月<0": (.4, 0, 252, 0, False), "紅燈或12月<−10%": (.4, 0, 252, -.10, False), "黃燈就切": (.6, 0, 0, 0, False), "黃燈或回檔25": (.6, -.25, 0, 0, False), "黃半＋紅燈或回檔25": (.4, -.25, 0, 0, True), "黃半＋紅燈或回檔30": (.4, -.30, 0, 0, True)}
    g = lambda v: (v ** .2 - 1) * 100; print("每格：年化中位／最差一成年化／回檔中位／切走的比例（第一次切走中位月）"); print(f"{'':20s}" + " | ".join(f"{k:22s}" for k in WW)); T = {}
    for k, a in TR.items():
        o = []
        for lab in WW:
            z = np.array([sim(r, b, p, *a) for r, b, p in WW[lab]]); f = z[:, 2][z[:, 2] >= 0]; T[k, lab] = (g(np.median(z[:, 0])), g(np.percentile(z[:, 0], 10)), np.median(z[:, 1]) * 100); o.append(f"{T[k, lab][0]:+4.0f}/{T[k, lab][1]:+4.0f}/{T[k, lab][2]:4.0f}/{len(f) / N * 100:3.0f}%({np.median(f) / 21 if len(f) else 0:2.0f})")
        print(f"{k:20s}" + " | ".join(f"{x:22s}" for x in o))
