"""正式程式是「碰到條件當天就通知換」，模擬是每 21 天才動一次：比一比多久動一次有沒有差。python step1.py real｜sim"""
import sys
W0 = sys.argv[1]
if W0 == "real":
    from policy2 import *
    A = load(); ann = lambda r: (np.prod(1 + r) ** (252 / len(r)) - 1) * 100
    SL = [("日本", "2006-05-01", "2012-11-14"), ("香港", "2018-02-01", "2024-01-31"), ("中國", "2009-08-04", "2014-06-30"), ("中國", "2015-06-15", "2019-01-04"), ("中國", "2021-02-19", "2024-02-05"), ("韓國", "2011-05-02", "2016-06-30"), ("韓國", "2021-07-07", "2024-12-31"), ("台灣", "2011-01-28", "2016-01-31")]
    for lab, kd, st in (("硬撐", 0, 21), ("每 21 天動一次", 1, 21), ("每 5 天", 1, 5), ("當天就換", 1, 1)):
        R = {k: [pol(F[j], b, P[j], up, kd, step=st) for j in range(len(F))] for k, (d, F, b, P, up, c) in A.items()}
        a = [np.median([ann(q[0]) for q in z]) for z in R.values()]; m = [np.median([mdd(q[0]) for q in z]) for z in R.values()]; sw = np.mean([np.mean([q[2] for q in z]) for z in R.values()]); s = []
        for k, a0, e in SL:
            d = A[k][0]; w = (d >= a0) & (d <= e); s.append((np.median([ann(q[0][w]) for q in R[k]]), np.median([mdd(q[0][w]) for q in R[k]])))
        print(f"{lab:14s} 五個市場整段 {np.mean(a):+.1f}/{np.mean(m):.0f}、換 {sw:.1f} 次 ｜ 8 段緩跌 {np.mean([x[0] for x in s]):+.1f}/{np.mean([x[1] for x in s]):.0f}")
else:
    from half import *
    rng = np.random.default_rng(5); g = lambda v: (v ** .2 - 1) * 100; M = 1000; S4 = [x for x in SC if x[0] in ("有效・環境照舊", "有效・緩跌", "失效・6%", "失效・緩跌")]; WW = {}
    for lab, mu, die in S4: WW[lab] = [(r, b, conf(np.r_[sig[:60], s], .9, 1.1, .1, .1)[60:]) for s, r, b in [world(rng, mu, die) for _ in range(M)]]
    for nm, k, ln in (("標準 −25%", 1.0, -.25), ("1.5 倍 −30%", 1.5, -.30)):
        print("==", nm, " ".join(WW))
        for lab, st in (("每 21 天動一次", 21), ("每 5 天", 5), ("當天就換", 1)):
            o = []
            for w in WW: z = np.array([simh(r * k, b, p, .4, ln, 1., step=st) for r, b, p in WW[w]]); o.append(f"{g(np.median(z[:, 0])):+4.0f}/{g(np.percentile(z[:, 0], 10)):+4.0f}/{np.median(z[:, 1]) * 100:4.0f}/{z[:, 3].mean() * 100:3.0f}%/{z[:, 2].mean():.1f}次")
            print(f"{lab:14s}" + " | ".join(o))
