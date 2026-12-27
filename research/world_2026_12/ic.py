"""哪些指標能選出之後比較強的國家：每月等級相關（IC）、最好三分之一減最差三分之一、前後段、台灣弱的月份。"""
from combo import ic as vic
from feat import *
import sys
P = pickle.load(open(SP + "/panel.pkl", "rb")); R = P["ret"].loc[:"2026-12"]
if len(sys.argv) > 1 and sys.argv[1] == "gd":
    import gdfeat; F = gdfeat.feats(P)
else:
    F = feats(P)
U = [c for c in R.columns if R[c].notna().sum() > 120]
seg = [("1998～2009", "1997-12", "2009-12"), ("2010～2018", "2010-01", "2018-12"), ("2019～2026", "2019-01", "2026-12")]
tw = P["ret"]["TW"]; e = (1 + tw).cumprod(); w = (1 + R[U].mean(axis=1)).cumprod()
weak = (e < e.rolling(10).mean())          # 台股在 10 個月線下
f1, f3, f6 = fwd(R, 1)[U], fwd(R, 3)[U], fwd(R, 6)[U]


def ls(sig, h):
    """最好三分之一 − 最差三分之一（等權），之後 h 個月，換成每月。"""
    f = {1: f1, 3: f3, 6: f6}[h]; o = {}
    for d in sig.index:
        a, b = sig.loc[d], f.loc[d]; ok = a.notna() & b.notna()
        if ok.sum() < 9: continue
        r = a[ok].rank(pct=True); o[d] = (b[ok][r > 2 / 3].mean() - b[ok][r <= 1 / 3].mean()) / h
    return pd.Series(o)


print(f"{'指標':26s}  n月 國  IC1月(t)      IC3月(t)      IC6月(t)     ｜好−差 每年%(1月,t) ｜IC3月分段：" + " ".join(s[0] for s in seg) + " ｜台股弱時 IC3月(t)")
for k, s in F.items():
    s = s[U]
    i1, i3, i6 = vic(s, f1), vic(s, f3), vic(s, f6)
    if len(i3) < 60: print(k, "資料太少", len(i3)); continue
    q = ls(s, 1); wk = i3[[bool(weak.get(d, False)) for d in i3.index]]
    print(f"{k:26s}  {len(i1):3d} {int(s.notna().sum(axis=1).median()):2d}  {i1.mean():+.3f}({nw_t(i1, 3):+.1f})  {i3.mean():+.3f}({nw_t(i3, 5):+.1f})  {i6.mean():+.3f}({nw_t(i6, 8):+.1f}) ｜{q.mean() * 1200:+5.1f} ({nw_t(q, 3):+.1f}) ｜" +
          " ".join(f"{i3.loc[a:b].mean():+.3f}" for _, a, b in seg) + f" ｜{wk.mean():+.3f}({nw_t(wk, 5):+.1f})")
