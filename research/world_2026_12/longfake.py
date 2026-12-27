"""用 2001/7～2026/12 真的台指行情＋60 份沒用的外資訊號（ep1.pkl），看各種啟動條件切到備案（同一天真的報酬）。把握度的「訊號那一塊」用「這份假訊號 − 其他假訊號平均」。"""
from trig import *
x, F, bars = pickle.load(open(SP + "/ep1.pkl", "rb")); d = pd.to_datetime(F[0]["d"]); FA = np.array([f["r10"] for f in F]); m = d >= "2001-07-02"
b = (1 + pd.read_pickle(SP + "/planb_daily.pkl")).cumprod(); b = b.reindex(b.index.union(d)).ffill().reindex(d).pct_change().fillna(0).values; FA, b, d = FA[:, m], b[m], d[m]; M = FA.mean(axis=0); L = len(d); n60 = len(F)
P = [conf((FA[j] - (M * n60 - FA[j]) / (n60 - 1)), .9, 1.1, .1, .1) for j in range(n60)]
TR = {"硬撐": (0, 0, 0, 0, False), "紅燈": (.4, 0, 0, 0, False), "回檔25": (0, -.25, 0, 0, False), "紅燈或回檔25": (.4, -.25, 0, 0, False), "紅燈或回檔30": (.4, -.30, 0, 0, False), "紅燈或回檔35": (.4, -.35, 0, 0, False)}
bb = np.cumprod(1 + b); print(f"備案自己：年化 {(bb[-1] ** (252 / L) - 1) * 100:.1f}% 回檔 {mdd(b):.0f}%")
for k, a in TR.items():
    z = np.array([sim(FA[j], b, P[j], *a) for j in range(n60)]); print(f"{k:10s} 26 年：年化 中位 {np.median(z[:, 0] ** (252 / L) - 1) * 100:5.1f}% 最差一成 {np.percentile(z[:, 0] ** (252 / L) - 1, 10) * 100:5.1f}%  回檔 中位 {np.median(z[:, 1]) * 100:4.0f}% 最差一成 {np.percentile(z[:, 1], 10) * 100:4.0f}%  在備案裡的時間 {z[:, 3].mean() * 100:3.0f}%")
print("== 從不同時間開始的 5 年（把握度從 0.9 重新算），60 份 × 起點：台股 5 年表現分三組")
tx = {pd.Timestamp(a): c for a, c in bars}; px = pd.Series(tx).reindex(d).ffill().values; st = range(0, L - 1260, 126); G = {}
for s in st:
    q = (px[s + 1260] / px[s]) ** .2 - 1; g = "台股 5 年每年 <3%" if q < .03 else "3～9%" if q < .09 else ">9%"
    for j in range(n60):
        r = FA[j, s:s + 1260]; o = (M * n60 - FA[j]) / (n60 - 1); p = conf(r - o[s:s + 1260], .9, 1.1, .1, .1); G.setdefault(g, []).append([sim(r, b[s:s + 1260], p, *a)[:2] for a in TR.values()])
for g, v in G.items():
    v = np.array(v); print(f"{g}（{len(v) // n60} 個起點）：" + " ｜ ".join(f"{k} {(np.median(v[:, i, 0]) ** .2 - 1) * 100:+.0f}%/{np.median(v[:, i, 1]) * 100:.0f}%" for i, k in enumerate(TR)))
r = x["r10"]; dd = np.cumprod(1 + r); print("真訊號 2018/8～：最深回檔", round(float((dd / np.maximum.accumulate(dd) - 1).min()) * 100, 1))
