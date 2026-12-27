"""備案定案版的檢查。python robust.py rand｜grid｜macro｜etf"""
import sys
from final import *
what = sys.argv[1]
if what == "rand":
    b = stat(plan()); b0 = stat(plan(us=0, rot=1, gold=0)); Z1, Z2 = [], []
    for k in range(200): r = np.random.default_rng(k); Z1.append(list(stat(plan(rng=r)).values())); Z2.append(list(stat(plan(rng=np.random.default_rng(k), us=0, rot=1, gold=0)).values()))
    for lab, s, z in (("整套 4:4:2", b, np.array(Z1)), ("只看選市場那一塊（100%）", b0, np.array(Z2))):
        print(f"{lab}：照漲勢選 年化 {s['cagr']:.1f} 夏普 {s['sh']:.2f} 回檔 {s['dd']:.0f} ｜隨機選 3 個（同樣看均線）200 次 年化中位 {np.median(z[:, 0]):.1f} [{np.percentile(z[:, 0], 5):.1f}, {np.percentile(z[:, 0], 95):.1f}]、夏普 {np.median(z[:, 2]):.2f}、回檔 {np.median(z[:, 3]):.0f} ｜年化贏過 {np.mean(z[:, 0] < s['cagr']) * 100:.0f}%、夏普贏過 {np.mean(z[:, 2] < s['sh']) * 100:.0f}%")
if what == "grid":
    import itertools; o = []
    for lo, n, b, ma, w in itertools.product(((63, 126, 252), (126, 252), (126,), (252,)), (2, 3, 4), (0, 2), (150, 200, 250), ((.4, .4, .2), (.5, .3, .2), (.3, .5, .2), (.4, .3, .3))):
        s = stat(plan(looks=lo, n=n, buf=b, ma=ma, us=w[0], rot=w[1], gold=w[2])); o.append(dict(lo=str(lo), n=n, b=b, ma=ma, w=str(w), **s))
    D = pd.DataFrame(o); D.to_pickle(SP + "/grid_final.pkl"); print("鄰近", len(D), "組：年化 中位 %.1f [%.1f～%.1f]、夏普 %.2f [%.2f～%.2f]、回檔 %.0f [%.0f～%.0f]" % tuple(v for k in ("cagr", "sh", "dd") for v in (D[k].median(), D[k].min(), D[k].max())))
    m = D[(D.lo == "(63, 126, 252)") & (D.n == 3) & (D.b == 2) & (D.ma == 200) & (D.w == "(0.4, 0.4, 0.2)")].iloc[0]; print("定案排第", int((D.sh > m.sh).sum()) + 1, "（夏普）", m[["cagr", "sh", "dd"]].round(2).to_dict())
    for k in ("lo", "n", "b", "ma", "w"): print(D.groupby(k)[["cagr", "sh", "dd"]].median().round(2).to_string())
if what == "macro":
    import combo; cs = [c if c != "EU" else "DE" for c in P8]; S = {"漲勢": combo.G["價格"], "漲勢＋利率＋景氣": combo.mix(["價格", "利率政策", "景氣"]), "五類": combo.mix(list(combo.G)), "利率＋景氣": combo.mix(["利率政策", "景氣"])}
    for k, v in S.items():
        a = v[cs].copy(); a.columns = P8; a = a.reindex(cal, method="ffill").values; rep(k + "（月資料分數）", *plan(score=a, detail=True)[::2]); rep("   只看選市場那塊", *plan(score=a, detail=True, us=0, rot=1, gold=0)[::2])
if what == "etf":
    T = {"US": "tw/00646", "JP": "tw/00645", "KR": None, "CN": "tw/00636", "IN": "tw/00652", "VN": "tw/00885", "EU": "tw/00660", "TW": None, "金": "tw/00635U", "bill": "two/00864B"}
    y, log, t = plan(detail=True)
    for lab, a in (("2017-02 起", "2017-02"), ("2021-04 起", "2021-04")):
        print("==", lab)
        for k, f in T.items():
            if not f: continue
            e = clean(rd(f"{RAW}{f}.csv")); q = e.pct_change(); m0 = pd.Series(rb if k == "bill" else RT[k], cal); a0 = max(pd.Timestamp(a), e.index[5]); e2 = e[e.index >= a0]; m = (1 + m0[m0.index >= a0]).cumprod(); yr = (e2.index[-1] - e2.index[0]).days / 365.25
            me = e2.resample("ME").last().pct_change().dropna(); mm = m.resample("ME").last().pct_change().dropna(); j = me.index.intersection(mm.index)
            print(f"  {k:4s} {f[-7:]:8s} {str(a0.date())} 起 ETF 每年 {((e2.iloc[-1] / e2.iloc[0]) ** (1 / yr) - 1) * 100:5.1f}%  回測用的 {((m.iloc[-1]) ** (1 / yr) - 1) * 100:5.1f}%  月相關 {np.corrcoef(me[j], mm[j])[0, 1]:.2f}")
