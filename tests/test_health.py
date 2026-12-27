"""tools/health.py 假資料測試：假訊號、淨值算法和 signals.rule_equity 一致、三塊相加、把握度、只往後加、有狀況才推播。"""
import csv, json, math, os, random, shutil, sys, tempfile
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import health as H  # noqa: E402
import signals as S  # noqa: E402
import swing  # noqa: E402
import foreign  # noqa: E402

rnd = random.Random(3)
days, d = [], date(2024, 1, 2)
while len(days) < 620:
    if d.weekday() < 5:
        days.append(d.isoformat())
    d += timedelta(days=1)
c, bars = 20000.0, []
for x in days:
    o = c * (1 + rnd.gauss(0, .004)); c2 = o * (1 + rnd.gauss(.0004, .011))
    bars.append({"d": x, "o": round(o), "h": round(max(o, c2) * (1 + abs(rnd.gauss(0, .004)))), "l": round(min(o, c2) * (1 - abs(rnd.gauss(0, .004)))), "c": round(c2)}); c = c2
S.add_ma(S.add_ma(swing.add_atr(bars)), 200, "ma200")
net, frows, onet, orows = 0.0, {}, 0.0, {}
for x in days:
    net += rnd.gauss(0, 3000); onet += rnd.gauss(0, 60000)
    frows[x] = {"date": x, "tx_long": 30000.0, "tx_short": 30000.0 - net, "mtx_long": 0.0, "mtx_short": 0.0, "net": net}
    orows[x] = {"date": x, "call_net": onet, "put_net": 0.0, "net": onet}
es = S.etf_state([{"d": b["d"], "c": b["c"] / 200, "a": b["c"] / 200} for b in bars])
ok = {"skip": False, "half": False, "size": 1.0, "text": ""}
filt = lambda q: ok if int(q[-2:]) % 3 else {**ok, "half": True, "size": 0.5}

# 1 z 和線上的算法一樣
z = H.z_of(frows)
assert z == {h["date"]: h["z"] for h in foreign.z_hist(frows) if h["z"] is not None}

# 2 淨值算法和 signals.rule_equity 一樣（多單、補倉、放空、0050）
start = days[260]
D1 = foreign.day_changes(frows)
R_ = H.run(bars, z, H.z_of(orows), filt, D1, start)
assert len(R_["txL"][1]) > 5 and len(R_["runs"]) > 3
eq = H.equity(bars, R_, es, start)
S.LIVE_START, keep = start, S.LIVE_START
ref = S.rule_equity(bars, R_["txL"], R_["runs"], (None, [], []), es)
S.LIVE_START = keep
assert abs(eq[days[-1]] - ref["eq"]) < 1e-4 and ref["days"] == len(eq), (eq[days[-1]], ref)

# 3 假訊號：至少錯開 60 天、新的日子不會改到舊的假訊號
cal = days[80:]
n0 = 400
sh = H.shifts(n0)
assert len(set(sh)) == H.SHIFTS and min(sh) >= H.MIN_SHIFT and max(sh) <= n0 - H.MIN_SHIFT
a, b = H.shifted(z, cal[:450], n0, sh[7]), H.shifted(z, cal, n0, sh[7])
assert all(b[k] == v for k, v in a.items()) and len(b) > len(a)

# 4 規則＝環境＋訊號＋參數；假訊號沒有把握度可言、真的有用的訊號會升高
x = H.decompose(bars, es, filt, frows, orows, days[330], nshift=6, pool=(days[80], days[500]))
assert len(x["dates"]) == 290 and len(x["fakes"]) == 6 and len(x["nbs"]) == 9
i = 100
sig, par = x["nb"][i] - x["env"][i], x["rule"][i] - x["nb"][i]
assert abs(x["env"][i] + sig + par - x["rule"][i]) < 1e-12
good = [rnd.gauss(.0015, .01) for _ in range(500)]
bad = [rnd.gauss(-.0010, .01) for _ in range(500)]
pg, pb = H.confidence(good), H.confidence(bad)
assert pg[-1] > .9 and pb[-1] < .4 and all(0 < q < 1 for q in pg + pb), (pg[-1], pb[-1])
# 一天一天接著算，和一次算完一樣
p, k = H.START_P, 200
one = H.confidence(good)
step = H.confidence([good[k]], p0=one[k - 1], prev=good[k - H.VOL_N:k])[0]
assert abs(step - one[k]) < 1e-12
assert [H.light_of(q) for q in (.6, .59, .4, .39)] == ["green", "yellow", "yellow", "red"]

# 5 美元趨勢：創 60 日新高進、30 日新低出
mid = {f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}": (30 + i * .01 if i < 100 else 31 - (i - 100) * .02) for i in range(140)}
u = H.usd_trend(mid)
ks = sorted(mid)
assert u[ks[58]][1] == 0 and u[ks[59]][1] == 1 and u[ks[100]][1] == 1 and u[ks[-1]][1] == 0

# 6 整套：假資料夾跑兩次，第二次不改舊的列；資料不齊的那天先不記
tmp = tempfile.mkdtemp()
try:
    data = os.path.join(tmp, "data")
    os.makedirs(os.path.join(data, "hist")); os.makedirs(os.path.join(data, "research"))
    def wr(p, head, rows):
        with open(os.path.join(data, p), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(head); w.writerows(rows)
    wr("hist/tx_1d.csv", ["time", "open", "high", "low", "close"], [[b["d"], b["o"], b["h"], b["l"], b["c"]] for b in bars[:-3]])
    wr("tx_1d.csv", ["time", "open", "high", "low", "close"], [[b["d"], b["o"], b["h"], b["l"], b["c"]] for b in bars[-60:]])
    wr("tx_15m.csv", ["time", "session", "open", "high", "low", "close"], [])
    wr("research/0050_1d.csv", ["date", "close", "adjclose"], [[b["d"], b["c"] / 200, b["c"] / 200] for b in bars[:-3]])
    wr("etf_0050.csv", ["date", "close", "adjclose"], [[b["d"], b["c"] / 200, b["c"] / 200] for b in bars[-60:]])
    foreign.save({k: frows[k] for k in days[:-1]}, os.path.join(data, "foreign.csv"))            # 最後一天外資還沒到
    wr("opt_foreign.csv", ["date", "call_net", "put_net", "net"], [[k, int(orows[k]["net"]), 0, int(orows[k]["net"])] for k in days])
    for f in ("spx_1d.csv", "sox_1d.csv", "vix_1d.csv"):
        wr(f, ["time", "open", "high", "low", "close"], [[k, 100, 100, 100, 100 if "vix" not in f else 18] for k in days])
    wr("cftc_nq.csv", ["date", "net", "seen"], [[days[-3], 100, ""]])
    json.dump({"sum": {"2018/8～2026/12": {"rule": 78, "env": 24, "sig": 32, "par": 22}}, "parts": {}, "weak": {k: {"name": k} for k in ("net", "calm", "ma200")}},
              open(os.path.join(data, "health_base.json"), "w"))
    H.POOL = (days[80], days[500])
    seed = [{"date": k, "back": 1, "rule": .1, "env": .05, "sig": .04, "par": .01, "conf": .9, "light": "green", "beat": 90, "rank": 1, "z": 0, "net": 0, "atrPct": 1.5, "vix": 18, "gap200": 5, "weak": 0} for k in days[-90:-5]]
    H.save_log(os.path.join(data, "health.csv"), H.COLS, seed)
    H.save_log(os.path.join(data, "health_parts.csv"), ["date"] + [k for k, _ in H.PARTS], [{"date": k, **{q: 0 for q, _ in H.PARTS}} for k in days[-90:-5]])
    j, n, ch = H.build(data, offline=True, nshift=5)
    assert n == 4 and j["date"] == days[-2] and not ch and j["behind"] == 1, (n, j["date"], ch)  # 缺外資的最後一天沒有記
    assert [q for q in j["checks"] if q["name"] == "外資期貨"][0]["ok"] is False
    one = open(os.path.join(data, "health.csv"), encoding="utf-8").read()
    foreign.save(frows, os.path.join(data, "foreign.csv"))                                       # 外資到了
    j, n, ch = H.build(data, offline=True, nshift=5)
    two = open(os.path.join(data, "health.csv"), encoding="utf-8").read()
    assert n == 1 and j["date"] == days[-1] and two.startswith(one) and all(q["ok"] for q in j["checks"]), (n, j["date"], j["checks"])
    json.dump(j, open(os.path.join(data, "health.json"), "w"))
    assert H.build(data, offline=True, nshift=5)[1] == 0 and open(os.path.join(data, "health.csv"), encoding="utf-8").read() == two
    r = list(csv.DictReader(open(os.path.join(data, "health.csv"), encoding="utf-8")))[-1]
    assert abs(float(r["env"]) + float(r["sig"]) + float(r["par"]) - float(r["rule"])) < .002
    # 頁面卡片的縮小版：補進 signals.json，其他欄位不動
    json.dump({"updated": "x", "health": None}, open(os.path.join(data, "signals.json"), "w"))
    S.put_health(data)
    o = json.load(open(os.path.join(data, "signals.json"), encoding="utf-8"))
    b_ = o["health"]
    assert o["updated"] == "x" and b_["date"] == days[-1] and b_["conf"] == round(j["conf"] * 100) and b_["y1"][0] == round(j["y1"]["rule"]) and b_["avg"] == [78, 24, 32, 22] and b_["err"] is None and b_["ago"] == 90
    assert len(json.dumps(b_)) < 420 and S.load_health(tmp) is None
    assert len(j["parts"]) == len(H.PARTS) and j["text"][0].startswith("綠燈") and j["behind"] == 0
    # 紀錄落後 2 個交易日 → 推一次；下一次還是落後就不再推
    cut = lambda k: {q: v for q, v in frows.items() if q in days[:len(days) - k]}
    H.save_log(os.path.join(data, "health.csv"), H.COLS, seed); H.save_log(os.path.join(data, "health_parts.csv"), ["date"] + [k for k, _ in H.PARTS], [{"date": k, **{q: 0 for q, _ in H.PARTS}} for k in days[-90:-5]])
    foreign.save(cut(2), os.path.join(data, "foreign.csv"))
    j, n, ch = H.build(data, offline=True, nshift=5)
    assert j["behind"] == 2 and ch == ["behind"], (j["behind"], ch)
    json.dump(j, open(os.path.join(data, "health.json"), "w"))
    assert H.build(data, offline=True, nshift=5)[2] == []
    # 參數那一塊近一年跌破門檻 → 推一次；本來就在門檻下就不再推（窗縮成 5 天：舊的 5 天各 +1，新的 5 天小很多）
    def again(low):
        H.save_log(os.path.join(data, "health.csv"), H.COLS, [{**q, "par": 1} for q in seed])
        keep, (H.PAR_LOW, H.WIN) = (H.PAR_LOW, H.WIN), (low, 5)
        r = H.build(data, offline=True, nshift=5)
        H.PAR_LOW, H.WIN = keep
        return r
    foreign.save(frows, os.path.join(data, "foreign.csv"))
    p1 = again(-99)[0]["y1"]["par"]
    assert p1 < 4, p1
    assert again((5 + p1) / 2)[2] == ["par"] and again(p1 - .1)[2] == [] and again(6)[2] == []
    # 程式出錯：一天只推一次，下次成功就清掉
    sent = []
    swing.send, old = (lambda *a, **k: sent.append(a) or (True, "ok")), swing.send
    t = datetime(2026, 12, 24, 9, tzinfo=timezone.utc)
    H.fail(data, ValueError("壞掉"), t); H.fail(data, ValueError("壞掉"), t + timedelta(hours=2))
    assert len(sent) == 1 and "沒跑成功" in sent[0][0] and json.load(open(os.path.join(data, "health.json"), encoding="utf-8"))["err"]["day"] == "2026-12-24"
    H.fail(data, ValueError("壞掉"), t + timedelta(days=1))
    assert len(sent) == 2 and "err" not in H.build(data, offline=True, nshift=5)[0]
    swing.send = old
finally:
    shutil.rmtree(tmp)

# 7 沒有狀況不推播；每種狀況各推一次
sent = []
swing.send, old = (lambda *a, **k: sent.append(a) or (True, "ok")), swing.send
y = {**j, "light": "yellow", "conf": .58, "y1": {**j["y1"], "par": -12.0}}
assert H.notify(y, []) is None and not sent
H.notify(y, ["light", "par", "behind"])
assert len(sent) == 3 and "黃燈" in sent[0][0] and "少賺 12%" in sent[1][0] and "資料沒到齊" in sent[2][0] and all("不改規則" in q[1] for q in sent), sent
# 紅燈＝照備案換過去；已經換了就不要再叫人看下一則推播
sent.clear(); r, tb = {**j, "light": "red", "conf": .35}, tempfile.mkdtemp(); H.notify(r, ["light"], tb)
json.dump({"trig": {"std": {"on": True}, "small": {"on": True}}}, open(os.path.join(tb, "world_state.json"), "w")); H.notify(r, ["light", "par"], tb); shutil.rmtree(tb)
assert "紅燈" in sent[0][0] and "看下一則推播" in sent[0][1] and "已經在做了" in sent[1][1] and "看下一則" not in sent[1][1] and "不改規則" in sent[2][1] and "已經在做了" not in sent[2][1], sent
swing.send = old
print("test_health 全部通過")
