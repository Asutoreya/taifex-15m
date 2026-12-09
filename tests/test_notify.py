"""測試 tools/notify.py：條件、冷卻、禁止時段、劇本對照、訊息內容。執行：python tests/test_notify.py"""
import copy, os, sys
from datetime import datetime, timedelta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import fetch, analyze, notify

SC = notify.load_scores()
assert len(SC) == 32 and SC[("long", "量增紅K貫穿四線")] == 9 and SC[("short", "緩跌逐線破位")] == 5, len(SC)

def snap_at(t):
    b15 = fetch.add_ma(fetch.load_all_15m())
    i = next(k for k, b in enumerate(b15) if b["t"] == t)
    sub = [dict(b) for b in b15[:i + 1]]
    return analyze.snapshot(sub, fetch.add_ma(fetch.to_60m(sub)))

def at(t, plus=17):
    return datetime.strptime(t, "%Y-%m-%d %H:%M") + timedelta(minutes=plus)

# 真實訊號：12/02 21:15 前高帶量突破（順 1 小時多方、評分 8）。
# 原本用 12/02 03:00 多頭排列拉回不破，12/9 條件照定義補齊後（量縮到 8 成、進場K量回到均量、連續成立只算第一根）已不成立
T = "2026-12-02 21:15"
S = snap_at(T)
assert S["trend1h"]["dir"] == "up"
r = notify.evaluate(S, None, None, at(T), SC)
f = r["fire"]
assert f and f["side"] == "long" and f["patterns"] == ["前高帶量突破"] and f["scores"] == [8], r
assert "每口約" in f["message"] and "停利 " in f["message"] and "1R" in f["message"] and "劇本：未同步" in f["message"] and f["title"].startswith("🔴 台指做多")
print(f["title"]); print(f["message"])

# 逆向：把方向改成 down／range 都不通知
for d in ("down", "range", "unknown"):
    s = copy.deepcopy(S); s["trend1h"]["dir"] = d
    assert notify.evaluate(s, None, None, at(T), SC)["fire"] is None, d
# 評分門檻
assert notify.evaluate(S, None, None, at(T), SC, min_score=9)["fire"] is None
# 訊號K收完超過 9 分鐘不追（17 分鐘＝收完後 2 分鐘；30 分鐘＝收完後 15 分鐘）
assert notify.evaluate(S, None, None, at(T, 30), SC)["fire"] is None
# 資料太舊
assert "太舊" in notify.evaluate(S, None, None, at(T, 120), SC)["why"]
# 停損距離再寬也照常通知（12/8 使用者要求拿掉每筆上限）
s = copy.deepcopy(S); s["last"]["c"] += 300
assert notify.evaluate(s, None, None, at(T), SC)["fire"] is not None
# 冷卻：同一根、15 分鐘內、同方向 30 分鐘、日上限
st = notify.apply_state({}, f, at(T), False)
assert "已通知過" in notify.evaluate(S, None, None, at(T, 19), SC, st)["why"]
other = copy.deepcopy(S)
for p in other["long"]:
    p["time"] = "2026-12-02 21:30"   # 換一根新訊號K
other["bars15"].append(dict(other["bars15"][-1], t="2026-12-02 21:30"))
assert "冷卻" in notify.evaluate(other, None, None, at("2026-12-02 21:30"), SC, st)["why"]
later = copy.deepcopy(other); later["last"]["time"] = "2026-12-02 22:00"
for p in later["long"]:
    p["time"] = "2026-12-02 22:00"
later["bars15"].append(dict(later["bars15"][-1], t="2026-12-02 22:00"))
assert notify.evaluate(later, None, None, at("2026-12-02 22:00"), SC, st)["fire"], "30 分鐘後應可再通知"
cap = {"sent": [{"key": f"long|x{i}", "side": "long", "at": "2026-12-01 20:00", "day": notify.trading_day_key(at(T)), "live": False} for i in range(8)]}
assert "上限" in notify.evaluate(S, None, None, at(T), SC, cap)["why"]
# 禁止時段
assert notify.blocked_window(datetime(2026, 12, 8, 9, 0)) and notify.blocked_window(datetime(2026, 12, 8, 15, 10))
assert notify.blocked_window(datetime(2026, 12, 8, 22, 40)) and not notify.blocked_window(datetime(2026, 7, 8, 22, 40)) and notify.blocked_window(datetime(2026, 7, 8, 21, 40))
assert not notify.blocked_window(datetime(2026, 12, 8, 10, 0))
s2 = copy.deepcopy(S); s2["last"]["time"] = "2026-12-03 15:00"
for p in s2["long"]: p["time"] = "2026-12-03 15:00"
s2["bars15"].append(dict(s2["bars15"][-1], t="2026-12-03 15:00"))
assert "禁止時段" in notify.evaluate(s2, None, None, datetime(2026, 12, 2, 15, 17), SC)["why"]
# 劇本對照：有對到、方向同型態未列、沒有同方向、不是 now 的不算；沒對到也不吃訊號
sets = {"asOf": "12/2 02:00", "setups": [
    {"dir": "做多", "when": "now", "zone": "39100~39200", "patterns": ["前高帶量突破"], "confirm": "收紅", "cancel": "破39000"}]}
m = notify.evaluate(S, None, sets, at(T), SC)["fire"]["message"]
assert "型態有對到" in m and "39100~39200" in m
sets["setups"][0]["patterns"] = ["黃金交叉"]
assert "方向同、型態未列" in notify.evaluate(S, None, sets, at(T), SC)["fire"]["message"]
sets["setups"][0]["dir"] = "做空"
assert "沒有同方向" in notify.evaluate(S, None, sets, at(T), SC)["fire"]["message"]
sets["setups"] = [dict(sets["setups"][0], dir="做多", when="after_flip")]
assert notify.evaluate(S, None, sets, at(T), SC)["fire"]
# 小那：夜盤方向相反加警示，不取消訊號
nq = {"last": {"time": T}, "trend1h": {"dir": "down"}, "long": [], "short": []}
assert S["last"]["session"] == "夜盤"
assert "⚠ 小那" in notify.evaluate(S, nq, None, at(T), SC)["fire"]["message"]
print("test_notify 全部通過")
