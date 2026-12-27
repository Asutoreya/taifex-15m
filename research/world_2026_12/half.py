"""切到備案：全換或只換一半？用 switch.py 的 5 年模擬世界（訊號有效／失效 × 環境照舊／緩跌），加上小帳戶（規則 1.5 倍，回檔線照現行的 −30%／−35%）。"""
from trig import *


@njit
def simh(r, b, p, red, line, part, cost=.005, step=21):
    """紅燈（把握度 <red）或規則帳戶從高點掉到 line → 規則只留 1−part、其他放備案；把握度回到 60% 且回檔收到 line+10 個百分點以內 → 換回來。每 step 天檢查一次。"""
    n = len(r); f = 1.; v = 1.; pk = 1.; mx = 0.; lr = np.cumsum(np.log1p(r)); pe = 0.; tr = False; sw = 0; out = 0
    for t in range(n):
        if t > 0:
            pe = max(pe, lr[t - 1]); dd = np.exp(lr[t - 1] - pe) - 1; q = p[t - 1]
            if q < red or dd <= line: tr = True
            elif q >= .6 and dd > line + .10: tr = False
        g = f
        if t % step == 0 and t > 0: g = 1 - part if tr else 1.
        x = g * r[t] + (1 - g) * b[t] - abs(g - f) * cost; sw += abs(g - f) > 0; f = g; v *= 1 + x; pk = max(pk, v); mx = min(mx, v / pk - 1); out += g < 1
    return v, mx, sw, out / n


if __name__ == "__main__":
    rng = np.random.default_rng(5); g = lambda v: (v ** .2 - 1) * 100; M = 1000; S4 = [x for x in SC if x[0] in ("有效・環境照舊", "有效・緩跌", "失效・6%", "失效・緩跌")]; WW = {}
    for lab, mu, die in S4:
        W = [world(rng, mu, die) for _ in range(M)]; WW[lab] = [(r, b, conf(np.r_[sig[:60], s], .9, 1.1, .1, .1)[60:]) for s, r, b in W]
    P = {"硬撐": (0., -9., 0.), "紅燈或−25% 全換": (.4, -.25, 1.), "紅燈或−25% 換一半": (.4, -.25, .5), "紅燈或−35% 全換": (.4, -.35, 1.), "只看紅燈 全換": (.4, -9., 1.), "只看−25% 全換": (0., -.25, 1.)}; PS = {"硬撐": (0., -9., 0.), "紅燈或−30% 全換": (.4, -.30, 1.), "紅燈或−30% 換一半": (.4, -.30, .5), "紅燈或−35% 全換": (.4, -.35, 1.)}
    for nm, k, Q in (("標準倍數（100 萬以上）", 1.0, P), ("1.5 倍（低於 100 萬）", 1.5, PS)):
        print(f"== {nm}：年化中位／最差一成／回檔中位／在備案的時間"); print(f"{'':20s}" + " | ".join(f"{a:20s}" for a in WW))
        for lab, a in Q.items():
            o = []
            for w in WW:
                z = np.array([simh(r * k, b, p, *a) for r, b, p in WW[w]]); o.append(f"{g(np.median(z[:, 0])):+4.0f}/{g(np.percentile(z[:, 0], 10)):+4.0f}/{np.median(z[:, 1]) * 100:4.0f}/{z[:, 3].mean() * 100:3.0f}%")
            print(f"{lab:20s}" + " | ".join(f"{x:20s}" for x in o))
