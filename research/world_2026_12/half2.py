"""帳戶回檔線要不要加一個條件：把握度還很高（≥ cap）時不換。"""
from half import *


@njit
def simc(r, b, p, red, line, cap, cost=.005, step=21):
    n = len(r); f = 1.; v = 1.; pk = 1.; mx = 0.; lr = np.cumsum(np.log1p(r)); pe = 0.; tr = False; out = 0
    for t in range(n):
        if t > 0:
            pe = max(pe, lr[t - 1]); dd = np.exp(lr[t - 1] - pe) - 1; q = p[t - 1]
            if q < red or (dd <= line and q < cap): tr = True
            elif q >= .6 and (dd > line + .10 or q >= cap): tr = False
        g = f
        if t % step == 0 and t > 0: g = 0. if tr else 1.
        x = g * r[t] + (1 - g) * b[t] - abs(g - f) * cost; f = g; v *= 1 + x; pk = max(pk, v); mx = min(mx, v / pk - 1); out += g < 1
    return v, mx, 0, out / n


if __name__ == "__main__":
    rng = np.random.default_rng(5); g = lambda v: (v ** .2 - 1) * 100; M = 1000; S4 = [x for x in SC if x[0] in ("有效・環境照舊", "有效・緩跌", "失效・6%", "失效・緩跌")]; WW = {}
    for lab, mu, die in S4:
        W = [world(rng, mu, die) for _ in range(M)]; WW[lab] = [(r, b, conf(np.r_[sig[:60], s], .9, 1.1, .1, .1)[60:]) for s, r, b in W]
    for nm, k, ln in (("標準倍數", 1.0, -.25), ("1.5 倍", 1.5, -.30)):
        for cap in (1.01, .9, .8, .7, .6):
            o = []
            for w in WW:
                z = np.array([simc(r * k, b, p, .4, ln, cap) for r, b, p in WW[w]]); o.append(f"{g(np.median(z[:, 0])):+4.0f}/{g(np.percentile(z[:, 0], 10)):+4.0f}/{np.median(z[:, 1]) * 100:4.0f}/{z[:, 3].mean() * 100:3.0f}%")
            print(f"{nm} 把握度低於 {cap:.2f} 才看回檔線  " + " | ".join(o))
