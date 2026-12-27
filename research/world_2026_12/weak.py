"""「自己國家弱」要弱到什麼程度才該走：各種條件成立之後，1／3／6／12 個月，自己國家 − 全球平均、自己國家 − 強國（都用美元，匯率抵消）。同一個月的國家先平均再算 t。"""
from home import *
lv = (1 + R[U]).cumprod().where(R[U].notna()); ma = lv.rolling(10, min_periods=10).mean(); W = R[U].mean(axis=1); wl = (1 + W).cumprod()
below = lv < ma; hi3 = lv / lv.rolling(36, min_periods=24).max() - 1; r12 = lv / lv.shift(12) - 1; r24 = lv / lv.shift(24) - 1; rel12 = r12.sub(wl / wl.shift(12) - 1, axis=0); rel24 = r24.sub(wl / wl.shift(24) - 1, axis=0)
run = lambda x, k: x.rolling(k, min_periods=k).sum() == k
gw = pd.DataFrame(np.repeat((wl < wl.rolling(10).mean()).values[:, None], len(U), 1), R.index, U)
CD = {"全部月份": lv.notna(), "10月線下": below, "10月線下連續6個月": run(below.astype(float), 6), "10月線下連續12個月": run(below.astype(float), 12), "10月線下＋12個月是跌的": below & (r12 < 0), "＋輸全球10%以上": below & (r12 < 0) & (rel12 < -.10), "＋輸全球20%以上": below & (r12 < 0) & (rel12 < -.20),
      "24個月是跌的＋線下": below & (r24 < 0), "24個月跌＋輸全球20%＋線下": below & (r24 < 0) & (rel24 < -.20), "離3年高點−30%以下＋線下": below & (hi3 < -.30), "只有自己弱（全球在線上）": below & ~gw, "全球也弱": below & gw, "只有自己弱＋12個月輸20%": below & ~gw & (rel12 < -.20) & (r12 < 0)}
fw = {h: fwd(R[U], h) for h in (1, 3, 6, 12)}; ws = {h: fwd(R[U], h).mean(axis=1) for h in fw}
top = {}
s = MO[U]; rk = s.rank(axis=1, ascending=False); on = (lv > ma)
for h in fw: top[h] = fw[h].where((rk <= 5) & on).mean(axis=1)
print(f"{'條件':28s} 次數  ｜之後自己（年化%） 3月 6月 12月 ｜自己−全球平均 1月 3月 6月 12月 (t) ｜自己−強國前5(線上) 3月 12月 (t) ｜12個月後輸全球的比例")
for k, c in CD.items():
    c = c & fw[1].notna(); o = [f"{k:28s} {int(c.sum().sum()):5d} ｜" + " ".join(f"{fw[h].where(c).mean(axis=1).mean() * 1200 / h:+6.1f}" for h in (3, 6, 12)), "｜"]
    for h in (1, 3, 6, 12):
        x = fw[h].where(c).sub(ws[h], axis=0).mean(axis=1).dropna(); o.append(f"{x.mean() * 1200 / h:+5.1f}({nw_t(x, h + 2):+.1f})")
    o.append("｜")
    for h in (3, 12):
        x = fw[h].where(c).sub(top[h], axis=0).mean(axis=1).dropna(); o.append(f"{x.mean() * 1200 / h:+5.1f}({nw_t(x, h + 2):+.1f})")
    y = fw[12].where(c).sub(ws[12], axis=0).stack(); o.append(f"｜{(y < 0).mean() * 100:.0f}%"); print(" ".join(o))
print("== 台灣自己：各條件之後 6 個月（台灣 − 全球平均）");
for k, c in CD.items():
    c = c["TW"] & fw[6]["TW"].notna(); x = (fw[6]["TW"] - ws[6])[c]; print(f"  {k:28s} n={int(c.sum()):3d} 台灣 {fw[6]['TW'][c].mean() * 100:+5.1f}% 比全球 {x.mean() * 100:+5.1f}%  現在成立：{'是' if CD[k]['TW'].iloc[-1] else '否'}")
print("現在成立的國家：", {k: [NAME[c] for c in U if CD[k][c].iloc[-1]] for k in ("＋輸全球20%以上", "10月線下連續6個月", "只有自己弱＋12個月輸20%")})
