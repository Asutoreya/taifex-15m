"""tools/swing.py 測試（假資料、不連網）：進場、移動停損、z 出場、碰停損、口數上限。"""
import csv, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import swing as S

HDR = ["time", "open", "high", "low", "close", "volume", "contract", "session"]


def day(d):
    return f"2026-11-{d:02d}" if d <= 30 else f"2026-12-{d - 30:02d}"


def write_bars(path, bars):
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(HDR)
        for d, (o, h, l, c) in bars:
            # 兩根 15 分K 合成一天；夜盤那根要被忽略
            w.writerow([f"{d} 08:45", o, h, (o + c) / 2, (o + c) / 2, 1, 1, "day"])
            w.writerow([f"{d} 13:30", (o + c) / 2, (o + c) / 2, l, c, 1, 1, "day"])
            w.writerow([f"{d} 15:00", 1, 99999, 1, 1, 1, 1, "night"])


def run(tmp, bars, zs, last_date):
    write_bars(os.path.join(tmp, "tx_15m.csv"), bars)
    hist = [{"date": d, "z": z} for d, z in zs.items() if d <= last_date]
    json.dump({"date": last_date, "z": zs.get(last_date), "history": hist, "text": "t"},
              open(os.path.join(tmp, "foreign.json"), "w"))
    return S.run(tmp)


# 30 天每天振幅 200、緩漲 → ATR20≈200
base = [(day(i), (10000 + i * 10, 10100 + i * 10, 9900 + i * 10, 10000 + i * 10 + 5)) for i in range(1, 31)]
tmp = tempfile.mkdtemp()
zs = {}
# 日合成正確
b = S.add_atr(S.daily_bars((write_bars(os.path.join(tmp, "x.csv"), base[:3]) or os.path.join(tmp, "x.csv"))))
assert len(b) == 3 and b[0]["o"] == 10010 and b[0]["h"] == 10110 and b[0]["c"] == 10015, b[0]

# 第一次執行：沒訊號、空手
o = run(tmp, base, zs, base[-1][0])
assert o["status"] == "flat" and o["pos"] is None, o

# 第 31 天 z=1.8 → pending enter
d31 = (day(31), (10310, 10410, 10210, 10315))
zs[day(31)] = 1.8
o = run(tmp, base + [d31], zs, day(31))
assert o["status"] == "enter" and "微台" in o["message"], o
atr = o["pending"]["atr"]
assert 190 < atr < 230, atr

# 第 32 天開盤進場 10400，大漲到 11000
d32 = (day(32), (10400, 11000, 10380, 10950))
zs[day(32)] = 1.0
o = run(tmp, base + [d31, d32], zs, day(32))
assert o["status"] == "hold" and o["pos"]["entry"] == 10400, o
assert o["pos"]["stop"] >= round(11000 - 3 * 260), o["pos"]   # 移動停損已上移
stop32 = o["pos"]["stop"]
assert stop32 > 10400 - 2 * atr

# 第 33 天 z=−1.6 → 明天出場
d33 = (day(33), (10950, 11050, 10900, 11000))
zs[day(33)] = -1.6
o = run(tmp, base + [d31, d32, d33], zs, day(33))
assert o["status"] == "exit", o

# 第 34 天開盤 11020 出場
d34 = (day(34), (11020, 11100, 10950, 11050))
zs[day(34)] = -1.0
o = run(tmp, base + [d31, d32, d33, d34], zs, day(34))
assert o["status"] == "flat" and o["trades"][-1]["exit"] == 11020 and o["trades"][-1]["pts"] == 620, o
assert "已出場" in o["message"]

# 再進場後跳空跌破停損 → 用開盤價出場
d35 = (day(35), (11050, 11100, 11000, 11060)); zs[day(35)] = 2.0
d36 = (day(36), (11060, 11120, 11000, 11080)); zs[day(36)] = 0.5
d37 = (day(37), (10300, 10350, 10200, 10250)); zs[day(37)] = 0.0
o = run(tmp, base + [d31, d32, d33, d34, d35, d36, d37], zs, day(37))
t = o["trades"][-1]
assert t["entry"] == 11060 and t["exit"] == 10300 and "跳空" in t["why"], t

# 口數：40 萬、價格 39000、ATR 1930 → 停損 9.9% → 目標槓桿 1.52 → 微台 1 口＋正2 約 10.8 萬
L = S.lev_cap(39000, 1930)
sp = S.split(400000, 39000, L)
assert 1.5 < L < 1.53 and sp["micro"] == 1 and sp["etf2"] == 108000 and abs(sp["lev"] - L) < 0.01, (L, sp)
# 低波動：ATR 1.3% → 2.5 倍 → 2 口＋正2 11 萬；停損一次虧的錢不超過 15%
L = S.lev_cap(39000, 507); sp = S.split(400000, 39000, L)
assert L == 2.5 and sp["micro"] == 2 and sp["etf2"] == 110000 and sp["lev"] * 2 * 507 / 39000 < 0.15, (L, sp)
# 資金不夠 1 口：全部用正2；零頭不到 1 萬不買；正2 不會把期貨保證金也用掉
assert S.split(200000, 39000, 1.5) == {"micro": 0, "etf2": 150000, "lev": 1.5, "target": 1.5}
assert S.split(400000, 39000, 1.0)["etf2"] == 0 and S.split(400000, 39000, 1.0)["micro"] == 1
sp = S.split(100000, 39000, 2.5)
assert sp["micro"] == 0 and sp["etf2"] == 90000, sp
assert S.lots_text({"micro": 0, "etf2": 0}) == "資金太少，買不到"

# 外資日期和日K不同 → stale，不推播
o = run(tmp, base + [d31, d32, d33, d34, d35, d36, d37, (day(38), (10250, 10300, 10200, 10260))], zs, day(37))
assert o["stale"] and "⚠" in o["message"]
# 半倉補倉：停損過成本且收盤 ≥ +1R → 隔天開盤補滿，平倉 wR 含補的部分
import swing as SW  # noqa: E402
bb = []
for i in range(40):
    c = 1000 if i < 25 else 1000 + 60 * (i - 24)
    o = bb[-1]["c"] if bb else c
    bb.append({"d": f"2026-03-{i + 1:02d}" if i < 31 else f"2026-04-{i - 30:02d}", "o": o, "h": max(o, c) + 50, "l": min(o, c) - 50, "c": c})
SW.add_atr(bb)
st = {"lastBar": bb[23]["d"], "pos": None, "pending": None, "trades": []}
ev = SW.step(st, bb[:30], {bb[24]["d"]: 2.0}, filt=lambda d: {"skip": False, "half": True, "size": 0.5, "text": "費半弱"})
p0 = st["pos"]
assert p0 and p0["size"] == 0.5 and p0["entryDate"] == bb[25]["d"], p0
assert st["pending"]["action"] == "topup" and p0["stop"] >= p0["entry"] and bb[29]["c"] - p0["entry"] >= 2 * p0["atr0"], st
o = SW.summary(dict(st, _events=ev), bb[:30], {"date": bb[29]["d"], "z": 0.5}, 400000, 2.5, 0.15)
assert o["status"] == "topup" and "補倉" in o["title"], o["title"]
SW.step(st, bb[:36], {bb[35]["d"]: -2.0})
assert st["pos"]["top"]["date"] == bb[30]["d"] and st["pending"]["action"] == "exit", st
SW.step(st, bb, {})
t = st["trades"][-1]
# 補倉照補的當下淨值補到全倉：用淨值重算 wR（進場時淨值＝1、1R＝全倉停損一次）
L, e, x, y = p0["lev"], p0["entry"], bb[30]["o"], t["exit"]
eq = 1 + L * 0.5 / e * (x - e)
eq2 = eq + max(L * 0.5 / e, eq * L / x) * (y - x)
assert t["top"] and [a["kind"] for a in t["adds"]][0] == "topup", t
if len(t["adds"]) == 1:
    assert abs(t["wR"] - (eq2 - 1) / (L * 2 * p0["atr0"] / e)) < 0.011, t
# 補槓桿：2.5 倍進場，收盤漲過 add_price 才觸發，隔天開盤補回 2.5 倍；停損不變；只加不減
bq = []
for i in range(60):
    c = 10000 if i < 25 else 10000 + 100 * (i - 24)
    o = bq[-1]["c"] if bq else c
    bq.append({"d": f"2026-{5 + i // 30:02d}-{i % 30 + 1:02d}", "o": o, "h": max(o, c) + 30, "l": min(o, c) - 30, "c": c})
SW.add_atr(bq)
st = {"lastBar": bq[23]["d"], "pos": None, "pending": None, "trades": []}
seen = None
for i in range(25, 60):
    SW.step(st, bq[:i + 1], {bq[24]["d"]: 2.0})
    p = st["pos"]
    if i == 26:
        ap = SW.add_price(p); assert abs(SW.eff_lev(dict(p), ap) - 2.25) < 1e-6 and 1.07 < ap / p["entry"] < 1.09, ap
    if st["pending"] and st["pending"]["action"] == "add" and not seen:
        seen = i; assert bq[i]["c"] >= ap > bq[i - 1]["c"], (i, ap)
        o = SW.summary(dict(st, _events=[]), bq[:i + 1], {"date": bq[i]["d"], "z": 0.2}, 400000, 2.5, 0.15)
        assert o["status"] == "add" and "補口數" in o["title"] and "停損不變" in o["message"] and o["sizing"]["to"]["lev"] > o["sizing"]["from"]["lev"], o
        stop = p["stop"]
    if seen and i == seen + 1:
        assert p["adds"][0]["date"] == bq[i]["d"] and p["adds"][0]["kind"] == "add" and p["adds"][0]["to"] == 2.5, p
        n1 = p["n"]
assert seen and st["pos"]["n"] >= n1, seen
# 虧錢時（收盤低於進場價）就算槓桿變化也不補
assert not SW.want_add(dict(st["pos"], entry=99999), 12000)
# 選擇權 z 達標：外資期貨 z ≤ −1.5 的同一天不進場（和 signals.py 一致）；期貨 z 中性就進場
for fz, want in ((-1.5, None), (-2.1, None), (-1.49, "enter"), (0.3, "enter"), (None, "enter")):
    bc = [dict(b, ma60=900) for b in bb[:26]]
    st = {"lastBar": bc[24]["d"], "pos": None, "pending": None, "trades": []}
    d = bc[25]["d"]
    ev = SW.step(st, bc, {d: fz} if fz is not None else {}, {d: 2.5})
    assert (st["pending"] or {}).get("action") == want, (fz, st)
    if want is None:
        o = SW.summary(dict(st, _events=ev), bc, {"date": d, "z": fz}, 400000, 2.5, 0.15, {"date": d, "z": 2.5})
        assert o["status"] == "flat" and "外資轉空" in o["message"], o["message"]
# 8 折標準（signals.json 的 lev8）成立時，進場與補口數的推播多一行 8 折的口數；沒成立、沒資料就完全照舊
import json, os, tempfile
td = tempfile.mkdtemp()
def l8(v, out):
    json.dump({"lev8": v} if v else {}, open(os.path.join(td, "signals.json"), "w"))
    return SW.lev8_line(td, out, 1000000, 2.5, 0.15)
ent = {"status": "enter", "pos": None, "close": 40000.0, "atr": 1200, "sizing": {"size": 1.0}}
on, off = {"on": True, "k": .8, "spans": [["2026-03-03", None]]}, {"on": False, "k": .8, "spans": [["2026-03-03", "2026-03-20"]]}
assert "這筆改買 微台 5 口" in l8(on, ent) and "2.00 倍" in l8(on, ent), l8(on, ent)
assert l8(off, ent) is None and l8(None, ent) is None and l8(on, {**ent, "status": "flat"}) is None
add = {"status": "add", "pos": {"entryDate": "2026-03-10"}, "close": 40000.0, "atr": 1200, "sizing": {"equity": 1000000, "to": {"target": 2.5}}}
assert "調整到 微台 5 口" in l8(off, add), l8(off, add)                          # 8 折時進場的單，恢復以後補口數還是 8 折
assert l8(off, {**add, "pos": {"entryDate": "2026-03-23"}}) is None and l8(off, {**add, "status": "hold"}) is None
# 暫停中（signals_state.json 的 acct＝2）：進場的推播先提醒，其他狀態不寫
for v, stt, want in ((2, "enter", True), (1, "enter", False), (2, "hold", False), (2, "exit", False), (None, "enter", False)):
    json.dump({"acct": v} if v is not None else {}, open(os.path.join(td, "signals_state.json"), "w"))
    assert bool(SW.pause_line(td, {"status": stt})) == want, (v, stt)
print("test_swing OK")
