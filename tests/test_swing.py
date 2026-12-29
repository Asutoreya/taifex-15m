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
# 行情差（signals.json 的 lev8）成立時進場：全倉目標 ×0.8、總槓桿最多 2.4 倍，小帳戶也一樣；補倉、補口數只補到那裡；進出場和停損不變
import json, os, tempfile
import signals as SG0  # noqa: E402
v8 = {"on": True, "spans": [[bb[23]["d"], None]]}
cut = lambda d: SG0.cut_at(v8, d)
assert SW.entry_tier("2027-01-05") == (1.0, 3.0) and SW.entry_tier("2027-01-05", True) == (1.5, 3.75) and SW.entry_tier("2026-12-24", True) == (1.0, 3.0)
assert SW.entry_tier("2027-01-05", True, lambda d: True) == SW.entry_tier("2027-01-05", False, lambda d: True) == (0.8, 2.4)
halff = lambda d: {"skip": False, "half": True, "size": 0.5, "text": "費半弱"}
S0 = lambda: {"lastBar": bb[23]["d"], "pos": None, "pending": None, "trades": []}
n0, c0, c1 = S0(), S0(), S0()
SW.step(n0, bb, {bb[24]["d"]: 2.0}, filt=halff, tier_of=lambda d: SW.entry_tier(d))
SW.step(c0, bb, {bb[24]["d"]: 2.0}, filt=halff, tier_of=lambda d: SW.entry_tier(d, False, cut))
SW.step(c1, bb, {bb[24]["d"]: 2.0}, filt=halff, tier_of=lambda d: SW.entry_tier(d, True, cut))
assert c0["pos"]["cut"] and c0["pos"]["mx"] == 2.4 and abs(c0["pos"]["lev"] - .8 * n0["pos"]["lev"]) < 1e-3 and "cut" not in n0["pos"] and "mx" not in n0["pos"], (c0, n0)
assert c0["pos"] == c1["pos"] and c0["pos"]["stop"] == n0["pos"]["stop"] and c0["pos"]["entry"] == n0["pos"]["entry"], (c0, c1)
assert c0["pos"]["top"]["date"] == n0["pos"]["top"]["date"] and c0["pos"]["adds"][0]["kind"] == "topup" and c0["pos"]["adds"][0]["to"] == round(c0["pos"]["lev"], 2) < n0["pos"]["adds"][0]["to"], (c0, n0)
sp_, _, _ = SG0.simulate(bb, {25: [("enter", "z", bb[24]["d"])]}, +1, start=bb[1]["d"], sizes={bb[24]["d"]: .5}, topup=True, add=True, cut=cut)
assert abs(SW.eff_lev(sp_) - SW.eff_lev(c0["pos"])) < 1e-6 and sp_["cut"], sp_                    # 和 signals.simulate(cut=) 一致
# 推播：行情差成立時的口數就是最後的口數（不用自己再打折），另外寫一行說明
st = {"lastBar": bq[23]["d"], "pos": None, "pending": None, "trades": []}
SW.step(st, bq[:25], {bq[24]["d"]: 2.0})
for cap, on, w in ((900000, False, "目標 2.50 倍"), (900000, True, "目標 2.00 倍")):
    o = SW.summary(dict(st, _events=[]), bq[:25], {"date": bq[24]["d"], "z": 2.0}, cap, 2.5, 0.15, cut=on)
    assert o["status"] == "enter" and w in o["message"] and ("行情差：規則帳戶離最高點超過 15%，口數已經只用 0.8 倍" in o["message"]) == on, o["message"]
assert SW.tier_note(400000) == "" and "行情差" in SW.tier_note(400000, True) and "1.5 倍" not in SW.tier_note(400000, True)
# 不分三份（2026/12/28 起）：不論資金多少都用整個帳戶；SPLIT 打開才分
assert not SW.SPLIT and all(SW.share(c) == c for c in (999999, 1000000, 1500000, 50000000))
SW.SPLIT = True; assert SW.share(999999) == 999999 and SW.share(1500000) == 500000; SW.SPLIT = False
# 暫停中（signals_state.json）：進場的推播先提醒，其他狀態不寫；標準倍數看 acct、小帳戶看 acctS
td = tempfile.mkdtemp()
for v, stt, want in ((2, "enter", True), (1, "enter", False), (2, "hold", False), (2, "exit", False), (None, "enter", False)):
    json.dump({"acct": v} if v is not None else {}, open(os.path.join(td, "signals_state.json"), "w"))
    assert bool(SW.pause_line(td, {"status": stt}, 2000000)) == want, (v, stt)
os.environ["SWING_SMALL"] = "1"
json.dump({"acct": 1, "acctS": 2}, open(os.path.join(td, "signals_state.json"), "w"))
assert SW.pause_line(td, {"status": "enter"}, 450000) and not SW.pause_line(td, {"status": "enter"}, 2000000)
os.environ["SWING_SMALL"] = "0"
# 空手那天：今晚、明天有單要看就多一行
sg = {"night": {"next": {"kind": "", "at": "23:00"}, "stats": {}}, "gap10": {"next": {"date": "2026-12-29", "busy": ""}, "stats": {}}}
assert SW.flat_line(sg) == "空手時還有：今晚 23:00 看夜盤單、明天 10:00 看跳空單。有訊號才推播"
assert SW.flat_line({**sg, "night": {"next": {"kind": "cal", "at": "23:00"}}}) == "空手時還有：明天 10:00 看跳空單。有訊號才推播"
lo_ = {"next": {"date": "2026-12-29", "busy": "", "at": "23:00"}, "stats": {}, "live": [[f"2027-01-{i:02d}", 1400.0, -.8, -.55] for i in range(4, 9)]}
assert SW.flat_line({**sg, "tx": {"atr": 1400.0}, "gap10": lo_}) and SW.flat_line({**sg, "tx": {"atr": 1400.0}, "gap10": lo_, "night": {**lo_, "next": sg["night"]["next"]}}) is None   # 兩招合計停用：不再提
assert SW.flat_line({}) is None and SW.flat_line({"gap10": {"next": {"date": "x", "busy": ""}, "stats": {"stop": True}}, "night": None}) is None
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
from_, SW.SMALL_FROM = SW.SMALL_FROM, "2026-01-01"      # 假資料的進場日比 2026/12/25 早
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
assert o["capital"] == 400000 and "200 萬" not in o["message"] and "微台 48 口" in sent[0][1] and "資金以 200 萬算" in sent[0][1] and "那一份" not in sent[0][1] and "目標 2.50 倍" in sent[0][1] and "低於 100 萬" not in sent[0][1], sent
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
SW.SMALL_FROM = from_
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
# ---------- 外資資料比 K 線晚到、官方價晚一點才校正（2026/12/25 修正）：最後一根日K每次都重算，結果要和準時到的一樣 ----------
from datetime import datetime as DT  # noqa: E402
os.environ["SWING_SMALL"] = "0"
sent = []; keep = SW.send; SW.send = lambda t, m, p=3: (sent.append(t) or True, "ok")
def fresh():
    t = tempfile.mkdtemp(); zz = {b_[0]: 0.1 for b_ in base}; run(t, base, zz, base[-1][0]); sent.clear(); return t, zz
late_ = lambda st: {k: st.get(k) for k in ("lastBar", "pos", "pending", "trades", "small")}
state_ = lambda t: json.load(open(os.path.join(t, "swing_state.json")))
D1, D2 = (day(31), (10310, 10410, 10210, 10315)), (day(32), (10400, 11000, 10380, 10950))
# 進場：先跑一次（外資還是前一天），外資到了再跑一次
t1, z1 = fresh(); z1[day(31)] = 1.8; run(t1, base + [D1], z1, day(31))
t2, z2_ = fresh(); o = run(t2, base + [D1], z2_, base[-1][0]); assert o["stale"] and o["status"] == "flat" and not sent, (o["status"], sent)
z2_[day(31)] = 1.8; o = run(t2, base + [D1], z2_, day(31))
assert o["status"] == "enter" and "明天 08:45 開盤做多" in sent[-1] and late_(state_(t2)) == late_(state_(t1)), (o["status"], sent)
n = len(sent); run(t2, base + [D1], z2_, day(31)); assert len(sent) == n and late_(state_(t2)) == late_(state_(t1))       # 再跑一次不重複推、不重複做
# 出場：抱著多單，外資轉空的那天資料晚到
for t, zz in ((t1, z1), (t2, z2_)):
    zz[day(32)] = 1.0; run(t, base + [D1, D2], zz, day(32))
D3 = (day(33), (10950, 11050, 10900, 11000)); z1[day(33)] = -1.7; run(t1, base + [D1, D2, D3], z1, day(33))
o = run(t2, base + [D1, D2, D3], z2_, day(32)); assert o["status"] == "hold" and o["stale"]
z2_[day(33)] = -1.7; o = run(t2, base + [D1, D2, D3], z2_, day(33))
assert o["status"] == "exit" and late_(state_(t2)) == late_(state_(t1)) and state_(t1)["pending"]["action"] == "exit", o["status"]
# 收盤後先用備援的 1 分K（最低價沒碰到停損），官方價到了才發現碰到停損：要改成已出場，而且只記一筆交易
D4 = lambda lo: (day(33), (10950, 11050, lo, 10960)); t3, z3 = fresh(); z3[day(31)] = 1.8; run(t3, base + [D1], z3, day(31)); z3[day(32)] = 1.0; run(t3, base + [D1, D2], z3, day(32))
st = state_(t3)["pos"]["stop"]; z3[day(33)] = 0.5; o = run(t3, base + [D1, D2, D4(st + 5)], z3, day(33)); assert o["status"] == "hold"
o = run(t3, base + [D1, D2, D4(st - 5)], z3, day(33)); q = state_(t3); assert q["pos"] is None and q["small"]["pos"] is None and len(q["trades"]) == 1 and q["trades"][0]["exit"] == st, q["trades"]
run(t3, base + [D1, D2, D4(st - 5)], z3, day(33)); assert len(state_(t3)["trades"]) == 1
# 舊版留下來的狀態（沒有 base）：最後一根已經處理過就不重算
q = state_(t3); q.pop("base"); q["small"].pop("base"); json.dump(q, open(os.path.join(t3, "swing_state.json"), "w")); run(t3, base + [D1, D2, D4(st + 5)], z3, day(33)); assert len(state_(t3)["trades"]) == 1
# 21:00 還沒到齊：推一次「還沒到齊」；補到了就照常
o_ = {"date": "2026-12-28", "foreignDate": "2026-12-24"}
assert SW.no_data(o_, DT(2026, 12, 28, 19, 31)) is None and "外資未平倉" in SW.no_data(o_, DT(2026, 12, 28, 21, 0))[1] and "日K" not in SW.no_data(o_, DT(2026, 12, 28, 21, 0))[1]
assert SW.no_data({"date": "2026-12-28", "foreignDate": "2026-12-28"}, DT(2026, 12, 28, 21, 0)) is None and SW.no_data(o_, DT(2026, 12, 25, 21, 0)) is None       # 齊了、休市
assert "日K、外資未平倉" in SW.no_data({"date": "2026-12-24", "foreignDate": "2026-12-24"}, DT(2026, 12, 28, 21, 3))[1]
t4, z4 = fresh(); sent.clear(); w = base + [("2026-12-28", (10310, 10410, 10210, 10315))]
write_bars(os.path.join(t4, "tx_15m.csv"), w); S.run(t4, now=DT(2026, 12, 28, 17, 0)); assert not sent
S.run(t4, now=DT(2026, 12, 28, 21, 0)); S.run(t4, now=DT(2026, 12, 28, 21, 6)); assert sent == ["日線波段｜今天的資料還沒到齊"], sent
# 和 signals.py 對帳：資料同一天才比；部位或明天的動作不同就提醒
sg = lambda pos, act, d="2026-12-28": {"tx": {"date": d}, "foreign": {"date": d}, "systems": {"txLong": {"pos": pos, "pending": act and {"action": act}}}}
mm = lambda st, s_: SW.mismatch(st, s_, "2026-12-28", "2026-12-28")
assert mm({"pos": None, "pending": None}, sg(None, None)) == "" and mm({"pos": None, "pending": None}, sg(None, "enter", "2026-12-24")) == "" and mm({}, {}) == ""
assert "推播是「空手、明天沒有動作」，頁面是「空手、明天進場」" in mm({"pos": None, "pending": None}, sg(None, "enter"))
assert "頁面是「空手" in mm({"pos": {"entryDate": "2026-12-20"}, "pending": None}, sg(None, None)) and mm({"pos": {"entryDate": "2026-12-20"}, "pending": {"action": "exit"}}, sg({"entryDate": "2026-12-20"}, "exit")) == ""
SW.send = keep
# ---------- 連買加大（2026/12/30 起）：外資期貨 z 5 天加總 ≥ 7.5 → 隔天開盤實際槓桿 ×1.5，一筆一次，上限不變 ----------
bf = SW.add_atr([dict(b, o=10000, h=10030, l=9970, c=10000) for b in bq])      # 價格不動：不會補倉、補口數、碰停損
Z5 = lambda *v: {bq[24 + i]["d"]: x for i, x in enumerate(v)}      # bq[24]＝進場訊號日，bq[25] 開盤進場
ds_ = [b["d"] for b in bq]
assert SW.z_sum(Z5(2, 1.5, 1.504, 1.5, 1), ds_[:29]) == 7.5 and SW.z_sum(Z5(2, 1.5, 1.5, 1.5), ds_[:29]) is None and SW.z_sum(Z5(2, 1.5, 1.5, 1.5, 1), ds_[:30]) is None
half = lambda d: {"skip": False, "half": True, "size": 0.5, "text": "費半弱"}
def walk(zm, n, filt=None, tier_of=None, bars=bf, a=24):
    st = {"lastBar": bars[a - 1]["d"], "pos": None, "pending": None, "trades": []}; ev = SW.step(st, bars[:n], zm, filt=filt, tier_of=tier_of); return st, ev
near_ = lambda a, b, e=.02: abs(a - b) < e
hot = Z5(2, 1.5, 1.5, 1.5, 1, 0, 0, 0, 0, 0)                       # 第 5 天（bq[28]）收盤加總剛好 7.5
st, _ = walk(hot, 28, half); assert st["pending"] is None and "boost" not in st["pos"], st
st, ev = walk(hot, 29, half); p = st["pos"]; e0_ = SW.eff_lev(p)
assert st["pending"]["action"] == "boost" and st["pending"]["boost"] == 7.5 and st["pending"]["signalDate"] == bq[28]["d"], st["pending"]
o = SW.summary(dict(st, _events=ev), bf[:29], {"date": bq[28]["d"], "z": 1.0, "history": [{"date": d, "z": z} for d, z in hot.items() if d <= bq[28]["d"]]}, 400000, 2.5, 0.15)
assert o["status"] == "boost" and "加大（外資連買）" in o["title"] and "只加這一次" in o["message"] and "停損不變" in o["message"] and "+7.50（≥+7.5）" in o["message"] and "加完碰到停損約虧資金" in o["message"] and o["zSum"] == 7.5, o["message"]
assert near_(o["sizing"]["to"]["target"], e0_ * 1.5) and o["sizing"]["to"]["lev"] > o["sizing"]["from"]["lev"], o["sizing"]
stop_ = p["stop"]; SW.step(st, bf[:30], hot, filt=half); p = st["pos"]
assert p["boost"]["date"] == bq[29]["d"] and p["adds"][-1]["kind"] == "boost" and near_(p["adds"][-1]["to"], p["adds"][-1]["from"] * 1.5) and st["pending"] != {"action": "boost"} and p["stop"] >= stop_, p
st, _ = walk({**hot, **{bq[29 + i]["d"]: 2.0 for i in range(12)}}, 45, half); assert sum(a["kind"] == "boost" for a in st["pos"]["adds"]) == 1, st["pos"]["adds"]      # 加總一直很高也只加一次
# 上限：全倉 2.5 → 最多 3 倍；小帳戶已經約 3.75 倍 → 用掉、不推；行情差 2 倍 → 最多 2.4 倍
st, _ = walk(hot, 30); assert near_(st["pos"]["adds"][-1]["to"], 3.0, .011), st["pos"]["adds"]
st, _ = walk(hot, 30, tier_of=lambda d: (1.5, 3.75)); x = [a for a in st["pos"].get("adds", []) if a["kind"] == "boost"]; assert st["pos"]["boost"] and all(a["to"] <= 3.75 for a in x), st["pos"]
st, _ = walk(hot, 30, tier_of=lambda d: (0.8, 2.4)); assert near_(st["pos"]["adds"][-1]["to"], 2.4, .011), st["pos"]["adds"]
q = dict(entry=100.0, atr0=1.0, size=1.0); SW.open_lev(q, 3.75, .225, mx=3.75); assert SW.boost_full(q, 100.0, "x") and q["boost"] == {"date": "x", "full": True} and not SW.want_boost(q, 9)
q = dict(entry=100.0, atr0=1.0, size=1.0); SW.open_lev(q); assert not SW.boost_full(q, 100.0, "x"); SW.boost(q, 80.0, "x"); assert q["boost"] == {"date": "x", "full": True} and "adds" not in q, q     # 開盤大跌，實際槓桿已超過上限：不動
# 訊號日加總就夠高 → 一進場就用 1.5 倍（口數寫好、進場後不再加）
pre = {bq[20 + i]["d"]: z for i, z in enumerate((1.4, 1.4, 1.4, 1.4, 2.0))}
st, ev = walk(pre, 25, half); assert st["pending"]["action"] == "enter" and st["pending"]["boost"] == 7.6, st
o = SW.summary(dict(st, _events=ev), bf[:25], {"date": bq[24]["d"], "z": 2.0, "history": []}, 400000, 2.5, 0.15)
assert o["status"] == "enter" and near_(o["sizing"]["target"], 1.875) and "連買加大" in o["title"] and "口數已經 ×1.5" in o["message"], o["message"]
SW.step(st, bf[:26], pre, filt=half); assert near_(st["pos"]["adds"][0]["to"], 1.875) and st["pos"]["boost"]["date"] == st["pos"]["entryDate"] == bq[25]["d"], st["pos"]
# 明天要出場就不加；補倉和加大同一天：先補到全倉再 ×1.5（最多 3 倍）
st, _ = walk({**hot, bq[28]["d"]: -1.6, bq[27]["d"]: 4.2}, 29, half); assert st["pending"]["action"] == "exit" and "boost" not in st["pending"], st
zb = {bb[24]["d"]: 2.0, bb[25]["d"]: 0.0, bb[26]["d"]: 2.5, bb[27]["d"]: 1.0, bb[28]["d"]: 0.0, bb[29]["d"]: 4.0}
st, ev = walk(zb, 30, half, bars=bb); assert st["pending"]["action"] == "topup" and st["pending"]["boost"] == 7.5, st["pending"]
o = SW.summary(dict(st, _events=ev), bb[:30], {"date": bb[29]["d"], "z": 4.0}, 400000, 2.5, 0.15); assert o["status"] == "topup" and "再加到" in o["message"], o["message"]
SW.step(st, bb[:31], zb, filt=half); k_ = [(a["kind"], a["to"]) for a in st["pos"]["adds"]]; assert [x[0] for x in k_] == ["topup", "boost"] and near_(k_[1][1], min(3.0, k_[0][1] * 1.5)), k_
# 還沒用過：持有中的推播要寫條件；和 signals.simulate 每天一樣
st, ev = walk(Z5(2, 1, 1), 27, half); o = SW.summary(dict(st, _events=ev), bf[:27], {"date": bq[26]["d"], "z": 1.0, "history": [{"date": bq[24 + i]["d"], "z": 1.0} for i in range(3)]}, 400000, 2.5, 0.15)
assert o["status"] == "hold" and "隔天開盤加大到 1.5 倍（只加一次）" in o["message"], o["message"]
for zm, sz in ((hot, .5), (hot, 1.0), (pre, .5), ({}, 1.0)):
    zm = {**zm, bq[24]["d"]: 2.0}; bs_ = {d: s for i, d in enumerate(ds_) for s in [SW.z_sum(zm, ds_[max(0, i - 4):i + 1])] if s is not None}
    for bars_, n in [(bf, n) for n in range(26, 60, 3)] + [(bq, n) for n in range(26, 60, 3)]:
        st, _ = walk(zm, n, (half if sz < 1 else None), bars=bars_); p3, _, pd3 = SG.simulate(bars_[:n], {25: [("enter", "z", bq[24]["d"])]}, +1, start=bq[1]["d"], sizes={bq[24]["d"]: sz}, topup=True, add=True, boost=bs_)
        assert near_(SW.eff_lev(p3), SW.eff_lev(st["pos"]), 1e-6) and p3.get("boost") == st["pos"].get("boost") and bool((st["pending"] or {}).get("boost")) == any(x[0] == "boost" for x in pd3), (n, p3, st)
assert "加到 1.5 倍" in mm({"pos": None, "pending": {"action": "enter", "boost": 7.6}}, sg(None, "enter"))
print("test_swing OK")
