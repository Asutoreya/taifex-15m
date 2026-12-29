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
assert r["level"] == "check" and "照常做" in r["text"] and r["ddR"] == -3 and r["nowR"] == -1, r            # −3R 碰到 −3.0 警戒線（含濾網後回測最大 −1.85R）
r = S.track("txLong", None, [{"R": -2.0, "size": 0.5}] * 2, b0, 1)
assert r["level"] == "ok" and r["cumR"] == -2, r                                  # 半倉的單 R×0.5 計入
r = S.track("txLong", {"entry": 1000, "atr0": 50}, [{"R": -1.0}] * 4, {"c": 600}, 1)
assert r["openR"] == -4 and r["level"] == "stop", r                               # 持倉未實現也算進回檔
r = S.track("txLong", None, [{"R": -0.1}] * 7, b0, 1)
assert r["level"] == "check" and "連虧 7" in r["text"], r                          # 連虧超過回測最長 5 筆
r = S.track("txShort", None, [{"R": -1.0}] * 2, b0, -1)
assert r["level"] == "ok", r                                                      # 做空樣本少，連虧門檻至少 4 筆
r = S.track("soxLong", None, [{"R": 0.1}, {"R": -0.2}] * 13, b0, 1)
assert r["level"] == "fail", r
# 8 空手部位（0050 季線）
etf = [{"d": f"2026-01-{i + 1:02d}", "c": 100.0, "a": 100.0} for i in range(3)] + [{"d": "2026-01-04", "c": 106.0, "a": 106.0}]
es = S.etf_state(etf, n=3)
assert es[1]["ma"] is None and es[2]["above"] is False and es[3]["above"] is True, es
NONE = [(None, [])]
sl = S.sleeve(es, NONE, False, False)
assert sl["action"] == "buy" and sl["want"] and sl["weight"] == 1.0, sl          # 剛站上 → 買（沒有台指日K時權重 1）
es2 = S.etf_state(etf + [{"d": "2026-01-05", "c": 107.0, "a": 107.0}], n=3)
assert S.sleeve(es2, NONE, False, False)["action"] == "hold"
es3 = S.etf_state(etf + [{"d": "2026-01-05", "c": 90.0, "a": 90.0}], n=3)
assert S.sleeve(es3, NONE, False, False)["action"] == "sell"                     # 跌破 → 賣
sl = S.sleeve(es2, NONE, True, False)
assert sl["action"] == "sell" and not sl["want"], sl                             # 期貨明天進場 → 先賣
sl = S.sleeve(es2, [({"entryDate": "2026-01-05"}, [])], False, True)
assert sl["action"] == "cash" and not sl["want"], sl                             # 期貨持有中 → 不抱
tr = [{"entryDate": "2026-01-02", "exitDate": "2026-01-05", "why": "外資 z ≤ −1.5"}]
assert S.sleeve(es, [(None, tr)], False, False)["held"] == 0                     # 期貨還沒出場
assert S.sleeve(es2, [(None, tr)], False, False)["action"] == "hold"             # 期貨今天開盤出場、0050 昨天收盤在季線上 → 同一開盤買回
tr[0]["why"] = "碰到停損"
assert S.sleeve(es2, [(None, tr)], False, False)["action"] == "buy"              # 盤中停損：當天開盤還有部位 → 明天才買
# 波動越大買越少：權重＝1% ÷ (ATR÷收盤)，差 2 成以上才調
txv = lambda a4, a5: [{"d": "2026-01-03", "c": 1000, "atr": 20}, {"d": "2026-01-04", "c": 1000, "atr": a4}, {"d": "2026-01-05", "c": 1000, "atr": a5}]
assert S.etf_weight(txv(20, 8), "2026-01-04") == 0.5 and S.etf_weight(txv(20, 8), "2026-01-05") == 1.0
sl = S.sleeve(es2, NONE, False, False, txv(20, 22))
assert sl["action"] == "hold" and sl["held"] == 0.5 and sl["weight"] == 0.5 and sl["weightIf"] == 0.45, sl
sl = S.sleeve(es2, NONE, False, False, txv(20, 40))
assert sl["action"] == "adjust" and sl["held"] == 0.5 and sl["weight"] == 0.25 and "變大" in sl["why"], sl
# 9 外資轉空後放空（沒給外資單日變化 → 一律 2 天）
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
L, A0 = pos["lev"], pos["atr0"]                                                            # 進場時淨值＝1，補倉照當下淨值補到全倉
def wr(px, x=bars[13]["o"], e=1000, half=0.5):
    n = L * half / e; eq = 1 + n * (x - e); n2 = max(n, eq * L / x)
    return round((eq + n2 * (px - x) - 1) / (L * 2 * A0 / e), 2)
r = S.track("txLong", pos, [], bars[-1], 1)
assert abs(r["openR"] - wr(bars[-1]["c"])) < 0.011 and [a["kind"] for a in pos["adds"]] == ["topup"], (r, wr(bars[-1]["c"]))
ev2 = S.map_events(D, [(D[3], "enter", "x", D[3]), (D[16], "exit", "z", D[16])], "after")
pos, tr, pend = S.simulate(bars, ev2, +1, sizes={D[3]: 0.5}, topup=True)
t = tr[0]
assert t["top"]["date"] == D[13] and abs(t["wR"] - wr(t["exit"])) < 0.011 and t["lev"] == round(L * 0.5, 2), (t, wr(t["exit"]))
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
# 13 補槓桿：低波動 2.5 倍進場，賺到實際槓桿 <2.25 倍 → 隔天開盤補回；停損不因此改變；和 swing.py 逐日狀態一致
cl = [10000] * 25 + [10000 + 100 * k for k in range(1, 36)] + [13500 - 150 * k for k in range(1, 12)]
bars = swing.add_atr([{"d": f"2026-{3 + i // 28:02d}-{i % 28 + 1:02d}", "o": (cl[i - 1] if i else c), "h": max(cl[i - 1] if i else c, c) + 30,
                      "l": min(cl[i - 1] if i else c, c) - 30, "c": c} for i, c in enumerate(cl)])
D = [b["d"] for b in bars]
evs = S.map_events(D, [(D[24], "enter", "x", D[24])], "after")
hit = None
for n in range(26, len(bars) + 1):
    pos, tr, pend = S.simulate(bars[:n], evs, +1, topup=True, add=True)
    if pend and pend[-1][0] == "add" and not hit:
        hit = n
        dsc = S.describe("txLong", pos, tr, pend, bars[:n], 1, {"foreign": {"z": 0.3}, "retail": {"z": 0.0}, "optForeign": {}})
        assert dsc["status"] == "add" and dsc["lev"]["eff"] < 2.25 and dsc["lev"]["target"] == 2.5, dsc
        before = pos["stop"]
        p2, _, _ = S.simulate(bars[:n + 1], evs, +1, topup=True, add=True)
        assert p2["adds"][0] == {"date": D[n], "px": bars[n]["o"], "kind": "add", "from": p2["adds"][0]["from"], "to": 2.5} and p2["stop"] >= before, p2
assert hit and tr and tr[0]["why"] == "碰到停損" and len(tr[0]["adds"]) >= 1, (hit, tr)
p0, t0, _ = S.simulate(bars, evs, +1)
assert t0[0]["exit"] == tr[0]["exit"] and tr[0]["wR"] > t0[0]["wR"], (t0, tr)          # 出場價一樣，只有口數不同
st = {"lastBar": D[23], "pos": None, "pending": None, "trades": []}
swing.step(st, bars, {D[24]: 2.0})
w = st["trades"][0]
assert w["exitDate"] == tr[0]["exitDate"] and abs(w["wR"] - tr[0]["wR"]) < 0.03 and [a["date"] for a in w["adds"]] == [a["date"] for a in tr[0]["adds"]], (w, tr[0])
# 14 外資轉空後放空的停損：進場價＋2×ATR20，盤中碰到就回補；跳空用開盤價
bb = [{"d": f"2026-02-{i + 1:02d}", "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0, "atr": 2.0} for i in range(8)]
zt = {"entryDate": "2026-02-02", "exitDate": "2026-02-05", "why": "外資期貨 z -1.60 ≤ −1.5"}
ps = S.post_short(bb[:4], {"entryDate": "2026-02-02"}, [], [("exit", "外資期貨 z -1.60 ≤ −1.5", "2026-02-04")])
assert ps["status"] == "pending" and ps["stopDist"] == 4, ps
assert S.post_short(bb[:5], None, [zt], [])["stop"] == 104.0
b5 = bb[:5] + [dict(bb[5], h=105.0)]
ps = S.post_short(b5, None, [zt], [])
assert ps["status"] == "stopped" and ps["exit"] == 104.0 and ps["pct"] == -4.0, ps
b5 = bb[:5] + [dict(bb[5], o=106.0, h=107.0)]
assert S.post_short(b5, None, [zt], [])["exit"] == 106.0
assert S.post_short(b5 + bb[6:7], None, [zt], []) is None                # 停損回補的隔天就沒有這個部位了
# 15 整套規則：台指做空和多單／外資轉空後放空不同時持有
n = 130
px = [20000 - 20 * i for i in range(n)]
tx = S.add_ma(swing.add_atr([{"d": (__import__("datetime").date(2026, 1, 1) + __import__("datetime").timedelta(days=i)).isoformat(),
                             "o": p, "h": p + 40, "l": p - 40, "c": p} for i, p in enumerate(px)]))
D = [b["d"] for b in tx]
ok = lambda d: {"skip": False, "half": False, "size": 1.0, "text": ""}
R_ = S.run_rules(tx, tx, {D[110]: 2.0, D[114]: -2.0}, {}, {D[95]: 2.0}, ok)
sh = R_["txS"][1]
assert sh and sh[0]["why"] in ("台指做多進場", "外資期貨 z +2.00 ≥ +1.5") and sh[0]["exitDate"] == D[111] == R_["txL"][1][0]["entryDate"], (sh, R_["txL"])
assert R_["runs"][0]["entryDate"] == D[115] and R_["runs"][0]["exitDate"] == D[117], R_["runs"]
R_ = S.run_rules(tx, tx, {D[110]: 2.0}, {}, {D[107]: 2.0}, ok)           # 散戶訊號公布日落在多單持有期間 → 不放空
assert R_["txL"][0] or R_["txL"][1]
assert all(not (t["entryDate"] >= D[111] and t["entryDate"] <= (R_["txL"][1][0]["exitDate"] if R_["txL"][1] else D[-1])) for t in R_["txS"][1] + ([R_["txS"][0]] if R_["txS"][0] else [])), R_["txS"]
print("test_signals OK")

# 16 規則部位從 RULE_START 連續跑；實戰追蹤只算 LIVE_START 以後進場的單
S.LIVE_START = "2026-12-10"
p0 = {"entryDate": "2026-12-08"}; tr = [{"entryDate": "2026-12-01", "R": 1}, {"entryDate": "2026-12-11", "R": -1}]
assert S.live_part(p0, tr) == (None, [tr[1]]) and S.live_part({"entryDate": "2026-12-10"}, [])[0]
assert S.us_open_tpe("2026-12-18") == "22:30" and S.us_open_tpe("2026-07-01") == "21:30" and S.us_open_tpe("2026-03-09") == "21:30" and S.us_open_tpe("2026-03-06") == "22:30"
assert S.us_when("2026-12-18") == "12/21（一）台北 22:30 美股開盤"
print("test_signals 16 OK")

# 17 VIX 加大：濾網給 size 1.5 → 台指多單目標槓桿 ×1.5、進場理由註明、不會補倉（topup 只給半倉）
S.LIVE_START = D[0]
boost = lambda d: {"skip": False, "half": False, "boost": True, "vix": 31.2, "size": 1.5, "text": ""}
R_ = S.run_rules(tx, tx, {D[110]: 2.0}, {}, {}, boost)
p = R_["txL"][0] or R_["txL"][1][0]
assert p["size"] == 1.5 and "VIX 31.2 ≥ 25，槓桿 ×1.5" in (p.get("entryWhy") or p.get("why")), p
if R_["txL"][0]:
    assert abs(swing.target_lev(p) - min(1.5 * p["lev"], swing.MAX_LEV)) < 1e-9 and not p.get("top"), p
else:
    assert p["lev"] == 3.0 and p["wR"] == -1.2 and not p["top"], p        # 總槓桿上限 3 倍：2.5×1.5 → 3.0，停損一次＝−1.2R（1R＝正常全倉停損一次）
half = lambda d: {"skip": False, "half": True, "size": 0.5, "text": ""}
p = (lambda r: r["txL"][0] or r["txL"][1][0])(S.run_rules(tx, tx, {D[110]: 2.0}, {}, {}, half))
assert p["size"] == 0.5 and "費半弱，口數減半" in (p.get("entryWhy") or p.get("why")), p
print("test_signals 17 OK")

# 17b 颱風假：Yahoo 給的假收盤要拿掉；台指資料範圍以外的日子不動（0050 比台指早到、或更早的歷史）
r17 = {"2026-10-21": [1, 1], "2026-10-22": [2, 2], "2026-10-23": [2, 2], "2026-10-27": [3, 3], "2026-10-28": [4, 4]}
assert sorted(S.drop_closed(r17, {"2026-10-22", "2026-10-27"})) == ["2026-10-21", "2026-10-22", "2026-10-27", "2026-10-28"] and S.drop_closed(r17, set()) == r17
# 18 0050 合併：Yahoo 少了最新一天也不刪；收盤後用 regularMarketPrice 補當天；新的一年蓋掉舊的、更早的照比例接
from datetime import datetime as _dt
old = {"2026-12-15": [85.0, 85.0], "2026-12-16": [86.5, 86.5], "2026-12-17": [89.95, 89.95], "2026-12-18": [90.0, 90.0]}
m = S.merge_etf(dict(old), {"2026-12-16": [86.5, 86.5], "2026-12-17": [89.95, 89.95]})
assert m["2026-12-18"] == [90.0, 90.0] and m["2026-12-15"] == [85.0, 85.0], m
m = S.merge_etf({"2026-12-16": [86.5, 86.5]}, {"2026-12-16": [86.5, 86.5], "2026-12-17": [89.95, 89.95]}, (90.0, _dt(2026, 12, 18, 13, 30)))
assert m["2026-12-18"] == [90.0, 90.0], m
m = S.merge_etf({"2026-12-16": [86.5, 86.5]}, {"2026-12-17": [89.95, 89.95]}, (90.0, _dt(2026, 12, 18, 11, 0)))   # 盤中的價格不算
assert "2026-12-18" not in m, m
m = S.merge_etf({"2026-12-15": [85.0, 80.0], "2026-12-16": [86.5, 81.4]}, {"2026-12-16": [86.5, 86.5], "2026-12-17": [89.95, 89.95]})
assert m["2026-12-15"] == [85.0, round(80.0 * 86.5 / 81.4, 4)] and m["2026-12-16"] == [86.5, 86.5], m   # 配息後整段還原價重算
print("test_signals 18 OK")

# 19 台指在 200 日線下：濾網給 below200 → 半倉、理由寫 200 日線；放空口數係數
lo = lambda d: {"skip": False, "half": True, "below200": True, "size": 0.5, "text": ""}
p = (lambda r: r["txL"][0] or r["txL"][1][0])(S.run_rules(tx, tx, {D[110]: 2.0}, {}, {}, lo))
assert p["size"] == 0.5 and "台指在 200 日線下，最多半倉" in (p.get("entryWhy") or p.get("why")), p
assert S.POST_K == 1.25
bars200 = S.add_ma([{"c": float(i)} for i in range(1, 251)], 200, "ma200")
assert bars200[198]["ma200"] is None and bars200[199]["ma200"] == 100.5 and "ma" not in bars200[0], bars200[199]
print("test_signals 19 OK")

# 20 多單總槓桿上限 3 倍（2026/12/20）
assert swing.MAX_LEV == 3.0 and swing.size_lev(2.5, 1.5) == 3.0 and abs(swing.size_lev(1.6, 1.5) - 2.4) < 1e-9 and swing.size_lev(2.5, 0.5) == 1.25
q = {"entry": 1000.0, "atr0": 10.0, "size": 1.5}
swing.open_lev(q)
assert q["lev"] == 2.5 and abs(q["n"] * 1000 - 3.0) < 1e-9 and swing.target_lev(q) == 3.0, q
q = {"entry": 1000.0, "atr0": 50.0, "size": 1.5}
swing.open_lev(q)
assert abs(swing.target_lev(q) - 2.25) < 1e-9, q                         # 低於上限照乘 1.5
print("test_signals 20 OK")

# 21 外資轉空後放空的夜盤緊急停損＝停損價＋0.5 ATR：夜盤漲到就在夜盤回補；只過停損不到緊急停損 → 照日盤規則；進場前那晚不算
bb = [{"d": f"2026-02-{i + 1:02d}", "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0, "atr": 2.0} for i in range(8)]
zt = {"entryDate": "2026-02-02", "exitDate": "2026-02-05", "why": "外資期貨 z -1.60 ≤ −1.5"}
r = S.post_runs(bb, None, [zt])[0]
assert r["stop"] == 104.0 and r["nightStop"] == 105.0 and r["exitDate"] == "2026-02-07" and r["why"] == "放空 2 天到期", r
b2 = [dict(b) for b in bb]; b2[4].update(no=100.0, nh=110.0)              # 進場（02-05）之前那晚：沒有部位
assert S.post_runs(b2, None, [zt])[0]["why"] == "放空 2 天到期"
b2 = [dict(b) for b in bb]; b2[5].update(no=101.0, nh=104.5)              # 過停損但沒到緊急停損：只看日盤
assert S.post_runs(b2, None, [zt])[0]["why"] == "放空 2 天到期"
b2 = [dict(b) for b in bb]; b2[5].update(no=101.0, nh=105.5)
r = S.post_runs(b2, None, [zt])[0]
assert r["why"] == "夜盤緊急停損" and r["exit"] == 105.0 and r["exitDate"] == "2026-02-06", r
b2[5]["no"] = 106.0
assert S.post_runs(b2, None, [zt])[0]["exit"] == 106.0                    # 夜盤一開就跳過 → 用夜盤開盤價
b2 = [dict(b) for b in bb]; b2[6].update(no=101.0, nh=106.0)              # 回補那天開盤前的夜盤也還有部位
r = S.post_runs(b2, None, [zt])[0]
assert r["why"] == "夜盤緊急停損" and r["exitDate"] == "2026-02-07", r
b2 = [dict(b) for b in bb[:6]]; b2[5].update(no=101.0, nh=105.5)
ps = S.post_short(b2, None, [zt], [])
assert ps["status"] == "stopped" and ps["night"] and ps["exit"] == 105.0 and ps["nightStop"] == 105.0, ps
ps = S.post_short(bb[:4], {"entryDate": "2026-02-02"}, [], [("exit", "外資期貨 z -1.60 ≤ −1.5", "2026-02-04")])
assert ps["stopDist"] == 4 and ps["nightDist"] == 5, ps
# 夜盤 K 棒掛到所屬交易日：15:00～隔天 05:00 屬於下一個日盤
import tempfile
tmp = tempfile.mkdtemp()
rows = ["time,open,high,low,close,volume,contract,session",
        "2026-02-05 13:30,100,100,100,100,1,202602,day",
        "2026-02-05 15:00,101,102,100,101,1,202602,night", "2026-02-06 04:45,103,107,102,104,1,202602,night",
        "2026-02-06 08:45,104,105,103,104,1,202602,day",
        "2026-02-06 15:00,104,104,103,103,1,202602,night"]       # 週五夜盤 → 屬於下週一，還沒有日盤
open(os.path.join(tmp, "tx_15m.csv"), "w").write("\n".join(rows) + "\n")
nb = S.night_bars(os.path.join(tmp, "tx_15m.csv"))
assert nb["2026-02-05"] == {"o": 101.0, "h": 107.0, "l": 100.0, "first": "2026-02-05 15:00"}, nb
bars_ = S.attach_night([{"d": "2026-02-05"}, {"d": "2026-02-06"}], nb)
assert bars_[1]["nh"] == 107.0 and bars_[1]["no"] == 101.0 and "nh" not in bars_[0], bars_
print("test_signals 21 OK")

# 22 暫停線改看台灣帳戶規則淨值：−25% 提醒、−35% 暫停；有帳戶時不看累積 R
r = S.track("txLong", None, [{"R": -1.0}] * 4, b0, 1, {"dd": -0.10})
assert r["level"] == "ok" and r["mode"] == "acct" and r["stopPct"] == -35 and r["checkPct"] == -25, r     # −4R 但帳戶只回 10%
r = S.track("txLong", None, [], b0, 1, {"dd": -0.26})
assert r["level"] == "check" and "回檔 -26.0%" in r["text"] and "警戒線 -25%" in r["text"], r
r = S.track("txLong", None, [], b0, 1, {"dd": -0.351})
assert r["level"] == "stop" and "暫停" in r["text"], r
r = S.track("txLong", None, [{"R": -0.1}] * 7, b0, 1, {"dd": -0.05})
assert r["level"] == "check" and "連虧 7" in r["text"], r
# rule_equity：2.5 倍多單從 100 停損在 90 → 淨值 0.75（−25%）；之後放空 2 天 3.125 倍
S.LIVE_START = "2026-03-01"
tb = [{"d": f"2026-03-{i + 1:02d}", "o": 100.0, "h": 100.0, "l": 100.0, "c": 100.0, "atr": 1.0} for i in range(10)]
L1 = {"entryDate": "2026-03-03", "exitDate": "2026-03-05", "exit": 90.0, "why": "碰到停損", "size": 1.0, "adds": []}
a = S.rule_equity(tb, (None, [L1], []), [], (None, [], []), [])
assert abs(a["eq"] - 0.75) < 1e-9 and abs(a["dd"] + 0.25) < 1e-9 and a["days"] == 9, a
L2 = dict(L1, exit=100.0, why="外資期貨 z -1.60 ≤ −1.5")
run = {"entryDate": "2026-03-05", "entry": 100.0, "exitDate": "2026-03-07", "exit": 100.0, "why": "放空 2 天到期"}
tb2 = [dict(b) for b in tb]; tb2[5].update(c=96.0); tb2[6].update(o=96.0)
a = S.rule_equity(tb2, (None, [L2], []), [run], (None, [], []), [])
assert abs(a["eq"] - (1 + 2.5 * 1.25 * 0.04)) < 1e-9, a                  # 放空 3.125 倍、指數跌 4% → +12.5%
L3 = dict(L1, exitDate=None, exit=None, why="", adds=[{"date": "2026-03-04", "px": 100.0, "to": 3.0}])
tb3 = [dict(b, o=110.0, h=110.0, l=110.0, c=110.0) if i > 3 else dict(b) for i, b in enumerate(tb)]; tb3[3].update(o=100.0, h=110.0, c=110.0)
a = S.rule_equity(tb3, (L3, [], []), [], (None, [], []), [])
assert abs(a["eq"] - (1 + 3.0 * 0.10)) < 1e-9 and a["dd"] == 0, a        # 補口數後 3 倍、漲 10%
print("test_signals 22 OK")

# 23 放空第 1 天外資大量回補（> 0.5 倍標準差）→ 只放空 1 天（2026/12/23）
zt = {"entryDate": "2026-02-02", "exitDate": "2026-02-05", "why": "外資期貨 z -1.60 ≤ −1.5"}
hi, eqk, neg = ({"2026-02-05": {"chg": c, "sd": 3000.0, "k": c / 3000.0}} for c in (1501.0, 1500.0, -4000.0))
r = S.post_runs(bb, None, [zt], hi)[0]
assert r["exitDate"] == "2026-02-06" and r["exit"] == bb[5]["o"] and r["why"] == S.WHY1 and r["cut"], r
for D1 in (None, {}, eqk, neg, {"2026-02-04": hi["2026-02-05"], "2026-02-06": hi["2026-02-05"]}):      # 沒資料、剛好等於、外資加空、別天的回補 → 照舊 2 天
    r = S.post_runs(bb, None, [zt], D1)[0]
    assert r["exitDate"] == "2026-02-07" and r["why"] == S.WHY2 and not r["cut"], (D1, r)
assert "停損" not in S.WHY1 + S.WHY2 + S.WHYL
ps = S.post_short(bb[:5], None, [zt], [], hi)                             # 第 1 天收盤 → 明天就回補
assert ps["status"] == "cover" and ps["cut"] and ps["day1"] == {"date": "2026-02-05", "chg": 1501, "line": 1500, "k": 0.5}, ps
ps = S.post_short(bb[:5], None, [zt], [], neg)
assert ps["status"] == "hold" and ps["daysLeft"] == 1 and not ps["cut"] and ps["day1"]["chg"] == -4000, ps
ps = S.post_short(bb[:5], None, [zt], [], {})
assert ps["status"] == "hold" and ps["day1"] is None, ps                  # 外資資料還沒到：先照 2 天
ps = S.post_short(bb[:6], None, [zt], [], hi)
assert ps["status"] == "done" and ps["why"] == S.WHY1 and ps["coverDate"] == "2026-02-06", ps
assert S.post_short(bb[:7], None, [zt], [], hi) is None
b2 = [dict(b) for b in bb]; b2[4].update(h=104.5)                         # 第 1 天就碰停損：停損優先
assert S.post_runs(b2, None, [zt], hi)[0]["why"] == "碰到停損"
b2 = [dict(b) for b in bb]; b2[5].update(no=101.0, nh=105.5)              # 第 1 天晚上夜盤緊急停損：先於隔天開盤回補
assert S.post_runs(b2, None, [zt], hi)[0]["why"] == "夜盤緊急停損"
nx = {"entryDate": "2026-02-06", "exitDate": None, "why": ""}             # 隔天就有多單進場：原因寫多單
r = S.post_runs(bb, nx, [zt], hi)[0]
assert r["exitDate"] == "2026-02-06" and r["why"] == S.WHYL and r["cut"], r
r = S.post_runs(bb, nx, [zt], neg)[0]
assert r["exitDate"] == "2026-02-06" and r["why"] == S.WHYL, r
assert not S.busy_open("2026-02-06", [(None, [S.post_runs(bb, None, [zt], hi)[0]])])       # 回補那個開盤可以進別的單
# 下一個 08:45 過了沒
from datetime import datetime as DT
for d, now, want in (("2026-12-22", DT(2026, 12, 22, 17, 0), ""), ("2026-12-22", DT(2026, 12, 23, 8, 44), ""), ("2026-12-22", DT(2026, 12, 23, 8, 45), "now"),
                     ("2026-12-22", DT(2026, 12, 23, 13, 45), "next"), ("2026-12-24", DT(2026, 12, 25, 9, 0), ""), ("2026-12-24", DT(2026, 12, 28, 8, 0), ""), ("2026-12-24", DT(2026, 12, 28, 9, 0), "now")):
    assert S.cover_late(d, now) == want, (d, now, S.cover_late(d, now))
# 推播：1 天／2 天的原因、時間過了、資料晚到補推一次，同一則不重複
sent, keep = [], (S.swing.send, S.now_tpe)
S.swing.send = lambda t, b, p=3: (sent.append((t, b)) or True, "ok")
def push(ps, dt, tmp_, now):
    S.now_tpe = lambda: now
    sent.clear()
    out_ = {"systems": {"soxLong": {"pending": None, "lastClosed": None}, "txShort": {"pending": None, "lastClosed": None}, "txLong": {}}, "postShort": ps,
            "tx": {"date": dt, "close": 100.0, "atr": 2.0}, "sox": {"atr": 1.0}, "foreignDay": {"rows": [], "next": 1617}, "sleeves": {}}
    S.notify(out_, tmp_)
    return list(sent)
tmp2 = tempfile.mkdtemp()
m = push(S.post_short(bb[:4], {"entryDate": "2026-02-02"}, [], [("exit", "外資期貨 z -1.60 ≤ −1.5", "2026-02-04")]), "2026-02-04", tmp2, DT(2026, 2, 4, 17, 0))
assert len(m) == 1 and "抱 1～2 天" in m[0][0] and "1,617 口" in m[0][1], m
c1 = S.post_short(bb[:5], None, [zt], [], hi)
m = push(c1, "2026-02-05", tmp2, DT(2026, 2, 5, 17, 0))
assert len(m) == 1 and m[0][0] == "台指｜明天 08:45 開盤回補空單" and "1,501 口" in m[0][1] and "只放空 1 天" in m[0][1] and "還沒回補" not in m[0][1], m
assert push(c1, "2026-02-05", tmp2, DT(2026, 2, 5, 18, 0)) == []                       # 同一則不重複
d1_ = S.post_short(bb[:6], None, [zt], [], hi)
assert push(d1_, "2026-02-06", tmp2, DT(2026, 2, 6, 17, 0)) == []                      # 昨晚推過了 → 不補推
m = push(c1, "2026-02-05", tempfile.mkdtemp(), DT(2026, 2, 6, 10, 0))
assert "照規則 08:45 就該回補" in m[0][0] and "現在就回補" in m[0][1], m
tmp3 = tempfile.mkdtemp()
m = push(d1_, "2026-02-06", tmp3, DT(2026, 2, 6, 17, 0))
assert len(m) == 1 and "晚到" in m[0][1] and "下一個 08:45" in m[0][1], m               # 第 1 天的外資資料隔天才到
assert push(d1_, "2026-02-06", tmp3, DT(2026, 2, 6, 18, 0)) == []
m = push(S.post_short(bb[:6], None, [zt], [], neg), "2026-02-06", tempfile.mkdtemp(), DT(2026, 2, 6, 17, 0))
assert "放空 2 天到期" in m[0][1] and "標準差" not in m[0][1], m
assert push(S.post_short(bb[:5], None, [zt], [], neg), "2026-02-05", tempfile.mkdtemp(), DT(2026, 2, 5, 17, 0)) == []
S.swing.send, S.now_tpe = keep
print("test_signals 23 OK")

# 24 CFTC 一週公布兩次（2026/12/16 起）：每週只取一份、比 2 週前
from datetime import date, datetime, timedelta, timezone
old = {(date(2025, 6, 3) + timedelta(days=7 * i)).isoformat(): 1000.0 * (i % 5) for i in range(80)}     # 週二
old = {d: v for d, v in old.items() if d < "2026-12-14"}
assert S.weekly_cftc(old) == old                                          # 舊的一週一份：完全不變
sm = {**old, "2026-12-14": 1.0, "2026-12-16": 2.0, "2026-12-21": 3.0}
T8 = timezone(timedelta(hours=8))
wk = S.weekly_cftc(sm, None, datetime(2026, 12, 24, 6, 0, tzinfo=T8))
assert "2026-12-14" not in wk and wk["2026-12-16"] == 2.0 and "2026-12-21" not in wk            # 週一那份先不用
wk = S.weekly_cftc(sm, None, datetime(2026, 12, 26, 5, 20, tzinfo=T8)); assert "2026-12-21" not in wk
wk = S.weekly_cftc(sm, None, datetime(2026, 12, 26, 6, 0, tzinfo=T8)); assert wk["2026-12-21"] == 3.0     # 聖誕週沒有週三那份 → 週六早上用週一的
sm.update({"2026-12-28": 4.0, "2026-12-30": 5.0})
late = {"2026-12-30": "2027-01-05"}                                        # 元旦週：週三那份延到 1/4 公布
wk = S.weekly_cftc(sm, late, datetime(2027, 1, 6, 6, 0, tzinfo=T8)); assert wk["2026-12-28"] == 4.0 and "2026-12-30" not in wk
wk = S.weekly_cftc(sm, {"2026-12-30": "2027-01-02"}, datetime(2027, 1, 6, 6, 0, tzinfo=T8)); assert wk["2026-12-30"] == 5.0 and "2026-12-28" not in wk
assert [S.release(d) for d in ("2026-12-08", "2026-12-16", "2026-12-21", "2026-12-28")] == ["2026-12-11", "2026-12-18", "2026-12-25", "2027-01-01"]
tmp4 = tempfile.mkdtemp()
with open(os.path.join(tmp4, "cftc_nq.csv"), "w") as fh:
    fh.write("date,net\n2026-12-08,5\n2026-12-16,6\n")                  # 舊格式沒有 seen 也讀得到
n_, s_ = S.update_cftc(tmp4, True, {})
assert n_ == {"2026-12-08": 5.0, "2026-12-16": 6.0} and s_ == {}
keep_f, keep_n = S.fetch_cftc_year, S.now_tpe
S.fetch_cftc_year = lambda y: {"2026-12-21": 7.0}; S.now_tpe = lambda: datetime(2026, 12, 24, 5, 20, tzinfo=T8)
n_, s_ = S.update_cftc(tmp4, False, {})
assert s_ == {"2026-12-21": "2026-12-24"} and S.load_seen(os.path.join(tmp4, "cftc_nq.csv")) == s_ and S.load_cftc(os.path.join(tmp4, "cftc_nq.csv")) == n_
S.fetch_cftc_year, S.now_tpe = keep_f, keep_n
assert S.us_when("2026-12-24").startswith("12/28（一）台北 22:30") and S.us_tonight("2026-12-24").startswith("今晚") and S.us_tonight("2026-07-03").startswith("7/6")
print("test_signals 24 OK")

import json
# 25 「行情差」（lev8，2026/12/24 提醒、12/25 起正式規則）：帳戶離高點 15% → 下一筆 0.8 倍；回到 5% 以內 → 恢復；抱著的單不變
def flat8(cl):
    return [{"d": f"2026-0{3 + i // 28}-{i % 28 + 1:02d}", "o": cl[i - 1] if i else c, "h": c, "l": c, "c": c, "atr": 1.0} for i, c in enumerate(cl)]
T = lambda bs, a, b=None, why="外資期貨 z -1.60 ≤ −1.5": {"entryDate": bs[a]["d"], "exitDate": bs[b]["d"] if b else None, "exit": bs[b]["o"] if b else None, "why": why if b else "", "size": 1.0, "adds": []}
S.LIVE_START, S.RULE_START = "2026-12-10", "2026-03-01"
# 第 1 筆 2.5 倍：100→94（−15%）；抱著那筆不變，回到 100 出場；第 2 筆在「成立後、恢復前」進場 → 2.0 倍；第 3 筆恢復後 → 2.5 倍
bs = flat8([100, 100, 94, 95, 95, 97, 100, 100, 110, 110])
v = S.lev8_state(bs, (T(bs, 1), [], []), [], (None, [], []), [])
assert S.LIVE_START == "2026-12-10" and v["start"] == "2026-03-01"                       # 全域變數還原
assert v["spans"] == [[bs[2]["d"], bs[6]["d"]]] and not v["on"] and v["dd"] == 0, v      # 94＝−15% 成立、97＝−7.5% 還沒、100 恢復
a = S.rule_equity
S.LIVE_START = "2026-03-01"
e = a(bs, (T(bs, 1), [], []), [], (None, [], []), [], live8=True)
assert abs(e["eq"] - (1 + 2.5 * .10)) < 1e-4, e                                          # 抱著的單：成立以後倍數不變
e = a(bs, (T(bs, 4), [T(bs, 1, 3)], []), [], (None, [], []), [], live8=True)               # 1 筆賠 6 點（−15%）出場，第 2 筆 95 進場打 8 折
z0, e0 = 1 - 2.5 * .06, e
assert abs(e["eq"] - z0 * (1 + 2.0 * (110 / 95 - 1))) < 1e-3, e
p2 = dict(T(bs, 4), adds=[{"date": bs[7]["d"], "px": 100.0, "to": 2.5}])
e2 = a(bs, (p2, [T(bs, 1, 3)], []), [], (None, [], []), [], live8=True)
q100 = z0 * (1 + 2.0 * (100 / 95 - 1))
assert abs(e2["eq"] - (q100 + max(z0 * 2.0 / 95, q100 * 2.0 / 100) * 10)) < 1e-3, e2      # 8 折進場的單補口數也只補到 8 折的目標
n = a(bs, (T(bs, 4), [T(bs, 1, 3)], []), [], (None, [], []), [])
assert abs(n["eq"] - z0 * (1 + 2.5 * (110 / 95 - 1))) < 1e-3 and "on" not in n, n          # 不開 live8、沒給 cut：標準倍數
c8 = lambda d: S.cut_at({"spans": [[bs[2]["d"], None]]}, d)
n = a(bs, (dict(T(bs, 4), cut=True), [T(bs, 1, 3)], []), [], (None, [], []), [], cut=c8)
assert abs(n["eq"] - e0["eq"]) < 1e-9 and "on" not in n, (n, e0)                           # 給 lev8 的 spans：和自己算狀態的結果一樣
# 小帳戶 1.5 倍那一份（SMALL_FROM 以後進場才算）：多單 3.75 倍、放空最多 3.75 倍；行情差時一樣只用 0.8 倍、不加大
keepf, S.swing.SMALL_FROM = S.swing.SMALL_FROM, "2026-03-01"
n = a(bs, (T(bs, 4), [], []), [], (None, [], []), [], small=True)
assert abs(n["eq"] - (1 + 3.75 * (110 / 95 - 1))) < 1e-3, n
n = a(bs, (T(bs, 4), [], []), [], (None, [], []), [], small=True, cut=c8)
assert abs(n["eq"] - (1 + 2.0 * (110 / 95 - 1))) < 1e-3, n
r1 = {"entryDate": bs[4]["d"], "entry": 95.0, "exitDate": bs[6]["d"], "exit": 97.0, "why": "放空 2 天到期"}
assert abs(a(bs, (None, [], []), [r1], (None, [], []), [], small=True)["eq"] - (1 - 3.75 * 2 / 95)) < 1e-3
sh = {"entryDate": bs[4]["d"], "entry": 95.0, "exitDate": bs[6]["d"], "exit": 97.0, "why": "台指做多進場", "size": 1.0}
assert abs(a(bs, (None, [], []), [], (None, [sh], []), [], small=True)["eq"] - (1 - 1.25 * 2 / 95)) < 1e-3          # 美國散戶放空不加大
assert abs(a(bs, (None, [], []), [], (None, [sh], []), [], small=True, cut=c8)["eq"] - (1 - 1.0 * 2 / 95)) < 1e-3   # 行情差 ×0.8
S.swing.SMALL_FROM = keepf
# settle8：狀態和照它縮小的多單互相一致；simulate(cut) 只改倍數，進出場和停損不變
import random as _r
_r.seed(3); px, bz = 100.0, []
for i in range(260):
    o = px; px = max(20.0, px * (1 + _r.gauss(0, .012) - (.012 if 60 < i < 100 else 0))); bz.append({"d": (__import__("datetime").date(2026, 3, 1) + __import__("datetime").timedelta(days=i)).isoformat(), "o": o, "h": max(o, px) * 1.004, "l": min(o, px) * .996, "c": px})
S.swing.add_atr(bz)
ev = {}
for i in range(25, 255, 17):
    ev.setdefault(i, []).append(("enter", "z", bz[i - 1]["d"])); ev.setdefault(i + 13, []).append(("exit", "外資期貨 z -1.60 ≤ −1.5", bz[i + 12]["d"]))
R0 = {"txL": S.simulate(bz, ev, +1, topup=True, add=True), "evL": ev, "sizes": {}, "runs": [], "txS": (None, [], [])}
v, L8 = S.settle8(bz, R0, [])
assert v["spans"] and v == S.lev8_state(bz, L8, [], R0["txS"], []), v
assert [(t["entryDate"], t["exitDate"], t["exit"]) for t in L8[1]] == [(t["entryDate"], t["exitDate"], t["exit"]) for t in R0["txL"][1]]
for t in L8[1] + ([L8[0]] if L8[0] else []):
    assert bool(t.get("cut")) == S.cut_at(v, t["entryDate"]), t
assert any(t.get("cut") for t in L8[1]) and not all(t.get("cut") for t in L8[1])
s8 = S.simulate(bz, ev, +1, topup=True, add=True, small=True, cut=lambda d: S.cut_at(v, d))
assert all(bool(t.get("cut")) == S.cut_at(v, t["entryDate"]) for t in s8[1])
run = {"entryDate": bs[4]["d"], "entry": 95.0, "exitDate": bs[6]["d"], "exit": 97.0, "why": "放空 2 天到期"}
e = a(bs, (None, [T(bs, 1, 3)], []), [run], (None, [], []), [], live8=True)
assert abs(e["eq"] - z0 * (1 - 2.5 * 1.25 * .8 * 2 / 95)) < 1e-3 and e["on"], e            # 放空也打折
S.LIVE_START = "2026-12-10"
# 進場日 → 要不要打折：成立當天收盤之後的下一個開盤才算，恢復當天開盤還算
sp = {"spans": [["2026-03-03", "2026-03-07"], ["2026-04-01", None]]}
assert [S.cut_at(sp, d) for d in ("2026-03-03", "2026-03-04", "2026-03-07", "2026-03-08", "2026-04-01", "2026-04-02")] == [False, True, True, False, False, True]
assert not S.cut_at(None, "2026-03-04") and not S.cut_at({}, "2026-03-04")
# 推播：開始、恢復各一次；第一次上線是「正常」不推；0050 收盤還沒到不推；推失敗下次再推
sent, keep = [], S.swing.send
okk = [True]
S.swing.send = lambda t, b, p=3: (sent.append((t, b)) or okk[0], "ok")
def push8(on, dd, tmp_, wait=False, pend=None, ps=None):
    sent.clear()
    S.notify({"systems": {"soxLong": {"pending": None, "lastClosed": None}, "txShort": {"pending": None, "lastClosed": None}, "txLong": {"pending": pend}}, "postShort": ps,
              "tx": {"date": "2026-04-02", "close": 40000.0, "atr": 1200.0}, "sox": {"atr": 1.0}, "foreignDay": {"rows": [], "next": 1617}, "sleeves": {}, "usFilter": {"size": .5}, "etf": {"close": 90.0},
              "lev8": {"on": on, "dd": dd, "peakDate": "2026-03-01", "onAt": -15, "offAt": -5, "k": .8, "wait": wait, "spans": []}}, tmp_)
    return list(sent)
t8 = tempfile.mkdtemp()
os.environ["SWING_CAPITAL"] = "1000000"
assert push8(False, -.01, t8) == [] and push8(False, -.12, t8) == []
assert push8(True, -.152, t8, wait=True) == []
okk[0] = False; assert len(push8(True, -.152, t8)) == 1
okk[0] = True; m = push8(True, -.152, t8)
assert len(m) == 1 and "行情差：下一筆進場起只用 0.8 倍" in m[0][0] and "（3/1）-15.2%" in m[0][1] and "全倉是 微台 5 口" in m[0][1] and "本來 微台 6 口" in m[0][1] and "1.5 倍" not in m[0][1], m
assert push8(True, -.09, t8) == []
m = push8(False, -.049, t8)
assert len(m) == 1 and m[0][0] == "台指｜恢復平常的口數" and "剩 4.9%" in m[0][1] and "之後進場的單恢復平常的口數" in m[0][1], m
assert push8(False, -.02, t8) == []
m = push8(True, -.16, tempfile.mkdtemp(), pend={"action": "enter", "why": "x", "signalDate": "2026-04-02"})
assert "明天 08:45 做多那筆：微台 2 口" in m[0][1] and "本來 微台 3 口" in m[0][1], m       # 半倉：2.5×0.5＝1.25 倍 → 3 口；0.8 倍 1.0 倍 → 2 口＋正2
m = push8(True, -.16, tempfile.mkdtemp(), ps={"status": "pending", "entryDate": None, "stopDist": 2400, "nightDist": 3000})
assert len(m) == 2 and "放空那筆：微台 6 口（本來 微台 7 口）" in m[0][1] and "賣：微台 6 口（資金以 100 萬算，行情差已用 0.8 倍）" in m[1][1], m
os.environ["SWING_CAPITAL"] = "450000"                        # 小帳戶：1.5 倍先關掉，也只用 0.8 倍
m = push8(True, -.16, tempfile.mkdtemp())
assert "小帳戶的 1.5 倍也先關掉" in m[0][1] and "全倉是 微台 2 口" in m[0][1] and "本來 微台 4 口" in m[0][1], m      # 0.8：2.0 倍＝2.3 口；1.5：3.75 倍＝4.3 口
m = push8(False, -.04, (lambda d: (json.dump({"lev8": "on"}, open(os.path.join(d, "signals_state.json"), "w")), d)[1])(tempfile.mkdtemp()))
assert m[0][0] == "台指｜恢復 1.5 倍", m
os.environ.pop("SWING_CAPITAL"); S.swing.send = keep
print("test_signals 25 OK")

# 26 規則帳戶掉到 −25%／−35% 的推播（2026/12/24）：各推一次，在線附近來回不重複，回升 5 個百分點才解除
assert [S.acct_level(d, w) for d, w in ((-.249, 0), (-.25, 0), (-.349, 1), (-.35, 1), (-.36, 0), (-.24, 1), (-.201, 1), (-.199, 1), (-.31, 2), (-.299, 2), (-.1, 2), (0, 0))] == [0, 1, 1, 2, 2, 1, 1, 0, 2, 1, 0, 0]
sent, keep, okk = [], S.swing.send, [True]
S.swing.send = lambda t, b, p=3: (sent.append((t, b, p)) or okk[0], "ok")
def pusha(dd, tmp_, wait=False, pend=None, ps=None, short=None, health=True, small=None):
    sent.clear()
    S.notify({"systems": {"soxLong": {"pending": None, "lastClosed": None}, "txShort": {"pending": short, "lastClosed": None}, "txLong": {"pending": pend}}, "postShort": ps,
              "tx": {"date": "2027-04-02", "close": 40000.0, "atr": 1200.0}, "sox": {"atr": 1.0}, "foreignDay": {"rows": [], "next": 1617}, "sleeves": {},
              "health": {"conf": 52, "light": "yellow", "date": "2027-04-01"} if health else None, "ruleAccount": {"start": "2026-12-10", "dd": dd, **({"small": {"dd": small}} if small is not None else {})}, "lev8": {"on": False, "dd": -.01, "wait": wait}, "etf": {"close": 90.0}}, tmp_)
    return list(sent)
ta = tempfile.mkdtemp()
os.environ["SWING_CAPITAL"] = "1000000"                                                     # 標準倍數
assert pusha(-.24, ta) == [] and pusha(-.26, ta, wait=True) == []
okk[0] = False; assert len(pusha(-.26, ta)) == 1
okk[0] = True; m = pusha(-.26, ta)
assert len(m) == 1 and m[0][0] == "台指｜規則帳戶掉 25%，要檢查" and "掉了 26.0%，回測最多掉 21.2%" in m[0][1] and "現在 52%，黃燈（4/1）" in m[0][1] and "照常做" in m[0][1] and m[0][2] == 4, m
assert pusha(-.24, ta) == [] and pusha(-.255, ta) == []
m = pusha(-.352, ta)
assert len(m) == 1 and m[0][0] == "台指｜規則帳戶掉 35%，先暫停" and "新的進場先不要做。" in m[0][1] and "停損照掛" in m[0][1] and m[0][2] == 5, m
assert pusha(-.33, ta) == [] and pusha(-.36, ta) == []
assert pusha(-.19, ta) == [] and len(pusha(-.27, ta)) == 1                                  # 解除後再掉下去會再推
m = pusha(-.40, tempfile.mkdtemp(), pend={"action": "enter", "why": "x", "signalDate": "2027-04-02"}, health=False)
assert len(m) == 1 and "那筆也是" in m[0][1] and "規則健康檢查" in m[0][1], m                  # 一次掉過兩條線只推暫停；沒有健康檢查資料也不會出錯
m = pusha(-.40, tempfile.mkdtemp(), ps={"status": "pending", "entryDate": None, "stopDist": 2400, "nightDist": 3000}, short={"action": "enter", "why": "美國散戶 z", "signalDate": "2027-04-02"})
assert len(m) == 3 and m[0][0].endswith("先暫停") and all(x[1].startswith(S.PAUSED) for x in m[1:]), m   # 暫停中：進場的推播第一行提醒
m = pusha(-.1, tempfile.mkdtemp(), ps={"status": "pending", "entryDate": None, "stopDist": 2400, "nightDist": 3000})
assert len(m) == 1 and S.PAUSED not in m[0][1], m
# 帳戶低於 100 萬看 1.5 倍那一份、100 萬以上看標準倍數；兩份的級數都記，暫停也各看各的（2026/12/25）
os.environ["SWING_CAPITAL"] = "450000"
td_ = tempfile.mkdtemp()
assert pusha(-.18, td_, small=-.29) == []                    # 1.5 倍那一份的檢查線是 −30%
m = pusha(-.2, td_, small=-.31)
assert len(m) == 1 and "掉 30%，要檢查" in m[0][0] and "用你的 1.5 倍" in m[0][1] and "掉了 31.0%" in m[0][1] and f"回測最多掉 {-S.HIST['txLong']['acctDDS']:.1f}%" in m[0][1], m
m = pusha(-.27, td_, small=-.36)
assert len(m) == 1 and "先暫停" in m[0][0] and json.load(open(os.path.join(td_, "signals_state.json")))["acctS"] == 2 and json.load(open(os.path.join(td_, "signals_state.json")))["acct"] == 1, m
assert S.paused(td_, 450000) and not S.paused(td_, 1000000) and not S.paused(tempfile.mkdtemp(), 450000)
os.environ["SWING_CAPITAL"] = "1200000"
m = pusha(-.27, tempfile.mkdtemp(), small=-.36)
assert len(m) == 1 and "要檢查" in m[0][0] and "1.5 倍" not in m[0][1], m
os.environ.pop("SWING_CAPITAL")
tk = S.track("txLong", None, [], b0, 1, {"dd": -.26, "small": {"dd": -.36}})
assert tk["level"] == "check" and tk["small"]["level"] == "stop" and "small" not in tk["acct"] and tk["small"]["checkPct"] == -30 and tk["small"]["stopPct"] == tk["stopPct"] == -35, tk
assert S.track("txLong", None, [], b0, 1, {"dd": -.24, "small": {"dd": -.29}})["small"]["level"] == "ok"
# 美國散戶放空：口數寫在推播裡；行情差 ×0.8；不夠 1 口但停損不到 15% 就做 1 口
assert S.retail_lots(1000000, 40000, 1200) == 3 and S.retail_lots(1000000, 40000, 1200, True) == 2 and S.retail_lots(300000, 40000, 1200) == 1 and S.retail_lots(100000, 40000, 1200) == 0
# 0050 改用小型 0050 期貨：四捨五入；不夠半口改零股；調整後口數沒變就不推
assert [S.srf_lots(450000, w, 89.25) for w in (.27, .1, .08, 1.0, 0)] == [1, 1, 0, 5, 0] and "零股約 3.6 萬元" in S.srf_text(450000, .08, 89.25)
def pushe(sl, tmp_, cap="450000"):
    sent.clear(); os.environ["SWING_CAPITAL"] = cap
    S.notify({"systems": {"soxLong": {"pending": None, "lastClosed": None}, "txShort": {"pending": None, "lastClosed": None}, "txLong": {"pending": None}}, "postShort": None, "tx": {"date": "2027-04-01", "close": 40000.0, "atr": 1200.0},
              "sox": {"atr": 1.0}, "sleeves": {"tw": {"date": "2027-04-01", "why": "w", **sl}}, "etf": {"close": 89.25}, "lev8": {"on": False, "dd": 0, "wait": False}}, tmp_)
    os.environ.pop("SWING_CAPITAL"); return list(sent)
m = pushe({"action": "buy", "held": 0.0, "weight": .27}, tempfile.mkdtemp())
assert len(m) == 1 and "08:45" in m[0][0] and "買進小型 0050 期貨" in m[0][0] and "買：小型 0050 期貨 1 口，約帳戶的 27%" in m[0][1], m
assert pushe({"action": "adjust", "held": .27, "weight": .21}, tempfile.mkdtemp()) == []                     # 都是 1 口：不吵
m = pushe({"action": "adjust", "held": .27, "weight": .5}, tempfile.mkdtemp())
assert len(m) == 1 and "調整到：小型 0050 期貨 3 口" in m[0][1], m
m = pushe({"action": "sell", "held": .27, "weight": 0.0}, tempfile.mkdtemp())
assert len(m) == 1 and "賣出小型 0050 期貨" in m[0][0] and "全部出場" in m[0][1], m
# night_free：這段夜盤沒抱單、隔天開盤也沒有、不抱 0050 才算完全空手
tr = lambda a, b, why="外資": {"entryDate": a, "exitDate": b, "why": why}
nf = lambda sy, etf=None: S.night_free("2027-04-01", "2027-04-02", sy, etf or {})
assert nf([(None, [])]) and nf([(None, [tr("2027-03-01", "2027-04-01")])]) and nf([(None, [])], {"2027-04-01": .3})
assert not nf([(None, [tr("2027-03-01", "2027-04-02")])])                    # 隔天 08:45 才出場：晚上還抱著
assert not nf([(None, [tr("2027-04-02", "2027-04-09")])]) and not nf([({"entryDate": "2027-04-01"}, [])]) and not nf([(None, [])], {"2027-04-02": .3})
S.swing.send = keep
print("test_signals 26 OK")

# 27 美國散戶 z 的預估（retail.next，2026/12/24）：週三公布的先給頁面看，規則照舊週六才用
from datetime import date as _d, datetime as _dt, timedelta as _td, timezone as _tz
import random
random.seed(5)
base = {(_d(2026, 12, 8) - _td(days=7 * i)).isoformat(): 15000 + random.gauss(0, 3000) for i in range(80)}
base["2026-12-08"] = 16000
tp = _tz(_td(hours=8))
def nr(extra, seen, t):
    n = {**base, **extra}
    ZU = S.retail_z(S.weekly_cftc(n, seen, t))
    return S.next_retail(n, seen, ZU), ZU
sn = {"2026-12-14": "2026-12-17", "2026-12-16": "2026-12-19", "2026-12-21": "2026-12-24"}
x, ZU = nr({"2026-12-14": 15329, "2026-12-16": 16510, "2026-12-21": 5000}, sn, _dt(2026, 12, 24, 8, 0, tzinfo=tp))
assert max(ZU) == "2026-12-16" and x["report"] == "2026-12-21" and x["final"] and (x["useAt"], x["act"], x["actTw"]) == ("2026-12-26", "2026-12-28", "2026-12-28"), x
x2, ZU2 = nr({"2026-12-14": 15329, "2026-12-16": 16510, "2026-12-21": 5000}, sn, _dt(2026, 12, 26, 6, 0, tzinfo=tp))
assert x2 is None and round(ZU2["2026-12-21"], 2) == x["z"] < 0, (x2, x)                       # 週六開始算，數字就是之前的預估
x, ZU = nr({"2026-12-14": 9000}, {"2026-12-14": "2026-12-17"}, _dt(2026, 12, 17, 8, 0, tzinfo=tp))
assert x["report"] == "2026-12-14" and not x["final"] and x["act"] == "2026-12-21", x          # 平常：週五還會有一份
assert nr({"2026-12-14": 9000, "2026-12-16": 9100}, {"2026-12-14": "2026-12-17", "2026-12-16": "2026-12-19"}, _dt(2026, 12, 19, 5, 20, tzinfo=tp))[0] is None
y = {"2026-12-14": 15329, "2026-12-16": 16510, "2026-12-21": 10384, "2026-12-28": 11000, "2026-12-30": 12000}
assert nr(y, {**sn, "2026-12-28": "2026-12-31", "2026-12-30": "2027-01-05"}, _dt(2027, 1, 5, 8, 0, tzinfo=tp))[0] is None   # 元旦延到週一才公布的那份不會用到
assert nr({}, {}, None)[0] is None and S.next_retail({}, {}, {}) is None
print("test_signals 27 OK")

# 28 結算日前一天提醒換月；跳空單、夜盤單的停用線（兩個版本各記各的，只推自己在做的）（2026/12/25）
def pushr(tmp_, d="2027-01-19", L=None, H=None, ps=None, tw=None, cap="450000", **k):
    sent.clear(); os.environ["SWING_CAPITAL"] = cap
    S.notify({"systems": {"soxLong": {"pending": None, "lastClosed": None}, "txShort": {"pending": None, "lastClosed": None, **(H or {})}, "txLong": {"pending": None, **(L or {})}}, "postShort": ps, "tx": {"date": d, "close": 40000.0, "atr": 1200.0},
              "sox": {"atr": 1.0}, "sleeves": {"tw": {"date": d, "why": "w", "action": "hold", **tw}} if tw else {}, "etf": {"close": 89.25}, "lev8": {"on": False, "dd": 0, "wait": False}, **k}, tmp_)
    os.environ.pop("SWING_CAPITAL"); return list(sent)
okk[0] = True; keep, S.swing.send = S.swing.send, (lambda t, b, p=3: (sent.append((t, b, p)) or okk[0], "ok"))
pos_ = {"pos": {"entryDate": "2027-01-11"}}
tr_ = tempfile.mkdtemp(); m = pushr(tr_, L=pos_)
assert len(m) == 1 and m[0][0] == "台指｜明天結算：08:45 換到 2 月" and "規則手上有：台指多單" in m[0][1] and "把 1 月的平掉" in m[0][1] and "不用加減兩個月的價差" in m[0][1] and m[0][2] == 5, m
assert pushr(tr_, L=pos_) == [] and pushr(tempfile.mkdtemp(), d="2027-01-18", L=pos_) == [] and pushr(tempfile.mkdtemp()) == []          # 只推一次；不是前一天、完全空手都不推
assert pushr(tempfile.mkdtemp(), L={**pos_, "pending": {"action": "exit", "why": "x", "signalDate": "2027-01-19"}}) == []                                   # 明天開盤就出場，不用換
m = pushr(tempfile.mkdtemp(), tw={"held": .5, "want": True, "weight": .5}, ps={"status": "hold", "entryDate": "2027-01-19"})
assert "外資轉空後的空單、小型 0050 期貨" in m[0][1], m
m = pushr(tempfile.mkdtemp(), L={"pending": {"action": "enter", "why": "x", "signalDate": "2027-01-19"}})
assert m[0][0] == "台指｜明天結算：新進場的單做 2 月" and m[0][1] == "明天開盤要新進場的單，直接做 2 月", m
assert S.roll_msg({"tx": {"date": "2026-12-15"}, "systems": {"txLong": pos_, "txShort": {}}})[1] == "台指｜明天結算：08:45 換到 1 月"                                     # 12 月 → 1 月
bad_, ok_ = {"stop": True, "n": 9, "cum": -5.2, "dd": -1.0, "maxDD": -5.2, "line": -5.0}, {"stop": False}
ts_ = tempfile.mkdtemp(); stf = lambda: json.load(open(os.path.join(ts_, "signals_state.json")))
m = pushr(ts_, d="2027-01-05", cap="200000", gap10={"stats": bad_, "statsS": ok_}); assert m == [] and stf()["gap10"] == "stop" and "gap10S" not in stf(), m       # 20 萬、ATR 1200 做 0.5 ATR 那個：0.75 的停了不吵
m = pushr(ts_, d="2027-01-05", cap="200000", gap10={"stats": bad_, "statsS": dict(bad_)}); assert len(m) == 1 and "空手日跳空單先停用" in m[0][0] and "最多從高點回落 5.2 ATR" in m[0][1] and "檢查過才會恢復" in m[0][1] and stf()["gap10S"] == "stop", m
assert pushr(ts_, d="2027-01-05", cap="200000", gap10={"stats": bad_, "statsS": dict(bad_)}) == []
okk[0] = False; m = pushr(ts_, d="2027-01-05", cap="3000000", night={"stats": dict(bad_), "statsS": ok_}); assert len(m) == 1 and "夜盤單先停用" in m[0][0] and "night" not in stf()       # 推失敗：下次再推
okk[0] = True; assert len(pushr(ts_, d="2027-01-05", cap="3000000", night={"stats": dict(bad_), "statsS": ok_})) == 1 and stf()["night"] == "stop"
# 兩招合計從高點賠掉帳戶 15%：推一次，狀態檔只記停用、不寫賠幾 %；推失敗下次再推；資金變大也不會自己恢復；改了 START 才拿掉記號
lv_ = lambda n: {"stats": ok_, "statsS": ok_, "live": [[f"2027-01-{i:02d}", 1200.0, -.8, -.55] for i in range(4, 4 + n)]}
tb_ = tempfile.mkdtemp(); ts_ = tb_
assert pushr(tb_, d="2027-01-11", cap="400000", gap10=lv_(4), night=lv_(5)) == [] and "flat2" not in stf()                                                        # 9 筆 × 0.55 ATR × 3%＝14.9%
okk[0] = False; m = pushr(tb_, d="2027-01-12", cap="400000", gap10=lv_(5), night=lv_(5)); assert len(m) == 1 and "flat2" not in stf()
okk[0] = True; m = pushr(tb_, d="2027-01-12", cap="400000", gap10=lv_(5), night=lv_(5))
assert len(m) == 1 and m[0][0] == "台指｜兩招空手單先停用" and "合計 10 筆，從高點最多賠掉帳戶的 16.5%，超過停用線 15%" in m[0][1] and m[0][2] == 5 and stf() == {**stf(), "flat2": S.gap10.both_key()}, m
assert pushr(tb_, d="2027-01-13", cap="400000", gap10=lv_(5), night=lv_(5)) == [] and "16.5" not in open(os.path.join(tb_, "signals_state.json")).read()
assert pushr(tb_, d="2027-01-13", cap="900000", gap10=lv_(5), night=None) == [] and stf()["flat2"] == S.gap10.both_key() and S.gap10.both_off(tb_, {"tx": {"atr": 1200.0}}, 900000)
kS, S.gap10.START = S.gap10.START, "2027-03-01"; assert pushr(tb_, d="2027-03-01", cap="400000", gap10=lv_(0), night=lv_(5)) == [] and "flat2" not in stf(); S.gap10.START = kS
S.swing.send = keep
print("test_signals 28 OK")

# 29 連買加大：run_rules 用全部交易日的外資 z 算 5 天加總；進場前就夠高＝一進場 1.5 倍；規則帳戶淨值、頁面欄位都跟著算
S.LIVE_START = D[0]
flat_ = [dict(b, o=100.0, h=100.5, l=99.5, c=100.0, atr=1.0, ma=99.0) for b in tx]
noF = lambda d: {"skip": False, "half": True, "size": 0.5, "text": ""}
zz_ = {d: 0.0 for d in D}; zz_[D[110]] = 2.0; zz_.update({D[k]: 1.45 for k in (111, 112, 113)}); zz_[D[114]] = 1.4      # 加總 7.75（第 114 根收盤）
R_ = S.run_rules(flat_[:116], [], zz_, {}, {}, noF); p = R_["txL"][0]
assert R_["boost"][D[114]] == 7.75 and D[3] not in R_["boost"] and p["boost"]["date"] == D[115] and p["adds"][-1] == {"date": D[115], "px": 100.0, "kind": "boost", "from": 1.25, "to": 1.88}, p
q = S.run_rules(flat_[:115], [], zz_, {}, {}, noF)["txL"]; assert q[2][-1][0] == "boost" and "加總 +7.75 ≥ +7.5" in q[2][-1][1] and "boost" not in q[0], q
o_ = {"foreign": {"z": 1.4}, "retail": {"z": 0.0}}; dsc = S.describe("txLong", *q, flat_[:115], 1, o_)
assert dsc["status"] == "boost" and dsc["pending"]["action"] == "boost" and dsc["pending"]["boost"] and dsc["lev"]["boost"] is None and abs(dsc["lev"]["boostTo"] - 1.875) < 1e-3, dsc
z6 = dict(zz_, **{D[k]: 1.4 for k in (106, 107, 108, 109)}); q = S.run_rules(flat_[:111], [], z6, {}, {}, noF)["txL"]; dsc = S.describe("txLong", *q, flat_[:111], 1, o_)
assert not q[0] and dsc["status"] == "enter" and dsc["pending"]["boost"] and "加到 1.5 倍" in dsc["pending"]["why"], dsc
R6 = S.run_rules(flat_[:112], [], z6, {}, {}, noF); p = R6["txL"][0]; assert p["adds"][0]["date"] == p["entryDate"] == D[111] and p["adds"][0]["to"] == 1.88, p
up_ = flat_[:111] + [dict(flat_[111], c=101.0, h=101.0)]; q = S.run_rules(up_, [], z6, {}, {}, noF)      # 進場當天漲 1%：規則帳戶賺 1.88%（不是 1.25%）
assert abs(S.rule_equity(up_, q["txL"], [], (None, [], []), [])["eq"] - 1.0188) < 1e-6, S.rule_equity(up_, q["txL"], [], (None, [], []), [])
out_ = {"tx": {"close": 40000, "atr": 400}, "usFilter": {"size": 0.5}, "lev8": {}, "systems": {"txLong": {"pending": {"action": "enter", "boost": True}}}}
assert S.qty(out_, 2000000) == S.swing.lots_text(S.swing.split(2000000, 40000, 1.875)), S.qty(out_, 2000000)
print("test_signals 29 OK")
