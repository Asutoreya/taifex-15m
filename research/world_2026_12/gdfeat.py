"""GDELT 新聞（全世界新聞裡提到每個國家的事件）→ 每月每國特徵。欄：日或年月, FIPS, 事件, 提及, 語氣, Goldstein, 四類提及（合作言語／合作行動／衝突言語／衝突行動）, 抗議提及, 財經網址事件, 財經提及, 財經語氣。"""
from panel import *
import glob
GD = SP + "/gd/out/"; COL = ["d", "c", "ev", "mn", "tone", "gold", "q1", "q2", "q3", "q4", "prot", "eev", "emn", "etone"]


def load():
    f = SP + "/gd.pkl"
    if os.path.exists(f): return pickle.load(open(f, "rb"))
    a = [pd.read_csv(x, names=COL, header=None, keep_default_na=False) for x in sorted(glob.glob(GD + "*.csv")) if os.path.getsize(x)]
    D = pd.concat(a, ignore_index=True)
    for c in COL[2:]: D[c] = pd.to_numeric(D[c], errors="coerce")
    D["m"] = D["d"].astype(str).str[:6]; D = D[D["m"].str.len() == 6]
    for t, w in (("tone", "mn"), ("gold", "mn"), ("etone", "emn")): D[t] = D[t] * D[w]
    g = D.groupby(["m", "c"])[COL[2:]].sum(); g["tone"] /= g["mn"]; g["gold"] /= g["mn"]; g["etone"] = g["etone"] / g["emn"].where(g["emn"] > 0)
    M = {k: g[k].unstack() for k in g}
    for k in M: M[k].index = pd.to_datetime(M[k].index, format="%Y%m") + pd.offsets.MonthEnd(0)
    pickle.dump(M, open(f, "wb")); return M


def feats(P):
    M = load(); ix = P["ret"].index; inv = {v[6]: k for k, v in C.items()}
    g = lambda k: M[k][[c for c in inv if c in M[k]]].rename(columns=inv).reindex(ix)
    mn = g("mn"); F = {}; z = lambda x, w=36: (x - x.rolling(w, min_periods=18).mean()) / x.rolling(w, min_periods=18).std()
    neg = (g("q3") + g("q4")) / mn; pr = g("prot") / mn
    # 新聞語氣（越正面越看好）
    F["新聞語氣(比自己3年)"] = z(g("tone")); F["新聞語氣3月變好"] = g("tone").rolling(3).mean() - g("tone").shift(3).rolling(3).mean(); F["新聞語氣12月變好"] = g("tone").rolling(3).mean() - g("tone").shift(12).rolling(3).mean()
    F["財經新聞語氣(比自己3年)"] = z(g("etone")); F["財經新聞語氣3月變好"] = g("etone").rolling(3).mean() - g("etone").shift(3).rolling(3).mean()
    F["事件分數(Goldstein)變好"] = g("gold").rolling(3).mean() - g("gold").shift(3).rolling(3).mean()
    F["衝突少(比自己3年)"] = -z(neg); F["抗議少(比自己3年)"] = -z(pr); F["衝突3月下降"] = -(neg.rolling(3).mean() - neg.shift(3).rolling(3).mean())
    sh = mn.div(mn.sum(axis=1), axis=0); F["上新聞變少(比自己3年)"] = -z(np.log(sh))
    F["1個月語氣突然變差→買"] = -(g("tone") - g("tone").shift(1).rolling(12).mean()); return F


if __name__ == "__main__":
    M = load(); print({k: (v.shape, str(v.index[0])[:7], str(v.index[-1])[:7]) for k, v in M.items()}); print(M["tone"][["TW", "US", "CH", "JA", "KS", "IN"]].tail(8).round(2).to_string())
