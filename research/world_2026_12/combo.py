"""幾類指標合起來準不準、四個階段（領先／轉弱／落後／轉強）之後的表現、強弱會不會延續。"""
from feat import *
import sys
P = pickle.load(open(SP + "/panel.pkl", "rb")); R = P["ret"].loc[:"2026-11"]; F = feats(P)
U = [c for c in R.columns if R[c].notna().sum() > 120]
SEG = [("1997-12", "2009-12"), ("2010-01", "2018-12"), ("2019-01", "2026-12")]


def ic(sig, f, minn=9):
    ok = sig.notna() & f.notna(); a = sig.where(ok).rank(axis=1); b = f.where(ok).rank(axis=1)
    a = a.sub(a.mean(axis=1), axis=0); b = b.sub(b.mean(axis=1), axis=0)
    r = (a * b).sum(axis=1) / np.sqrt((a ** 2).sum(axis=1) * (b ** 2).sum(axis=1)); return r[ok.sum(axis=1) >= minn].dropna()


def top(sig, f, q=1 / 3, minn=9):
    """最好三分之一 − 全部平均；最好 − 最差。每月報酬。"""
    ok = sig.notna() & f.notna(); r = sig.where(ok).rank(axis=1, pct=True); g = ok.sum(axis=1) >= minn; f = f.where(ok)
    t = f.where(r > 1 - q).mean(axis=1); b = f.where(r <= q).mean(axis=1); return (t - f.mean(axis=1))[g].dropna(), (t - b)[g].dropna()


def rk(*names):
    """同一類指標各自排名（0～1）後平均；至少一半有資料才算。"""
    x = [F[n][U].rank(axis=1, pct=True) for n in names]; s = sum(i.fillna(0) for i in x); n = sum(i.notna().astype(int) for i in x)
    return (s / n).where(n >= max(1, len(x) / 2))


G = {"價格": rk("動能3月", "動能6月", "動能12月"),
     "便宜": rk("匯率便宜(實質匯率比10年平均)", "殖利率", "5年反轉"),
     "利率政策": rk("政策利率12月下降", "實質利率低", "殖利率曲線陡"),
     "景氣": rk("企業信心3月上升", "消費信心3月上升", "領先指標3月上升"),
     "政治風險": rk("政策不確定3月下降", "地緣風險3月下降")}


def mix(ks, w=None):
    x = [G[k].rank(axis=1, pct=True).fillna(.5) * (w or {}).get(k, 1) for k in ks]; return sum(x).where(G["價格"].notna())


f = {h: fwd(R, h)[U] for h in (1, 3, 6, 12)}


def show(lab, s):
    o = []
    for h in (1, 3, 6, 12):
        i = ic(s, f[h]); o.append(f"{i.mean():+.3f}({nw_t(i, h + 2):+.1f})")
    a, b = top(s, f[1]); i3 = ic(s, f[3])
    print(f"{lab:22s} IC 1/3/6/12月 " + " ".join(o) + f" ｜最好1/3贏平均 {a.mean() * 1200:+.1f}%/年({nw_t(a, 3):+.1f}) 好−差 {b.mean() * 1200:+.1f}({nw_t(b, 3):+.1f}) ｜分段IC3 " + " ".join(f"{i3.loc[x:y].mean():+.3f}" for x, y in SEG) +
          " ｜分段贏平均 " + " ".join(f"{a.loc[x:y].mean() * 1200:+.1f}" for x, y in SEG))


if __name__ == "__main__":
    print("== 單類"); [show(k, v) for k, v in G.items()]
    print("== 合起來"); al = list(G)
    show("五類平均", mix(al)); show("價格＋利率＋景氣", mix(["價格", "利率政策", "景氣"])); show("價格＋便宜", mix(["價格", "便宜"])); show("價格×2＋其他", mix(al, {"價格": 2}))
    for k in al: show(f"五類拿掉{k}", mix([x for x in al if x != k]))
    # 相對強弱四階段：RS＝國家÷全部平均。線：和自己 10 個月平均比；動能：這個比值近 3 個月變化
    lg = np.log1p(R[U]); w = lg.mean(axis=1); rs = lg.sub(w, axis=0).fillna(0).cumsum().where(R[U].notna())
    a = rs - rs.rolling(10, min_periods=10).mean(); m = a - a.shift(3)
    Q = {"領先（強、還在變強）": (a > 0) & (m > 0), "轉弱（強、開始變弱）": (a > 0) & (m <= 0), "落後（弱、還在變弱）": (a <= 0) & (m <= 0), "轉強（弱、開始變強）": (a <= 0) & (m > 0)}
    ok = a.notna() & m.notna(); print("== 四階段之後比全部國家平均多賺（每年 %）：1／3／6／12 個月")
    for k, q in Q.items():
        o = []
        for h in (1, 3, 6, 12):
            x = f[h].sub(f[h].where(ok).mean(axis=1), axis=0).where(q & ok).mean(axis=1).dropna(); o.append(f"{x.mean() * 1200 / h:+.1f}({nw_t(x, h + 2):+.1f})")
        x = f[3].sub(f[3].where(ok).mean(axis=1), axis=0).where(q & ok).mean(axis=1).dropna()
        print(f"{k:22s}", " ".join(o), "｜分段3月", " ".join(f"{x.loc[p:z].mean() * 400:+.1f}" for p, z in SEG), f"｜占 {float((q & ok).sum().sum() / ok.sum().sum()) * 100:.0f}%")
    # 強弱延續：這個月在哪一階段，6、12 個月後在哪
    lab = pd.DataFrame(np.select([Q[k].values for k in Q], range(4), -1), index=a.index, columns=a.columns).where(ok)
    for h in (3, 6, 12):
        t = np.zeros((4, 4)); x, y = lab.values[:-h], lab.values[h:]
        for i in range(4):
            for j in range(4): t[i, j] = np.nansum((x == i) & (y == j))
        print(h, "個月後在哪一階段（列＝現在：領先/轉弱/落後/轉強）", (t / t.sum(axis=1, keepdims=True) * 100).round(0).tolist())
