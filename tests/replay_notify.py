"""回放：用 data/bars 全部歷史15分K逐根重算型態，模擬 notify.evaluate 會在哪些時間通知。
用法：python tests/replay_notify.py [min_score] [--all]   （--all 列出每一則）
假設每根K收盤後約 2 分鐘抓到資料（now＝K開始＋17 分鐘）。冷卻狀態用和正式版同一套 apply_state。"""
import os, sys
from datetime import datetime, timedelta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import fetch, analyze, notify

args = [a for a in sys.argv[1:] if not a.startswith("--")]
MIN = int(args[0]) if args else notify.MIN_SCORE
SHOW = "--all" in sys.argv
b15 = fetch.add_ma(fetch.load_all_15m())
scores = notify.load_scores()
state, fires, tot_cand, why = {}, [], 0, {}
for idx in range(299, len(b15)):
    sub = [dict(b) for b in b15[:idx + 1]]
    b60 = fetch.add_ma(fetch.to_60m(sub))
    snap = analyze.snapshot(sub, b60)
    now = datetime.strptime(b15[idx]["t"], "%Y-%m-%d %H:%M") + timedelta(minutes=17)
    r = notify.evaluate(snap, None, None, now, scores, state, MIN)
    tot_cand += len(r["candidates"])
    if r["fire"]:
        f = r["fire"]; fires.append((b15[idx], f, snap["trend1h"]["dir"]))
        state = notify.apply_state(state, f, now, False)
    elif r["candidates"]:
        k = r["why"].split("（")[0].split("：")[0]
        k = "評分不足" if "評分" in r["why"] else ("逆向/盤整" if "逆 1 小時" in r["why"] else k)
        why[k] = why.get(k, 0) + 1
days = len({b["t"][:10] for b in b15[299:]})
print(f"回放 {len(b15)-299} 根K（{b15[299]['t']} ~ {b15[-1]['t']}，約 {days} 個日曆日），min_score={MIN}")
print(f"barsAgo=0 的成立型態共 {tot_cand} 次；會通知 {len(fires)} 則；平均每日曆日 {len(fires)/days:.2f} 則")
print("沒通知的原因（只列有候選型態的K）：", why)
longs = sum(1 for _, f, _ in fires if f["side"] == "long")
print(f"做多 {longs}／做空 {len(fires)-longs}")
# 後續表現：通知後 4 根（1 小時）內，往有利方向最大幅度 vs 參考停損被碰到
win = lose = both = none = 0
rows = []
for bar, f, d in fires:
    i = next(k for k, x in enumerate(b15) if x["t"] == bar["t"])
    ent = b15[i]["c"]; stop = f["stop"]; sgn = 1 if f["side"] == "long" else -1
    hit_stop = False; mfe = 0
    for x in b15[i + 1:i + 9]:   # 之後 8 根（2 小時）
        adv = (x["h"] - ent) if sgn == 1 else (ent - x["l"])
        mae_hit = (x["l"] <= stop) if sgn == 1 else (x["h"] >= stop)
        if mae_hit and not hit_stop and mfe < abs(ent - stop):  # 先被停損
            hit_stop = True
        mfe = max(mfe, adv)
        if hit_stop: break
    risk = abs(ent - stop)
    r1 = mfe / risk if risk else 0
    tag = "停損先到" if hit_stop else ("到1R" if r1 >= 1 else "未到1R")
    rows.append((bar["t"], f["side"], f["patterns"], f["scores"], int(risk), round(r1, 2), tag))
    if tag == "停損先到": lose += 1
    elif tag == "到1R": win += 1
    else: none += 1
for r in rows:
    if SHOW: print(*r)
print(f"2 小時內：到 1R {win}、停損先到 {lose}、都沒到 {none}（用收盤進場、參考停損粗估，不是績效）")
