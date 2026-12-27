"""規則失效之後怎麼做：硬撐／停掉抱現金／改做備案。5 年模擬（同 health/calib.py 的做法：60 天一段重抽；訊號有效＝夏普 1.1，失效＝換成錯開日期的假訊號）。
環境＝沒有訊號時規則這套做法本身的報酬，會跟著台股走：照 2018～2026／每年 6%／每年 −10%（日本、香港、中國、韓國長期緩跌時，同一套做法的中位數約 −8%～−11%）。
備案報酬＝final.py 同一天的報酬，平均打折到每年 6%（回測 9.2%）。"""
from lib import *
import pickle, sys
from numba import njit
q = pickle.load(open(SP + "/decomp.pkl", "rb")); D = q["dates"]; n = len(D); env, nb, rule = (np.array(q[k]) for k in ("env", "nb", "rule")); FK = np.array(q["fakes"]); sig = nb - env; par = rule - nb
pb = pd.read_pickle(SP + "/planb_daily.pkl"); c = (1 + pb).cumprod(); c = c.reindex(c.index.union(pd.to_datetime(D))).ffill().reindex(pd.to_datetime(D)); PB = c.pct_change().fillna(0).values; PM = .06


@njit
def conf(x, p0, sr, h, rv, vmin=.0015, vn=60, clip=4.):
    m = sr / 252 ** .5; lam = 1 - (1 - h) ** (1 / 252); rho = 1 - (1 - rv) ** (1 / 252); p = p0; o = np.empty(len(x))
    for i in range(len(x)):
        a = max(0, i - vn)
        if i - a >= 20:
            z = min(clip, max(-clip, x[i] / max(vmin, x[a:i].std()))); p = p * (1 - lam) + (1 - p) * rho; e = np.exp(m * z - m * m / 2); p = p * e / (p * e + 1 - p)
        o[i] = p
    return o


vol = np.array([sig[max(0, i - 60):i].std() if i > 20 else sig[:60].std() for i in range(n)]); std = np.array([np.clip(sig[i] / max(.0015, vol[i]), -4, 4) for i in range(20, n)]); MZ = std.mean() * 252 ** .5; SR = 1.1
FE = FK - env; H = 1260; mdd = lambda r: ((lambda v: (v / np.maximum.accumulate(np.r_[1., v])[1:] - 1).min())(np.cumprod(1 + r))) * 100
blocks = lambda rng, H: np.concatenate([(rng.integers(n) + np.arange(60)) % n for _ in range(H // 60 + 1)])[:H]


def world(rng, mu, die):
    """die：第幾天失效（None＝都有效）。mu＝環境一年多少（None＝照 2018～2026）。回傳 訊號、規則報酬、備案報酬。"""
    i = blocks(rng, H); j = rng.integers(len(FK)); w = (rng.integers(n) + np.arange(H)) % n; T = H if die is None else die; dead = np.arange(H) >= T
    ea = env[i] + sig[i] - (MZ - SR) / 252 ** .5 * np.maximum(vol[i], .0015) + par[i] - par.mean(); s = np.where(dead, FE[j][w], sig[i] - (MZ - SR) / 252 ** .5 * np.maximum(vol[i], .0015))
    r = np.where(dead, FK[j][w], ea) - (0 if mu is None else env.mean() - mu / 252); k = np.where(dead, w, i); return s, r, PB[k] - PB.mean() + PM / 252


def go(s, r, b, kind, lev=1.0):
    p = conf(np.r_[sig[:60], s], .9, 1.1, .1, .1)[60:]; x = r.copy(); on = 1.0; v = np.cumprod(1 + r); dd = v / np.maximum.accumulate(np.r_[1., v])[1:] - 1; sw = None; alt = {"現金": np.full(len(r), .015 / 252), "備案": b * lev - (lev - 1) * .03 / 252}.get(kind.split("→")[-1])
    if alt is None: return np.cumprod(1 + x)[-1], mdd(x), None, v
    half = "黃" in kind; line = "線" in kind; f = 1.0; peak = 0
    for t in range(1, len(r)):
        g = f
        if p[t - 1] < .4 or (line and dd[t - 1] <= -.35): g = 0.0
        elif half and p[t - 1] < .6: g = min(f, .5)
        elif p[t - 1] >= .6 and not (line and dd[t - 1] <= -.30): g = 1.0
        if g != f and sw is None and g == 0: sw = t
        x[t] = g * r[t] + (1 - g) * alt[t] - abs(g - f) * .005; f = g
    return np.cumprod(1 + x)[-1], mdd(x), sw, None


KS = ["硬撐", "紅燈→現金", "紅燈→備案", "紅燈或線→現金", "紅燈或線→備案", "黃半紅全→備案", "黃半紅全或線→備案"]
if __name__ == "__main__":
    print("標準化訊號夏普 %.2f；環境每年 %.0f%%、訊號 %.0f%%、參數 %.0f%%；備案同期每年 %.1f%%（模擬用 %.0f%%）" % (MZ, env.mean() * 25200, sig.mean() * 25200, par.mean() * 25200, PB.mean() * 25200, PM * 100))
    g = lambda v: (v ** .2 - 1) * 100; N = 1500
    for lab, mu, die in (("訊號一直有效、環境照舊", None, None), ("訊號一直有效、台股緩跌（環境每年 −10%）", -.10, None), ("訊號第一天就失效、環境每年 6%", .06, 0), ("訊號第一天就失效、台股緩跌（環境每年 −10%）", -.10, 0), ("訊號一年後失效、台股緩跌", -.10, 252), ("每年 10% 機率失效、環境每年 6%", .06, "r")):
        rng = np.random.default_rng(11); W = [world(rng, mu, int(rng.exponential(10) * 252) if die == "r" else die) for _ in range(N)]; print(f"== {lab}")
        for k in KS + ["紅燈或線→備案 1.5 倍"]:
            z = [go(s, r, b, k.split(" ")[0], 1.5 if "1.5" in k else 1.0) for s, r, b in W]; a = np.array([x[0] for x in z]); m = np.array([x[1] for x in z]); sw = [x[2] for x in z if x[2]]
            print(f"  {k:20s} 年化 中位 {g(np.median(a)):+5.0f}%  最差一成 {g(np.percentile(a, 10)):+5.0f}%  5 年後賠錢 {np.mean(a < 1) * 100:3.0f}%  回檔中位 {np.median(m):4.0f}%  最差一成 {np.percentile(m, 10):4.0f}%  碰到 −50% {np.mean(m <= -50) * 100:3.0f}%" + (f"  切換過 {len(sw) / N * 100:.0f}%、中位第 {np.median(sw) / 21:.0f} 個月" if sw else ""))
