"""tools/world.py 測試（假資料、不連網）：名次、名單（掉出前 5 名才換）、200 日線、月底判斷、要不要換、推播、資料缺時保留舊檔、公開檔案不寫資金。"""
import io, json, os, sys, tempfile, zipfile
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import world as W  # noqa: E402
import signals, swing, mktdays, usmkt  # noqa: E402

# 檢查線要和 signals.py 一樣
assert W.LINES == {"std": signals.ACCT_CHECK, "small": signals.ACCT_CHECK_S}
assert abs(sum((W.CORE, W.ROT, W.GW)) - 1) < 1e-9 and set(W.P8) < set(W.NAME) and all(k in W.TOOL for k in W.P8 + ["GOLD", "BILL"])

# 名次：同分取平均，沒資料的不排
assert W.pct_rank({"a": 1, "b": 2, "c": 2, "d": None}) == {"a": 1 / 3, "b": 2.5 / 3, "c": 2.5 / 3}

# 假行情：每個市場固定漲幅，照 SPY 的日期
def days(a, b):
    d, out = date.fromisoformat(a), []
    while d.isoformat() <= b:
        if mktdays.is_open(d.isoformat(), "US"):
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def fake(g, a="2021-10-01", b="2026-12-24"):
    ds = days(a, b)
    return {k: {d: 100 * (1 + g.get(k, 0)) ** i for i, d in enumerate(ds)} for k in W.SYM}


g = dict(zip(W.P8, (.0008, .0007, .0006, .0005, .0004, .0003, .0002, .0001)))      # 強弱順序＝P8 順序，全部往上
raw = fake({**g, "GOLD": .0003, "W": .0004}); ds, px = W.align(raw); i = len(ds) - 1
assert W.order(W.strength(px, i, W.P8)) == W.P8
assert W.pick(px, i, []) == ["US", "JP", "KR"]
assert W.pick(px, i, ["IN", "VN", "EU"]) == ["IN", "US", "JP"]                       # IN 第 5 名留著；VN、EU 掉出前 5 名換掉
assert W.pick(px, i, ["CN", "IN", "KR"]) == ["CN", "IN", "KR"]                       # 都在前 5 名：不換
w = W.weights(px, i, ["US", "JP", "KR"]); assert abs(w["US"] - (.4 + .4 / 3)) < 1e-3 and w["GOLD"] == .2 and "BILL" not in w and abs(sum(w.values()) - 1) < 1e-3, w
# 名次平均同分時看 6 個月：3 個月一樣、6 個月美國贏、12 個月日本贏 → 美國在前；反過來 → 日本在前
def tie(us6, jp6, us12, jp12):
    z = {"US": [1.0] * 300, "JP": [1.0] * 300}
    for k, a, b in (("US", us6, us12), ("JP", jp6, jp12)):
        z[k][299 - 126], z[k][299 - 252] = a, b
    return W.order(W.strength(z, 299, ["US", "JP"]))
assert tie(.5, .8, .8, .5) == ["US", "JP"] and tie(.8, .5, .5, .8) == ["JP", "US"]
# 跌破 200 日線的那一份放美元短債
p2 = {k: list(v) for k, v in px.items()}
for k in ("JP", "GOLD"):
    p2[k][i] = p2[k][i - 1] * .7
w = W.weights(p2, i, ["US", "JP", "KR"]); assert "JP" not in w and "GOLD" not in w and abs(w["BILL"] - (.2 + .4 / 3)) < 1e-3, w

# 月底：看下一個美股交易日是不是換月（2026/12/31 是月底；12/30 不是；2027/1/1 休市）
f = lambda b: [d for d in days("2026-10-01", b)]
assert [f("2026-12-31")[j] for j in W.month_ends(f("2026-12-31"))] == ["2026-10-30", "2026-11-30", "2026-12-31"]
assert [f("2026-12-30")[j] for j in W.month_ends(f("2026-12-30"))] == ["2026-10-30", "2026-11-30"]

# 要不要換：紅燈或碰檢查線就換；把握度 60% 以上而且離檢查線 10 個百分點以上才換回來；沒資料不動
t = lambda p, c, d, k="std": W.trig_step(p, c, d, W.LINES[k], "2026-12-28")
a = t(None, .94, 0.0); assert not a["on"]
b = t(a, .39, -.05); assert b["on"] and "紅燈" in b["why"] and b["since"] == "2026-12-28"
assert t(b, .55, 0.0)["on"] and t(b, .70, -.16)["on"] and not t(b, .60, -.14)["on"]
c = t(a, .90, -.25); assert c["on"] and "25%" in c["why"] and not t(a, .90, -.249)["on"]
assert not t(a, .90, -.29, "small")["on"] and t(a, .90, -.30, "small")["on"] and not t(c, .90, -.19, "small")["on"]
assert t(b, None, None) == b and t(b, .39, -.4) == b                                 # 已經換了：原因和日期不改

# 淨值：全部不動 → 只扣成本；台幣貶 → 淨值跟著漲
H = W.history(ds, px); assert H[0]["date"] == "2022-12-30" and H[-1]["date"] == "2026-11-30"
flat = {k: [100.0] * len(ds) for k in px}; H0 = [{"i": h["i"], "date": h["date"], "picks": h["picks"], "w": {"BILL": 1.0}} for h in H]
e = W.equity(ds, flat, H0, [30.0] * len(ds), [0.0] * len(ds), 0); n = len(e) / 252; assert abs(e[ds[-1]] - (1 - .004 / 252) ** (len(e) - 1)) < 1e-9
e2 = W.equity(ds, flat, H0, [30.0 + j / 1000 for j in range(len(ds))], [0.0] * len(ds), 0); assert e2[ds[-1]] > e[ds[-1]]
e3 = W.equity(ds, px, H, [30.0] * len(ds), [0.0] * len(ds), 0); assert e3[ds[-1]] > 1.3

# 差 10 個百分點以上才動：漲跌造成的小偏離不調；美國從固定那份 40% 變成 53.3%（又被選到）要調、要推（「差四分之一」會剛好卡在邊界，紀錄少算這次加買）
HH = lambda *w: [{"i": h["i"], "date": h["date"], "picks": h["picks"], "w": x} for h, x in zip(H[-len(w):], w)]
A, B = {"US": .4, "IN": .1333, "BILL": .4667}, {"US": .5333, "IN": .1333, "BILL": .3334}
fl = {**flat, "US": [100.0 if j <= H[-2]["i"] + 1 else 110.0 for j in range(len(ds))]}; eq = lambda *w: W.equity(ds, fl, HH(*w), [30.0] * len(ds), [0.0] * len(ds), 0)[ds[H[-1]["i"] + 1]]
assert abs(eq(A, A) / eq(A, B) - (1 + W.TC * (.5333 - .44 / 1.04))) < 5e-6 and eq(A, A) > eq(A, B)
ms = lambda o, n: W.msgs({"trig": {"small": {"on": True}}, "plan": {"date": "2026-12-31", "w": n}}, {"trig": {"small": {"on": True}}, "month": "2026-11-30", "w": o}, 400000)
os.environ["SWING_SMALL"] = "1"; assert len(ms(A, B)) == 1 and "美國 53%：00646 元大S&P500，約 21.3 萬" in ms(A, B)[0][2] and ms(A, A) == []

# BIS 寬表、OECD 長表、分數（每一類至少要有 2 個指標）
b = io.BytesIO(); zf = zipfile.ZipFile(b, "w"); zf.writestr("x.csv", 'FREQ,REF_AREA,UNIT_MEASURE,2022-12,2025-11,2026-11,2026-Q4\nM,US,771,9,3.9,3.875,1\nD,US,771,9,1,1,1\nM,JP,628,9,1,1,1\nM,IN,771,9,,5.25,1\n'); zf.close()
assert W.bis_col(b.getvalue(), (("UNIT_MEASURE", "771"),)) == {"US": {"2025-11": 3.9, "2026-11": 3.875}, "IN": {"2026-11": 5.25}}
b = io.BytesIO(); zf = zipfile.ZipFile(b, "w"); zf.writestr("x.csv", 'FREQ,REF_AREA,2025-12,2026-11,2025-01-02,2025-12-18,2025-12-19,2025-12-22,2026-10-19,2026-12-18,2026-12-21\nM,US,3.6,3.875,,,,,,,\nD,US,,,9,3.5,3.625,3.7,3.875,4.125,4.125\nD,IN,,,9,5.25,5.25,5.25,5.5,,NaN\nD,XX,,,,,,,,,2\n'); zf.close()
assert W.bis_daily(b.getvalue(), "2026-12-27") == {"US": ("2026-12-21", 4.125, 3.625), "IN": ("2026-10-19", 5.5, None), "XX": ("2026-12-21", 2.0, None)}
# 政策利率超過 45 天沒更新 → 不拿舊數字排名次
pg = W.usmkt._get; cp = io.BytesIO(); zc = zipfile.ZipFile(cp, "w"); zc.writestr("x.csv", "FREQ,REF_AREA,UNIT_MEASURE,2026-10\nM,US,771,3.5\nM,IN,771,6\n"); zc.close(); csvs = "REF_AREA,MEASURE,ADJUSTMENT,TIME_PERIOD,OBS_VALUE\n"
W.usmkt._get = lambda u, timeout=0: b.getvalue() if "CBPOL" in u else cp.getvalue() if "CPI" in u else csvs.encode(); mm = W.macro_now({}, "2026-12-27"); W.usmkt._get = pg
assert mm["US"] == {"pol": 4.125, "polDate": "2026-12-21", "pol12": .5, "cpi": 3.5, "m": "2026-10"} and mm["IN"] == {"cpi": 6.0, "m": "2026-10"}, mm
o = "REF_AREA,MEASURE,ADJUSTMENT,TIME_PERIOD,OBS_VALUE\nUSA,LI,AA,2026-11,100.5\nUSA,LI,NOR,2026-11,1\nUSA,BCICP,,2026-11,99\n".encode()
assert W.oecd_long(o, "LI", ADJUSTMENT="AA") == {"USA": {"2026-11": 100.5}}
assert W.back("2026-02", 3) == "2025-11" and W.back("2026-12", 12) == "2025-12" and W.last({"2026-05": 1}, "2026-07") == (None, "2026-05")
sc = W.macro_score({"US": {"pol": 4, "pol12": -1, "cpi": 3, "slope": 1, "bci3": 1, "cci3": 1}, "JP": {"pol": 1, "pol12": 1, "cpi": 3, "slope": 0, "bci3": 0}})
# 利率：美國降息、曲線較陡、實質利率較高（−1 對 +2）→ 三項名次 1、0.5、1；景氣：日本只有 1 項不算，美國 2 項都有（企業信心名次 1、消費者信心只有它自己 → 1）
assert abs(sc["rate"]["US"] - 2.5 / 3) < 1e-9 and abs(sc["rate"]["JP"] - 2 / 3) < 1e-9 and sc["econ"] == {"US": 1.0}, sc

# 整個跑一遍：公開檔案不寫資金、沒變就不重寫、換過去推一次、推失敗下一輪再推、月底名單變了才推
sent = []; swing.send = lambda t, m, p=3: (sent.append((t, m)) or OK[0], "HTTP 200" if OK[0] else "壞了"); OK = [True]
os.environ.update(SWING_LIVE="1", SWING_CAPITAL="450000", SWING_SMALL="1"); W.usmkt_last = lambda now=None: LAST[0]; LAST = ["2026-12-24"]
extra = lambda r: {**r, "TWD": {d: 32.0 for d in r["US"]}, "IRX": {d: 4.0 for d in r["US"]}}
with tempfile.TemporaryDirectory() as D:
    J = lambda f: json.load(open(os.path.join(D, f), encoding="utf-8"))
    def rule(conf, dd, dds): json.dump({"conf": conf, "date": "2026-12-28"}, open(D + "/health.json", "w")); json.dump({"ruleAccount": {"date": "2026-12-28", "dd": dd, "small": {"dd": dds}}}, open(D + "/signals.json", "w"))
    json.dump({"at": date.today().isoformat(), "v": {"US": {"pol": 4, "pol12": 0, "cpi": 3, "m": "2026-11"}, "JP": {"pol": 1, "pol12": 1, "cpi": 2, "m": "2026-11"}}}, open(D + "/world_macro.json", "w"))
    rule(.94, 0.0, 0.0); o = W.run(D, raw=extra(raw)); assert o["plan"]["date"] == "2026-11-30" and o["plan"]["next"] == "2026-12-31" and not sent and not o["trig"]["small"]["on"]
    txt = open(D + "/world.json", encoding="utf-8").read(); assert len(txt.encode()) < 40000 and "450000" not in txt and "萬" not in txt; m0 = os.path.getmtime(D + "/world.json"); u0 = J("world.json")["updated"]
    W.run(D, offline=True); assert J("world.json")["updated"] == u0                    # 沒變：不重寫
    # 小帳戶碰到 −30%（標準倍數那一份還沒到 −25%）→ 只推一次，金額照自己的資金
    rule(.90, -.20, -.31); OK[0] = False; W.run(D, offline=True); assert len(sent) == 1 and not J("world_state.json")["trig"]["small"]["on"]
    OK[0] = True; o = W.run(D, offline=True); assert len(sent) == 2 and o["trig"]["small"]["on"] and not o["trig"]["std"]["on"]
    W.run(D, offline=True); assert len(sent) == 2 and "換成備案" in sent[1][0] and "00646" in sent[1][1] and "約 24.0 萬" in sent[1][1] and not any("萬" in open(os.path.join(D, x), encoding="utf-8").read() for x in ("world.json", "world_state.json")), sent[1]
    # 下一個月底：名單變了才推
    LAST[0] = "2026-12-31"; r2 = fake({**g, "GOLD": .0003, "W": .0004}, b="2026-12-31")
    for d in [x for x in r2["JP"] if x >= "2026-12-01"]: r2["JP"][d] *= .5                 # 日本大跌：掉出前 5 名、也在 200 日線下
    o = W.run(D, raw=extra(r2)); assert o["plan"]["date"] == "2026-12-31" and "JP" not in o["plan"]["picks"] and len(sent) == 3 and "名單有變" in sent[2][0], (o["plan"], len(sent))
    W.run(D, offline=True); assert len(sent) == 3
    L = open(D + "/world_log.csv", encoding="utf-8").read().splitlines(); assert len(L) == 2 and L[1].startswith("2026-12-31,US "), L
    # 之後的交易日開始算實際報酬；紀錄只往後加
    LAST[0] = "2027-02-10"; r3 = fake({**g, "GOLD": .0003, "W": .0004}, b="2027-02-10"); o = W.run(D, raw=extra(r3)); assert o["live"]["start"] == "2026-12-31" and o["live"]["eq"] > 1
    L2 = open(D + "/world_log.csv", encoding="utf-8").read().splitlines(); assert L2[1] == L[1] and len(L2) == 3 and L2[2].startswith("2027-01-29"), L2
    # 換回規則
    n = len(sent); rule(.72, -.05, -.10); o = W.run(D, offline=True); assert len(sent) == n + 1 and "換回" in sent[-1][0] and not o["trig"]["small"]["on"]
    # 缺行情：名單和排名照舊，只更新要不要換
    old = J("world.json"); r4 = extra(fake(g)); r4["TW"] = None; LAST[0] = "2027-02-11"; W.fetch_px = lambda s, log: None
    o = W.run(D, raw=r4); assert o["plan"] == old["plan"] and "缺 TW" in o["err"]["px"]
    # 沒有把握度和規則帳戶：不動
    os.remove(D + "/health.json"); o = W.run(D, offline=True); assert not o["trig"]["small"]["on"] and o["rule"]["conf"] is None
# 最近一個收盤的美股交易日：台北週日看到的是週四（12/25 休市）
from datetime import datetime, timezone  # noqa: E402
import importlib; importlib.reload(W)
assert W.usmkt_last(datetime(2026, 12, 27, 6, 0, tzinfo=timezone.utc)) == "2026-12-24" and W.usmkt_last(datetime(2026, 12, 28, 22, 0, tzinfo=timezone.utc)) == "2026-12-28" and W.usmkt_last(datetime(2026, 12, 28, 18, 0, tzinfo=timezone.utc)) == "2026-12-24"
print("ok")
