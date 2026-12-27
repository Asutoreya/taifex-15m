"""長期緩跌的例子：自己國家（自己的錢計）從高點到低點 ≥18 個月、跌 ≥30%。
從「發現轉弱」（跌破 10 個月線而且 12 個月是跌的）那個月底換出去，到「確認轉強」（連續 3 個月底站回 10 個月線）為止，比較各種做法的總報酬。"""
from home import *
rows = pickle.load(open(SP + "/home.pkl", "rb")); K = [k for k in rows["TW"] if k not in ("weak", "e")]


def episodes(e, mn=18, dd=.30, up=.35, dn=.20):
    """一波一波找：從低點反彈 up 以上才算這波跌完，從高點跌 dn 以上才算開始跌。只留跌 ≥dd、從高點到低點 ≥mn 個月的。"""
    e = e.dropna(); v = e.values; o = []; hi = lo = 0; down = False
    for i in range(1, len(v)):
        if not down:
            if v[i] >= v[hi]: hi = i
            elif v[i] / v[hi] - 1 <= -dn: down, lo = True, i
        else:
            if v[i] <= v[lo]: lo = i
            elif v[i] / v[lo] - 1 >= up:
                if lo - hi >= mn and v[lo] / v[hi] - 1 <= -dd: o.append((e.index[hi], e.index[lo], v[lo] / v[hi] - 1))
                down, hi = False, i
    if down and lo - hi >= mn and v[lo] / v[hi] - 1 <= -dd: o.append((e.index[hi], e.index[lo], v[lo] / v[hi] - 1))
    return o


L = []
for h, d in rows.items():
    e = d["e"]; ma = e.rolling(10, min_periods=1).mean(); bad = (e < ma) & (e / e.shift(12) < 1)
    for a, b, x in episodes(e):
        t = bad.loc[a:b]; t = t[t]
        if not len(t): continue
        s = t.index[0]; up = (e >= ma).rolling(3).sum() == 3; u = up.loc[b:]; u = u[u]; z = u.index[0] if len(u) else e.index[-1]
        seg = d.loc[s:z].iloc[:-1]
        if len(seg) < 12: continue
        r = {k: (1 + seg[k].fillna(0)).prod() - 1 for k in K}; dd = {k: float(((1 + seg[k].fillna(0)).cumprod() / np.maximum(1, (1 + seg[k].fillna(0)).cumprod().cummax()) - 1).min()) for k in K}
        wd = (1 + nx[U].mean(axis=1).loc[s:z].iloc[:-1]).prod() - 1
        L.append(dict(世界=wd, 國=NAME[h], h=h, 高點=a.strftime("%Y-%m"), 低點=b.strftime("%Y-%m"), 跌=x, 開始=s.strftime("%Y-%m"), 結束=z.strftime("%Y-%m"), n=len(seg), **r, **{"回檔_" + k: v for k, v in dd.items()}))
T = pd.DataFrame(L).sort_values("開始"); pickle.dump(T, open(SP + "/slow.pkl", "wb"))
S = ["抱自己", "現金", "美國", "全部國家平均", "最強3國(價格)", "最強5國＋趨勢", "五類合計前3＋趨勢", "買得到的前3＋趨勢", "買得到的五類前3＋趨勢"]
print("例子數", len(T)); x = T[["國", "高點", "低點", "跌", "開始", "結束", "n", "世界"] + S].copy()
for c in ["跌", "世界"] + S: x[c] = (x[c] * 100).round(0).astype(int)
print(x.to_string(index=False))
GRP = (("全部", T), ("全球一起跌（這段時間全球平均是跌的）", T[T["世界"] < 0]), ("只有自己跌（全球平均是漲的）", T[T["世界"] >= 0]), ("亞洲而且只有自己跌", T[(T["世界"] >= 0) & T["h"].isin("JP KR CN HK TW SG MY ID TH PH VN IN".split())]))
for lab, t in GRP:
    print(f"== {lab} n={len(t)}，開始年份 {sorted(set(x[:4] for x in t['開始']))}（中位數總報酬%／換成每年%／贏現金的比例／贏抱自己的比例／賺錢的比例／途中最大回檔中位數）")
    for k in S:
        a = ((1 + t[k]) ** (12 / t["n"]) - 1)
        print(f"  {k:18s} {t[k].median() * 100:+6.0f} ／{a.median() * 100:+6.1f} ／ {(t[k] > t['現金']).mean() * 100:3.0f}% ／ {(t[k] > t['抱自己']).mean() * 100:3.0f}% ／ {(t[k] > 0).mean() * 100:3.0f}% ／ {t['回檔_' + k].median() * 100:4.0f}%")
