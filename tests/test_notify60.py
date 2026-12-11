"""測試 1 小時K型態推播（analyze.scan60、notify.evaluate60）。執行：python tests/test_notify60.py"""
import copy, os, sys
from datetime import datetime, timedelta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import fetch, analyze, notify

SC = notify.load_scores()
B15 = fetch.add_ma(fetch.load_all_15m())


def snap_at(t):
    i = next(k for k, b in enumerate(B15) if b["t"] == t)
    sub = [dict(b) for b in B15[:i + 1]]
    return analyze.snapshot(sub, fetch.add_ma(fetch.to_60m(sub)))


def at(t, plus):
    return datetime.strptime(t, "%Y-%m-%d %H:%M") + timedelta(minutes=plus)


# 真實訊號：12/10 08:45 那根 1 小時K（08:45–09:45），量增黑K跌破四線（9 分），順 1 小時空方。
# 15 分K 走到 09:30 那根（1 小時K第 4 根）收完才算 1 小時K走完
S = snap_at("2026-12-10 09:30")
assert S["last60Done"] == "2026-12-10 08:45", S["last60Done"]
names = [p["name"] for p in S["short60"] if p["status"] == "成立" and p["barsAgo"] == 0]
assert "量增黑K跌破四線" in names, S["short60"]
r = notify.evaluate60(S, None, at("2026-12-10 09:30", 17), SC)   # 09:47：1 小時K收完 2 分鐘
f = r["fire"]
assert f and f["side"] == "short" and f["tf"] == "60" and f["key"] == "60|short|2026-12-10 08:45", r
assert f["title"].startswith("🟢⏰ 台指做空 1小時K訊號") and "參考停損" in f["message"] and f["priority"] == 5
print(f["title"]); print(f["message"])

# 1 小時K還沒走完（只到第 3 根 15 分K）：最後一根 1 小時K不判斷
S2 = snap_at("2026-12-10 09:15")
assert S2["last60Done"] == "2026-12-09 23:00" or S2["last60Done"] < "2026-12-10 08:45", S2["last60Done"]
assert notify.evaluate60(S2, None, at("2026-12-10 09:15", 17), SC)["fire"] is None

# 不看分數：評分 6 的 1 小時K型態也通知（12/08 22:00 高檔連三黑跌破20MA，6 分，順空）
S3 = snap_at("2026-12-08 22:45")
f3 = notify.evaluate60(S3, None, at("2026-12-08 22:45", 17), SC)["fire"]
assert f3 and f3["scores"] == [6] and f3["patterns"] == ["高檔連三黑跌破20MA"], f3

# 逆 1 小時方向不通知
s = copy.deepcopy(S); s["trend1h"]["dir"] = "up"
assert notify.evaluate60(s, None, at("2026-12-10 09:30", 17), SC)["fire"] is None
# 收完超過 9 分鐘不追
assert notify.evaluate60(S, None, at("2026-12-10 09:30", 30), SC)["fire"] is None
# 同一根只通知一次；15 分K通知的冷卻不影響 1 小時K
now = at("2026-12-10 09:30", 17)
st = notify.apply_state({}, f, now, False)
assert st["sent"][-1]["tf"] == "60"
assert "已通知過" in notify.evaluate60(S, None, now, SC, st)["why"]
st15 = {"sent": [{"key": "short|2026-12-10 09:15", "side": "short", "at": "2026-12-10 09:45", "day": "2026-12-10", "live": True}]}
assert notify.evaluate60(S, None, now, SC, st15)["fire"]
# 1 小時K通知不吃掉 15 分K的冷卻
T = "2026-12-02 21:15"
S4 = snap_at(T)
st60 = {"sent": [{"key": "60|long|2026-12-02 20:00", "side": "long", "at": "2026-12-02 21:30", "day": "2026-12-03", "live": True, "tf": "60"}]}
assert notify.evaluate(S4, None, None, at(T, 17), SC, st60)["fire"]
# 舊資料沒有 long60／short60 欄位也不會出錯
s = copy.deepcopy(S); s.pop("long60"); s.pop("short60")
assert notify.evaluate60(s, None, at("2026-12-10 09:30", 17), SC)["fire"] is None
print("test_notify60 全部通過")
