"""tools/swing.py 測試（假資料、不連網）：進場、移動停損、z 出場、碰停損、口數上限。"""
import csv, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import swing as S
os.environ["SWING_SMALL"] = "0"        # 前面都測標準倍數；小帳戶加大在最後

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
# ---------- 小帳戶加大（2026/12/25 起）：低於 100 萬 ×1.5、總槓桿最多 3.75 倍 ----------
os.environ["SWING_SMALL"] = "1"
assert SW.tier(999999) == (1.5, 3.75) and SW.tier(1000000) == (1.0, 3.0) and SW.tier(0) == (1.0, 3.0)
os.environ["SWING_SMALL"] = "0"; assert SW.tier(400000) == (1.0, 3.0); os.environ["SWING_SMALL"] = "1"
near = lambda a, b: abs(a - b) < 1e-9
# 波動小（ATR 1%）：標準 2.5／半倉 1.25／VIX 3.0／放空 3.125；小帳戶 3.75／1.875／3.75／3.75
for cap, w in ((2000000, (2.5, 1.25, 3.0, 3.125)), (400000, (3.75, 1.875, 3.75, 3.75))):
    got = [SW.long_lev(40000, 400, cap, k) for k in (1, .5, 1.5)] + [SW.post_lev(40000, 400, cap, 1.25)]
    assert all(near(a, b) for a, b in zip(got, w)), (cap, got)
# 波動大（2ATR＝8%）：停損一次最多虧 15%／22.5%；VIX 加大 3.0（2.8125→不到上限）／3.75
for cap, w in ((2000000, (1.875, .9375, 2.8125, 2.34375)), (400000, (2.8125, 1.40625, 3.75, 3.515625))):
    got = [SW.long_lev(40000, 1600, cap, k) for k in (1, .5, 1.5)] + [SW.post_lev(40000, 1600, cap, 1.25)]
    assert all(near(a, b) for a, b in zip(got, w)), (cap, got)
# 狀態兩份都在算：進出場、停損相同，小帳戶目標 3.75 倍、比較早補口數；資金大小只決定推播看哪一份；公開檔永遠是 40 萬
tmp2 = tempfile.mkdtemp(); sent = []
keep = SW.send; SW.send = lambda t, m, p=3: (sent.append((t, m)) or True, "ok")
bars, z2 = list(base), {}
def go(cap, d, z=None):
    bars.append(d)
    if z is not None:
        z2[d[0]] = z
    z2.setdefault(d[0], 0.1)
    os.environ["SWING_CAPITAL"] = str(cap); sent.clear()
    return run(tmp2, bars, z2, d[0])
z2.update({b_[0]: 0.1 for b_ in base}); run(tmp2, bars, z2, base[-1][0])
o = go(2000000, (day(31), (10310, 10410, 10210, 10315)), 1.8)
assert o["capital"] == 400000 and "200 萬" not in o["message"] and "200 萬" in sent[0][1] and "目標 2.50 倍" in sent[0][1] and "低於 100 萬" not in sent[0][1], sent
assert "帳戶低於 100 萬：倍數已經用 1.5 倍，總槓桿最多 3.75 倍" in o["message"] and "目標 3.75 倍" in o["message"], o["message"]
os.environ["SWING_CAPITAL"] = "460000"
o = go(460000, (day(32), (10400, 10900, 10380, 10850)), 1.0)      # +4.3%：小帳戶已低於 9 成（要補），標準的還沒
st2 = json.load(open(os.path.join(tmp2, "swing_state.json")))
a, b_ = st2["pos"], st2["small"]["pos"]
assert a["stop"] == b_["stop"] and a["entry"] == b_["entry"] and a["lev"] == 2.5 and b_["lev"] == 3.75 and b_["mx"] == 3.75 and "mx" not in a, st2
assert st2["pending"] is None and st2["small"]["pending"]["action"] == "add" and "46 萬" not in json.dumps(o, ensure_ascii=False) and "補口數" in sent[0][0], (st2, sent)
assert "460000" not in json.dumps(st2) and "capital" not in json.dumps(st2)
o = go(2000000, (day(33), (10850, 10900, 10700, 10800)), -1.6)
st2 = json.load(open(os.path.join(tmp2, "swing_state.json")))
assert st2["small"]["pos"]["adds"][0]["to"] == 3.75 and not st2["pos"].get("adds") and st2["pending"]["action"] == st2["small"]["pending"]["action"] == "exit", st2
go(2000000, (day(34), (10800, 10850, 10700, 10750)), 0.1)
st2 = json.load(open(os.path.join(tmp2, "swing_state.json")))
assert st2["pos"] is None and st2["small"]["pos"] is None and "trades" not in st2["small"], st2
# 和 signals.simulate(small=True) 一致：同一筆單每天的實際槓桿、補口數日期相同
import signals as SG  # noqa: E402
bz = [dict(x, d=x["d"].replace("2026-", "2027-")) for x in bq]
sm = {"lastBar": bz[23]["d"], "pos": None, "pending": None}
SW.step(sm, bz, {bz[24]["d"]: 2.0}, None, None, 3.75, .225, 3.75)
p2, _, pend2 = SG.simulate(bz, {25: [("enter", "z", bz[24]["d"])]}, +1, start=bz[1]["d"], topup=True, add=True, small=True)
assert abs(SW.eff_lev(p2) - SW.eff_lev(sm["pos"])) < 1e-6 and [x["date"] for x in p2["adds"]] == [x["date"] for x in sm["pos"]["adds"]] and len(p2["adds"]) >= 2, (p2["adds"], sm["pos"]["adds"])
pb = SG.simulate(bq, {25: [("enter", "z", bq[24]["d"])]}, +1, start=bq[1]["d"], topup=True, add=True, small=True)[0]
assert pb["lev"] == 2.5 and "mx" not in pb, pb                       # SMALL_FROM 以前進場的單照舊
# 資金設定的寫法；看不懂時用 40 萬，推播要講，公開紀錄不寫金額
for v, w in (("460000", 460000), ("460,000", 460000), (" 46萬 ", 460000), ("46", 460000), ("NT$ 460,000 元", 460000), ("４６００００", 460000), ("120.5萬", 1205000), ("1000000", 1000000), ("460000.0", 460000), ("", None), ("0", None), ("abc", None), ("四十六萬", None), ("-5", None), (None, None)):
    assert SW.read_capital(v) == w, (v, SW.read_capital(v))
os.environ["SWING_CAPITAL"] = "四十六萬"
assert SW.capital_now() == 400000 and "看不懂" in SW.capital_note()
o = go("四十六萬", (day(35), (10750, 10800, 10700, 10760)), 1.8)
assert "SWING_CAPITAL 看不懂" in sent[0][1] and "看不懂" not in o["message"], sent
os.environ["SWING_CAPITAL"] = "460,000"; assert SW.capital_now() == 460000 and "460" not in SW.capital_note()
SW.send = keep; os.environ.pop("SWING_CAPITAL")
print("test_swing OK")
