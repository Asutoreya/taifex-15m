"""tools/signals.py 假資料測試：規則模擬（做多／做空、停損、移動停損、出場訊號）、散戶 z、接近提醒。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import signals as S  # noqa: E402
import swing  # noqa: E402

S.LIVE_START = "2000-01-01"


def mk(closes, rng=100):
    bars = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c
        bars.append({"d": f"2026-01-{i + 1:02d}" if i < 31 else f"2026-02-{i - 30:02d}", "o": o, "h": max(o, c) + rng / 2, "l": min(o, c) - rng / 2, "c": c})
    return swing.add_atr(bars, n=3)


# 1 做多：第 5 根開盤進場，一路漲，移動停損上移，第 12 根出場訊號
bars = mk([1000] * 5 + [1000 + 50 * k for k in range(1, 12)])
D = [b["d"] for b in bars]
ev = S.map_events(D, [(D[3], "enter", "外資", D[3]), (D[10], "exit", "外資 z≤−1.5", D[10])], "after")
pos, tr, pend = S.simulate(bars, ev, +1)
assert pos is None and len(tr) == 1, tr
t = tr[0]
assert t["entryDate"] == D[4] and t["exitDate"] == D[11] and t["exit"] == bars[11]["o"] and t["R"] > 0, t

# 2 做多碰停損：進場後大跌
bars = mk([1000] * 5 + [990, 700, 650])
D = [b["d"] for b in bars]
pos, tr, pend = S.simulate(bars, S.map_events(D, [(D[3], "enter", "x", D[3])], "after"), +1)
assert pos is None and tr[0]["why"] == "碰到停損" and tr[0]["R"] < 0, tr
stop0 = round(bars[4]["o"] - 2 * bars[3]["atr"], 2)
assert tr[0]["exit"] <= stop0, (tr, stop0)   # 以停損價或更差的跳空開盤價出場

# 3 做空：跌勢中停損往下移，最後反彈碰停損出場、獲利
bars = mk([1000] * 5 + [1000 - 60 * k for k in range(1, 10)] + [800, 900, 1000])
D = [b["d"] for b in bars]
pos, tr, pend = S.simulate(bars, S.map_events(D, [(D[3], "enter", "散戶大買", D[3])], "after"), -1)
assert pos is None and tr[0]["why"] == "碰到停損" and tr[0]["R"] > 0, tr

# 4 訊號在最後一根 → pending（明天執行），持倉中不重複進場
bars = mk([1000] * 8)
D = [b["d"] for b in bars]
pos, tr, pend = S.simulate(bars, S.map_events(D, [(D[-1], "enter", "x", D[-1])], "after"), +1)
assert pos is None and pend and pend[0][0] == "enter", pend

# 5 散戶 z 與公布日
net = {f"2025-{1 + i // 4:02d}-{1 + (i % 4) * 7:02d}": (i % 3) * 100.0 for i in range(56)}
net["2026-12-01"] = -5000.0
Z = S.retail_z(net)
assert Z["2026-12-01"] < -1.5, Z["2026-12-01"]
assert S.release("2026-12-01") == "2026-12-04"
assert S.norm_date("10/8/2013 ") == "2013-10-08"

# 6 接近提醒與狀態
o = {"foreign": {"z": 1.2}, "retail": {"z": -1.2}}
b = mk([1000] * 6)
for x in b:
    x["ma"] = 1100
d = S.describe("soxLong", None, [], [], b, 1, o)
assert d["status"] == "near" and len(d["near"]) == 2, d
o = {"foreign": {"z": 0.2}, "retail": {"z": 1.7}}
d = S.describe("txShort", None, [], [], b, -1, o)
assert d["status"] == "flat", d          # 已在季線下但 z 已達標 → 由 pending 處理，這裡沒有 pending
for x in b:
    x["ma"] = 950
d = S.describe("txShort", None, [], [], b, -1, o)
assert d["status"] == "near" and "季線上" in d["near"][0], d
d = S.describe("txLong", None, [], [("enter", "外資", "2026-01-06")], b, 1, {"foreign": {"z": 1.6}, "retail": {"z": 0}})
assert d["status"] == "enter" and d["pending"]["action"] == "enter", d
# 7 實戰追蹤燈號
tr = [{"R": -1.0}] * 2
b0 = {"c": 1000}
r = S.track("txLong", None, tr, b0, 1)
assert r["level"] == "ok" and r["cumR"] == -2 and r["ddR"] == -2, r
r = S.track("txLong", None, [{"R": 2.0}] + [{"R": -1.0}] * 3, b0, 1)
assert r["level"] == "half" and r["ddR"] == -3 and r["nowR"] == -1, r            # −3R 碰到 −3.0 警戒線（含濾網後回測最大 −1.85R）
r = S.track("txLong", None, [{"R": -2.0, "size": 0.5}] * 2, b0, 1)
assert r["level"] == "ok" and r["cumR"] == -2, r                                  # 半倉的單 R×0.5 計入
r = S.track("txLong", {"entry": 1000, "atr0": 50}, [{"R": -1.0}] * 4, {"c": 600}, 1)
assert r["openR"] == -4 and r["level"] == "stop", r                               # 持倉未實現也算進回檔
r = S.track("txLong", None, [{"R": -0.1}] * 7, b0, 1)
assert r["level"] == "half" and "連虧 7" in r["text"], r                          # 連虧超過回測最長 5 筆
r = S.track("txShort", None, [{"R": -1.0}] * 2, b0, -1)
assert r["level"] == "ok", r                                                      # 做空樣本少，連虧門檻至少 4 筆
r = S.track("soxLong", None, [{"R": 0.1}, {"R": -0.2}] * 13, b0, 1)
assert r["level"] == "fail", r
# 8 空手部位（0050 季線）
etf = [{"d": f"2026-01-{i + 1:02d}", "c": 100.0, "a": 100.0} for i in range(3)] + [{"d": "2026-01-04", "c": 106.0, "a": 106.0}]
es = S.etf_state(etf, n=3)
assert es[1]["ma"] is None and es[2]["above"] is False and es[3]["above"] is True, es
sl = S.sleeve(es, [(None, [], [])], False, "2026-01-04")
assert sl["action"] == "buy" and sl["want"], sl                                  # 剛站上 → 買
es2 = S.etf_state(etf + [{"d": "2026-01-05", "c": 107.0, "a": 107.0}], n=3)
assert S.sleeve(es2, [(None, [], [])], False, "2026-01-05")["action"] == "hold"
es3 = S.etf_state(etf + [{"d": "2026-01-05", "c": 90.0, "a": 90.0}], n=3)
assert S.sleeve(es3, [(None, [], [])], False, "2026-01-05")["action"] == "sell"  # 跌破 → 賣
sl = S.sleeve(es2, [(None, [], [])], True, "2026-01-05")
assert sl["action"] == "sell" and not sl["want"], sl                             # 期貨明天進場 → 先賣
pos = {"entryDate": "2026-01-05"}
sl = S.sleeve(es2, [(pos, [], [])], False, "2026-01-05")
assert sl["action"] == "cash" and not sl["want"], sl                             # 期貨持有中 → 不抱
tr = [{"entryDate": "2026-01-02", "exitDate": "2026-01-05"}]
sl = S.sleeve(es2, [(None, tr, [])], False, "2026-01-05")
assert sl["action"] == "buy", sl                                                 # 期貨今天出場、0050 在季線上 → 買回
# 9 外資轉空後放空 2 天
bb = [{"d": f"2026-02-{i + 1:02d}", "o": 100.0 + i, "h": 101.0 + i, "l": 99.0 + i, "c": 100.5 + i} for i in range(10)]
zt = {"entryDate": "2026-02-02", "exitDate": "2026-02-05", "why": "外資期貨 z -1.60 ≤ −1.5"}
ps = S.post_short(bb[:4], {"entryDate": "2026-02-02"}, [], [("exit", "外資期貨 z -1.60 ≤ −1.5", "2026-02-04")])
assert ps["status"] == "pending", ps                                   # 明天開盤出場＋放空
ps = S.post_short(bb[:5], None, [zt], [])
assert ps["status"] == "hold" and ps["entry"] == 104.0, ps              # 出場當天：持有空單
ps = S.post_short(bb[:6], None, [zt], [])
assert ps["status"] == "cover", ps                                      # 第 2 天收盤後：明天開盤回補
ps = S.post_short(bb[:7], None, [zt], [])
assert ps["status"] == "done" and ps["exit"] == 106.0, ps               # 已回補
assert S.post_short(bb[:8], None, [zt], []) is None
st = dict(zt, why="碰到停損")
assert S.post_short(bb[:5], None, [st], []) is None                     # 停損出場不放空
ps = S.post_short(bb[:5], None, [zt], [("enter", "外資", "2026-02-05")])
assert ps["status"] == "cover", ps                                      # 明天多單又進場 → 提早回補
# 10 半倉的單：simulate 帶 size，平倉紀錄也有
bars = mk([1000] * 5 + [1000 + 50 * k for k in range(1, 6)])
D = [b["d"] for b in bars]
pos, tr, pend = S.simulate(bars, S.map_events(D, [(D[3], "enter", "x", D[3])], "after"), +1, sizes={D[3]: 0.5})
assert pos and pos["size"] == 0.5, pos
r = S.track("txLong", pos, [], bars[-1], 1)
assert r["openR"] == round((bars[-1]["c"] - pos["entry"]) / (2 * pos["atr0"]) * 0.5, 2), r
# 11 半倉補倉：停損移到成本以上且收盤 ≥ +1R → 隔天開盤補到全倉；全倉單不補
bars = mk([1000] * 5 + [1000 + 50 * k for k in range(1, 16)])
D = [b["d"] for b in bars]
evs = S.map_events(D, [(D[3], "enter", "x", D[3])], "after")
pos, tr, pend = S.simulate(bars[:13], evs, +1, sizes={D[3]: 0.5}, topup=True)
assert pos["stop"] >= pos["entry"] and "top" not in pos and pend and pend[-1][0] == "topup", (pos, pend)
o = {"foreign": {"z": 0.3}, "retail": {"z": 0.0}, "optForeign": {}}
dsc = S.describe("txLong", pos, tr, pend, bars[:13], 1, o)
assert dsc["status"] == "topup" and dsc["pending"]["action"] == "topup", dsc
pos, tr, pend = S.simulate(bars, evs, +1, sizes={D[3]: 0.5}, topup=True)
assert pos["top"] == {"date": D[13], "px": bars[13]["o"], "size": 0.5}, pos
r = S.track("txLong", pos, [], bars[-1], 1)
assert r["openR"] == round(((bars[-1]["c"] - 1000) * 0.5 + (bars[-1]["c"] - bars[13]["o"]) * 0.5) / (2 * pos["atr0"]), 2), r
ev2 = S.map_events(D, [(D[3], "enter", "x", D[3]), (D[16], "exit", "z", D[16])], "after")
pos, tr, pend = S.simulate(bars, ev2, +1, sizes={D[3]: 0.5}, topup=True)
t = tr[0]
a0 = 100.0                                                                # 前 5 根平盤：ATR＝高低差 100
assert t["top"]["date"] == D[13] and t["wR"] == round((t["exit"] - 1000) / (2 * a0) * 0.5 + (t["exit"] - bars[13]["o"]) / (2 * a0) * 0.5, 2), t
pos, tr, pend = S.simulate(bars, evs, +1, topup=True)                    # 全倉不補
assert "top" not in pos and not pend, pos
pos, tr, pend = S.simulate(bars, evs, +1, sizes={D[3]: 0.5})             # 沒開 topup 不補
assert "top" not in pos, pos
ev3 = S.map_events(D, [(D[3], "enter", "x", D[3]), (D[12], "exit", "z", D[12])], "after")
pos, tr, pend = S.simulate(bars, ev3, +1, sizes={D[3]: 0.5}, topup=True)  # 隔天要出場就不補
assert tr and tr[0]["top"] is None, tr
# 12 開盤跳空監測
assert S.gap_watch("txLong", None, [])["level"] == "wait"
mkt = lambda g, w: {"entryDate": "2026-01-01", "gapA": g, "wR": w}
assert S.gap_watch("txLong", None, [mkt(0.1, 1.0)] * 5)["level"] == "ok"
assert S.gap_watch("txLong", None, [mkt(1.0, 1.0)] * 5)["level"] == "watch"
assert S.gap_watch("txLong", None, [mkt(1.0, -0.2)] * 5)["level"] == "warn"
assert S.gap_watch("soxLong", None, []) is None
print("test_signals OK")
