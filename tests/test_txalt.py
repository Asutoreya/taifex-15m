"""tools/txalt.py：期交所擋住時的備援行情。用真的 15 分K 反推 1 分K 當假資料，補出來要和官方一模一樣。python tests/test_txalt.py"""
import csv, json, os, sys, tempfile, urllib.error
from datetime import datetime, timedelta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, ROOT)
import txalt as A
D = datetime.fromisoformat
bars = {td: A.read_day(os.path.join(ROOT, "data", "bars"), td) for td in ("2026-12-23", "2026-12-24", "2026-12-28")}
assert [A.near(*x) for x in (("2026-12-15", "day"), ("2026-12-16", "night"), ("2026-12-16", "day"), ("2026-12-17", "night"), ("2026-12-28", "night"), ("2027-01-20", "day"), ("2027-01-05", "day"))] == ["202612", "202612", "202701", "202701", "202701", "202702", "202701"]
for td, v in bars.items():                                   # 合約規則和官方照成交量挑的一樣
    for ses, r in v.items():
        assert r[0][1] == A.near(td, ses), (td, ses, r[0][1])


def ep(t): return int(t.replace(tzinfo=A.TPE).timestamp())
def feed(td, prev, night, day, bad=0):
    """鉅亨網的回應：每根 15 分K 拆成 4 個 1 分K；頭尾集合競價差 bad 點。"""
    t, q = [], {k: [] for k in "ohlcv"}
    B = [(b, "n") for b in night] + [(b, "d") for b in day]
    for i, (b, _) in enumerate(B):
        s = D(b[0].replace(" ", "T")); o, h, l, c, v = b[1:6]
        first, last = i in (0, len(night)), i in (len(night) - 1, len(B) - 1)
        for k, (oo, hh, ll, cc) in enumerate(((o + bad * first, max(o, o + bad * first), min(o, o + bad * first), o), (o, h, min(o, h), h), (h, h, l, l), (l, max(l, c), min(l, c - bad * last), c - bad * last))):
            t.append(ep(s + timedelta(minutes=k))); [q[x].append(y) for x, y in zip("ohlcv", (oo, hh, ll, cc, v / 4))]
    return {"data": {"t": t[::-1], **{k: v[::-1] for k, v in q.items()}, "session": [[ep(D(prev + "T15:00")), ep(D(prev + "T05:00") + timedelta(days=1))], [ep(D(td + "T08:45")), ep(D(td + "T13:45"))]]}}


ohlc = lambda B: (B[0][1], max(b[2] for b in B), min(b[3] for b in B), B[-1][4])
R = {td: {s: [b for b, _ in v] for s, v in x.items()} for td, x in bars.items()}
def api(cn=None, off=("2026-12-23", "2026-12-24"), day_of=None):
    def get(url, timeout=30):
        if "cnyes" in url:
            if cn is None: raise OSError("掛了")
            return cn
        if "openapi" in url: raise OSError("掛了")
        out = []
        for td in off:
            for ses, B in R[td].items():
                if day_of and ses not in day_of.get(td, ses): continue
                o, h, l, c = ohlc(B)
                out.append(dict(date=td, trading_session="after_market" if ses == "night" else "position", contract_date="202701", open=o, max=h, min=l, close=c, volume=5000))
                out.append(dict(date=td, trading_session="after_market" if ses == "night" else "position", contract_date="202702", open=o + 200, max=h + 200, min=l + 200, close=c + 200, volume=50))
        return {"data": out}
    return get


eq = lambda a, b: [list(map(float, x[1:5])) for x in a] == [list(map(float, x[1:5])) for x in b] and [x[0] for x in a] == [x[0] for x in b]
load = lambda d, td: {s: [b for b, _ in v] for s, v in A.read_day(d, td).items()}
base = {A.fname("2026-12-22"): {"sessions": ["day", "night"]}, A.fname("2026-12-23"): {"sessions": ["day", "night"]}}
# 1 日盤 13:50 存一次：夜盤＋日盤都補上（官方價還沒出來，頭尾差幾點）；16:45 官方開高低收出來 → 改成和官方一模一樣
tmp = tempfile.mkdtemp(); done = json.loads(json.dumps(base)); cn = feed("2026-12-24", "2026-12-23", R["2026-12-24"]["night"], R["2026-12-24"]["day"], bad=7)
log = A.fill(tmp, done, D("2026-12-24T13:50"), api(cn, off=()))
x = load(tmp, "2026-12-24"); assert len(log) == 2 and len(x["night"]) == 56 and len(x["day"]) == 20 and x["day"][0][1] == R["2026-12-24"]["day"][0][1] + 7 and done[A.fname("2026-12-24")]["alt"], log
cn2 = feed("2026-12-28", "2026-12-24", R["2026-12-28"]["night"], [])
log = A.fill(tmp, done, D("2026-12-24T16:45"), api(cn2))
x = load(tmp, "2026-12-24"); assert eq(x["day"], R["2026-12-24"]["day"]) and eq(x["night"], R["2026-12-24"]["night"]) and len(log) == 2, log      # 高低價也一樣
assert not os.path.exists(os.path.join(tmp, "2026-12-28.csv"))                    # 夜盤還在走，不存
assert A.fill(tmp, done, D("2026-12-24T17:00"), api(cn2)) == []                    # 沒有變化就不動
# 2 隔天清晨 05:20：夜盤收了，補下一個交易日的夜盤
log = A.fill(tmp, done, D("2026-12-25T05:20"), api(cn2)); x = load(tmp, "2026-12-28")
assert len(x["night"]) == 56 and "day" not in x and eq(x["night"], R["2026-12-28"]["night"]) and done[A.fname("2026-12-28")]["sessions"] == ["night"], log
# 3 日盤沒存到（13:50 那次失敗）：用官方開高低收做兩根，日K 還是對的
tmp = tempfile.mkdtemp(); done = json.loads(json.dumps(base))
log = A.fill(tmp, done, D("2026-12-24T17:00"), api(None)); x = load(tmp, "2026-12-24")
assert len(x["day"]) == 2 and ohlc(x["day"]) == ohlc(R["2026-12-24"]["day"]) and x["night"][-1][0] == "2026-12-24 04:45" and x["night"][-1][4] == R["2026-12-24"]["night"][-1][4], (log, x)
import swing
os.makedirs(os.path.join(tmp, "d")); A.write_day(os.path.join(tmp, "d"), "x", {k: (v, "202701") for k, v in x.items()}); b = swing.daily_bars(os.path.join(tmp, "d", "x.csv"))
assert (b[0]["o"], b[0]["h"], b[0]["l"], b[0]["c"]) == ohlc(R["2026-12-24"]["day"]), b
# 後來 1 分K 有了 → 換成整段
log = A.fill(tmp, done, D("2026-12-24T14:10"), api(cn)); assert len(load(tmp, "2026-12-24")["day"]) == 20
# 4 1 分K 是別的合約（差 200 點，結算日會發生）→ 不用它，改用官方開高低收
far = feed("2026-12-24", "2026-12-23", [[b[0], *(v + 200 for v in b[1:5]), b[5]] for b in R["2026-12-24"]["night"]], [[b[0], *(v + 200 for v in b[1:5]), b[5]] for b in R["2026-12-24"]["day"]])
tmp = tempfile.mkdtemp(); done = json.loads(json.dumps(base)); A.fill(tmp, done, D("2026-12-24T14:10"), api(far)); x = load(tmp, "2026-12-24")
assert len(x["day"]) == 2 and ohlc(x["day"]) == ohlc(R["2026-12-24"]["day"])
# 5 期交所的檔案已經有的盤別不碰；兩邊都掛了就什麼都不做
done = json.loads(json.dumps(base)); done[A.fname("2026-12-24")] = {"sessions": ["day", "night"]}
tmp = tempfile.mkdtemp(); assert A.fill(tmp, done, D("2026-12-24T17:00"), api(cn2)) == [] and os.listdir(tmp) == []
assert A.fill(tmp, json.loads(json.dumps(base)), D("2026-12-24T17:00"), api(None, off=())) == []
print("test_txalt 1 OK")

# 6 盤中：格式和行情資訊網一樣；結算日不用；早盤跳空單、夜盤單在行情資訊網 403 時自動換備援
import gap10, intraday, night
def blocked(*a, **k): raise urllib.error.HTTPError("u", 403, "Forbidden", {}, None)
intraday.near_symbol = intraday.post = blocked
real = A._json
A.cnyes.__defaults__ = (lambda url: cn,); A.live.__defaults__ = (lambda url: cn,); A.night_15m.__defaults__ = (lambda url: cn,)
g = gap10.fetch_day()
assert g["cdate"] == "2026-12-24" and g["contract"] == "202701" and g["ticks"][0][0] == "08:46" and abs(g["ticks"][0][1] - R["2026-12-24"]["day"][0][1]) == 7, g["ticks"][0]
s = gap10._night(); assert s["bars"][-1][0].strftime("%Y-%m-%d %H:%M") == "2026-12-24 04:45" and s["contract"] == "202701"
g = night.fetch_night(); assert g["cdate"] == "2026-12-23" and g["ticks"][0][0] == 1 and g["ticks"][-1][0] > 800, (g["cdate"], g["ticks"][0])
p0 = next(x for x in g["ticks"] if x[0] > night.mins("22:30"))[1]; assert p0 == next(b for b in R["2026-12-24"]["night"] if b[0].endswith("22:30"))[1]
sd = feed("2027-01-20", "2027-01-19", [], [["2027-01-20 08:45", 1, 1, 1, 1, 1]])
try: A.live("day", lambda url: sd); assert 0
except RuntimeError as e: assert "結算" in str(e)
print("test_txalt 2 OK")
