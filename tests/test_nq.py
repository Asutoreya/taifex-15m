"""用假的 Yahoo 回傳格式測試 nq.py：時間換算、即時點併入、未走完標記、均線、盤別標籤。
執行：python tests/test_nq.py"""
import os, random, sys
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nq


def fake(now, n_days=40):
    random.seed(1)
    ts, o, h, l, c, v = [], [], [], [], [], []
    t = (now - timedelta(days=n_days)).replace(minute=0, second=0, microsecond=0)
    p = 26000.0
    while t + timedelta(minutes=15) <= now:
        ny = t.astimezone(nq.NY)
        closed = ny.weekday() == 5 or (ny.weekday() == 6 and ny.hour < 18) or (ny.weekday() == 4 and ny.hour >= 17) or ny.hour == 17
        if not closed:
            op = p; p += random.gauss(0, 15)
            ts.append(int(t.timestamp())); o.append(op); c.append(p)
            h.append(max(op, p) + abs(random.gauss(0, 5))); l.append(min(op, p) - abs(random.gauss(0, 5))); v.append(random.randint(500, 3000))
        t += timedelta(minutes=15)
    # 進行中的一根＋即時點
    ts.append(int(t.timestamp())); o.append(p); h.append(p + 3); l.append(p - 2); c.append(p + 1); v.append(300)
    live = t + timedelta(minutes=4, seconds=7)
    ts.append(int(live.timestamp())); o.append(p + 1); h.append(p + 6); l.append(p - 4); c.append(p + 5); v.append(320)
    return {"meta": {"symbol": "MNQ=F", "regularMarketTime": int(live.timestamp()), "regularMarketPrice": p + 5},
            "timestamp": ts, "indicators": {"quote": [{"open": o, "high": h, "low": l, "close": c, "volume": v}]}}, t, p


def run():
    ok = True
    now = datetime(2026, 12, 7, 18, 27, tzinfo=nq.TPE)  # 週一，盤外
    res, cur, p = fake(now)
    snap = nq.build(res, now)
    i = snap["nq"]
    print(i); print(snap["last"]); print(snap["trend1h"], snap["maOrder"]); print(snap["session"], snap["prevSession"])
    if snap["last"]["time"] != cur.strftime("%Y-%m-%d %H:%M"): ok = False; print("最後一根時間不對")
    if abs(snap["last"]["c"] - round(p + 5, 2)) > 0.01 or abs(snap["last"]["h"] - round(p + 6, 2)) > 0.01: ok = False; print("即時點沒併入")
    if snap["last"]["v"] != 320: ok = False; print("量重複計算")
    if not i["lastBarPartial"]: ok = False; print("應該是未走完")
    if i["delayMin"] != 8: ok = False; print("延遲計算", i["delayMin"])
    if snap["last"]["session"] != "盤外": ok = False; print("盤別標籤")
    if any(snap["ma"][f"ma{p}"]["value"] is None for p in nq.analyze.MAS): ok = False; print("均線缺")
    # 美股盤中判斷（冬令）
    t1 = datetime(2026, 12, 7, 22, 30, tzinfo=nq.TPE); t2 = datetime(2026, 12, 8, 4, 45, tzinfo=nq.TPE); t3 = datetime(2026, 12, 8, 5, 0, tzinfo=nq.TPE)
    if not (nq.us_regular(t1) and nq.us_regular(t2) and not nq.us_regular(t3)): ok = False; print("美股盤中時間錯")
    # 夏令：21:30 開
    if not nq.us_regular(datetime(2026, 7, 7, 21, 30, tzinfo=nq.TPE)): ok = False; print("夏令錯")
    # 走完之後不是 partial
    snap2 = nq.build(res, now + timedelta(minutes=12))
    if snap2["nq"]["lastBarPartial"]: ok = False; print("走完仍標未走完")
    print("通過" if ok else "失敗")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
