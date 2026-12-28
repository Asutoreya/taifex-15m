"""tools/night.py 假資料測試：規則判斷、口數、15 分K 重算成績、晚上進場推播、早上平倉提醒、各種不做的情況。python tests/test_night.py"""
import csv, json, os, sys, tempfile
from datetime import datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import night, swing  # noqa: E402
os.environ.pop("SWING_CAPITAL", None); os.environ.pop("SWING_SMALL", None)
D = lambda s: datetime.fromisoformat(s)
bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print(("OK   " if ok else "FAIL ") + name)


# 1. 時間和日曆
check("冬令 22:30 開盤、23:00 判斷；夏令 21:30、22:00", night.times("2026-12-28") == ("22:30", "23:00") and night.times("2027-07-01") == ("21:30", "22:00"))
check("分鐘數：15:00＝0、00:01＝541、05:00＝840", [night.mins(x) for x in ("15:00", "15:01", "00:01", "05:00")] == [0, 1, 541, 840] and night.plus("23:55", 10) == "00:05")
check("週五、休市前一晚不做；美股休市不做", night.no_night("2027-01-08") and night.no_night("2026-12-24") and night.no_night("2027-01-18") == "今晚美股休市" and night.no_night("2026-12-28") == "")

# 2. 規則
check("0.15 ATR：剛好不算、超過才算，方向照動的那邊", night.judge(38000, 38180, 1200) == (0, "美股開盤後動得不夠多") and night.judge(38000, 38181, 1200)[0] == 1 and night.judge(38000, 37800, 1200)[0] == -1)


def S(d="2026-12-28", L=None, H=None, post=None, want=False, fd=None, ed=None, **k):
    return {"tx": {"date": d, "close": 38300, "atr": 1200.0}, "systems": {"txLong": L or {}, "txShort": H or {}}, "postShort": post, "sleeves": {"tw": {"want": want}},
            "foreign": {"date": fd or d}, "etf": {"date": ed or d}, **k}


P = lambda a: {"pending": {"action": a}}
check("完全空手 → 可以", night.blocked(S()) == ("", ""))
for nm, s in (("抱多單", S(L={"pos": {"x": 1}})), ("多單明早才出場，晚上還抱著", S(L={"pos": {"x": 1}, **P("exit")})), ("明早進場做多", S(L=P("enter"))), ("抱空單", S(H={"pos": {"x": 1}})), ("明早進場放空", S(H=P("enter"))),
              ("外資轉空的空單待命", S(post={"status": "pending"})), ("空單抱著", S(post={"status": "hold"})), ("空單明早回補", S(post={"status": "cover"})), ("明天抱 0050", S(want=True))):
    check("規則有部位不做：" + nm, night.blocked(s)[0] == "busy")
check("空單今天已經回補 → 可以", night.blocked(S(post={"status": "done"}))[0] == "")
check("外資或 0050 資料還沒到 → 不做", night.blocked(S(fd="2026-12-24"))[0] == "nodata" and night.blocked(S(ed="2026-12-24"))[0] == "nodata" and night.blocked(S(d="2026-12-24"))[0] == "cal" and night.blocked({})[0] == "cal")

# 3. 15 分K 重算
tmp = tempfile.mkdtemp()


def rows(e, d, px, day_open, contract="202701"):
    """e 晚上的夜盤：px＝{K棒開始時間: (開, 高, 低, 收)}，其他時間照前一根收盤；加上 d 日盤 08:45 那根。"""
    out, t, last = [], D(e + "T15:00"), None
    while t < D(e + "T15:00") + timedelta(hours=14):
        k = px.get(t.strftime("%H:%M")) or (last,) * 4 if last else px[t.strftime("%H:%M")]
        out.append(dict(time=t.strftime("%Y-%m-%d %H:%M"), open=k[0], high=k[1], low=k[2], close=k[3], volume=1, contract=contract, session="night")); last = k[3]; t += timedelta(minutes=15)
    if d:
        out.append(dict(time=d + " 08:45", open=day_open, high=day_open, low=day_open, close=day_open, volume=1, contract=contract, session="day"))
    return out


tx = [{"d": x, "o": 1, "h": 1, "l": 1, "c": 38300, "atr": 1200.0} for x in ("2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-04")]
B = {"15:00": (38300,) * 4, "22:30": (38000, 38150, 37990, 38100), "22:45": (38100, 38260, 38090, 38250), "23:00": (38252, 38300, 38200, 38280)}
free = lambda e, d: True
h = night.history(rows("2026-12-28", "2026-12-29", B, 38700), tx, free)
check("23:00 的價格離 22:30 開盤 +250 點 → 做多，23:00 那根開盤價進、隔天 08:45 開盤出", len(h) == 1 and h[0]["dir"] == 1 and h[0]["p0"] == 38000 and h[0]["p1"] == 38250 and h[0]["entry"] == 38252 and h[0]["exit"] == 38700 and h[0]["how"] == "08:45" and h[0]["pts"] == 448)
check("損益換成 ATR、扣成本", abs(h[0]["r"] - (448 / 38252 - .00025) * 38252 / 1200) < 1e-3 and h[0]["r"] == h[0]["rS"])
h = night.history(rows("2026-12-28", "2026-12-29", {**B, "02:15": (38200, 38200, 37600, 37700)}, 38700), tx, free)
check("半夜跌 652 點：0.5 ATR 碰停損、0.75 ATR 抱到早上", h[0]["howS"] == "停損" and h[0]["exitS"] == 38252 - 600 and h[0]["how"] == "08:45" and h[0]["pts"] == 448)
h = night.history(rows("2026-12-28", "2026-12-29", {**B, "02:15": (37000, 37100, 36900, 37000)}, 38700), tx, free)
check("跳過停損 → 用那根開盤價", h[0]["exit"] == h[0]["exitS"] == 37000 and h[0]["how"] == "停損")
h = night.history(rows("2026-12-28", None, B, 0), tx, free)
check("隔天還沒開盤 → 有進場、還沒有結果", h[0]["entry"] == 38252 and h[0]["exit"] is None)
h = night.history(rows("2026-12-28", "2026-12-29", {**B, "22:45": (38100, 38190, 38000, 38180)}, 38700), tx, free)
check("只動 180 點（剛好 0.15 ATR）→ 不做", h[0]["dir"] == 0 and "entry" not in h[0])
h = night.history(rows("2026-12-28", "2026-12-29", B, 38700), tx, lambda e, d: False)
check("規則有部位 → 不做", h[0]["dir"] == 0 and h[0]["busy"])
check("合約不同（換月）→ 那晚不算", night.history(rows("2026-12-28", None, B, 0) + [dict(time="2026-12-29 08:45", open=1, high=1, low=1, close=1, volume=1, contract="202702", session="day")], tx, free) == [])
h = night.history(rows("2026-12-28", "2026-12-30", B, 38700), tx, free)
check("隔天颱風假 → 抱到下一個開盤", len(h) == 1 and h[0]["exit"] == 38700)

# 4. signals.json 的 night
def put(R):
    with open(os.path.join(tmp, "tx_15m.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(R[0])); w.writeheader(); w.writerows(R)


put(rows("2026-12-28", "2026-12-29", B, 38700) + rows("2026-12-29", None, B, 0))
x = night.section(tmp, tx[:2], free, S(d="2026-12-29"))
check("下一晚：23:00 判斷、門檻 180、停損 900／600 點", x["next"] == {"date": "2026-12-29", "kind": "", "why": "", "open": "22:30", "at": "23:00", "atr": 1200.0, "thr": 180, "sl": 900, "slS": 600})
check("合計停用線用的清單：只有已經平倉的單", x["live"] == [["2026-12-28", 1200.0, x["trades"][0]["r"], x["trades"][0].get("rS", x["trades"][0]["r"]), .02]] and x["k"]["risk"] == .03 and (x["k"]["vol"], x["k"]["riskHi"], x["k"]["riskLo"]) == (.015, .03, .015))
check("成績只算有結果的單", x["stats"]["n"] == 1 and len(x["trades"]) == 1 and x["last"]["d"] == "2026-12-29" and x["last"]["exit"] is None and x["push"] is None)
x = night.section(tmp, tx[:2], free, S(d="2026-12-29", L=P("enter")))
check("明早規則要進場 → 今晚那筆改成不做", x["last"]["dir"] == 0 and x["last"]["why"] == "規則明天 08:45 進場做多" and "entry" not in x["last"] and x["next"]["kind"] == "busy")


# 5. 晚上的流程：假的行情
class Clk:
    def __init__(s, t): s.t = D(t)
    def __call__(s): return s.t
    def sleep(s, n): s.t += timedelta(seconds=n)


def quote(day, px, upto):
    """px：{分鐘結束: 收盤}；其他分鐘照前一個價格。"""
    out, last = [], None
    for k in range(1, night.mins(upto) + 1):
        hm = night.plus("15:00", k); o = last if last is not None else px[hm]
        last = px.get(hm, last if last is not None else px[hm]); out.append((k, o, max(o, last), min(o, last), last))
    return {"sym": "TXFA7-M", "contract": "202701", "cdate": day, "ticks": out}


sent = []
real_send = swing.send
swing.send = lambda t, m, p=3: (sent.append((t, m, p)) or (True, "HTTP 200"))


def setup(sig=None, state=None):
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    json.dump(sig or S(), open(os.path.join(tmp, "signals.json"), "w"))
    if state:
        json.dump(state, open(os.path.join(tmp, "signals_state.json"), "w"))


Q = quote("2026-12-28", {"15:01": 38300, "22:30": 38000, "22:50": 38100, "23:00": 38250, "23:01": 38252}, "23:01")
setup(); c = Clk("2026-12-28T22:57:30"); r = night.run_entry(tmp, now=c, fetch=lambda: Q, sleep=c.sleep)
check("等到 23:00 才判斷", D("2026-12-28T23:00:08") <= c.t < D("2026-12-28T23:00:30"))
check("+250 點 → 做多訊號", r["status"] == "signal" and r["dir"] == 1 and r["p0"] == 38000 and r["p1"] == 38250 and r["entry"] == 38250)
check("推播一則、最高等級、40 萬＝1 口、停損 0.5 ATR", len(sent) == 1 and sent[0][2] == 5 and "做多微台 1 口" in sent[0][0] and "停損 37,650（0.5 ATR，600 點，1 口約賠 6,000 元）" in sent[0][1] and "08:45 開盤平倉" in sent[0][1])
print("----\n" + sent[0][0] + "\n" + sent[0][1] + "\n----")
pub = open(os.path.join(tmp, "night.json"), encoding="utf-8").read()
check("公開檔不含資金、口數", "capital" not in pub and "口" not in pub and "400000" not in pub)
night.run_entry(tmp, now=Clk("2026-12-28T23:03:00"), fetch=lambda: Q, sleep=lambda n: None)
check("第二次觸發不重複推", len(sent) == 1)

# 6. 早上平倉提醒
put(rows("2026-12-28", None, {**B, "04:45": (38390, 38400, 38390, 38400)}, 0)); sent.clear()
check("時間不對不推", night.run_morning(tmp, now=D("2026-12-29T10:33:00")) is None and not sent)
r = night.run_morning(tmp, now=D("2026-12-29T08:33:10"))
check("08:33 提醒 08:45 平倉、寫現在損益", len(sent) == 1 and "08:45 開盤平倉" in sent[0][0] and "05:00 收 38,400（+150 點，1 口約 +1,500 元）" in sent[0][1])
print("----\n" + sent[0][0] + "\n" + sent[0][1] + "\n----")
night.run_morning(tmp, now=D("2026-12-29T08:38:10"))
check("平倉提醒只推一次", len(sent) == 1)
g = json.load(open(os.path.join(tmp, "night.json"))); g.pop("morning"); json.dump(g, open(os.path.join(tmp, "night.json"), "w")); sent.clear()
put(rows("2026-12-28", None, {**B, "02:15": (38200, 38200, 37600, 37700)}, 0))
night.run_morning(tmp, now=D("2026-12-29T08:33:10"))
check("半夜碰過停損 → 提醒寫已碰到停損", "已碰到停損" in sent[0][0] and "02:15～02:30" in sent[0][1] and "平倉預約單現在就取消" in sent[0][1] and "部位還在的話，08:45 一開盤就平倉" in sent[0][1])
g = json.load(open(os.path.join(tmp, "night.json"))); g.pop("morning"); json.dump(g, open(os.path.join(tmp, "night.json"), "w")); sent.clear(); os.remove(os.path.join(tmp, "tx_15m.csv"))
night.run_morning(tmp, now=D("2026-12-29T08:47:10"))
check("沒有夜盤資料也會提醒；過了 08:45 寫現在平倉", len(sent) == 1 and "現在平倉" in sent[0][0] and "05:00 收" not in sent[0][1])


# 口數看波動（12/29 起）：3% → 40 萬放寬到 0.75 ATR；早上的提醒用進場時記下來的比例
setup(sig=S(d="2026-12-29")); sent.clear(); c = Clk("2026-12-29T23:00:20")
r = night.run_entry(tmp, now=c, fetch=lambda: quote("2026-12-29", {"15:01": 38300, "22:30": 38000, "23:00": 38250, "23:01": 38252}, "23:01"), sleep=c.sleep)
check("12/29、ATR 是指數的 3.1% → 停損一次最多賠 3%、0.75 ATR", r["risk"] == .03 and "停損 37,350（0.75 ATR，900 點，1 口約賠 9,000 元）" in sent[0][1] and "停損一次最多賠 3%：波動大" in sent[0][1])
put(rows("2026-12-29", None, {**B, "02:15": (38200, 38200, 37600, 37700)}, 0)); sent.clear(); night.run_morning(tmp, now=D("2026-12-30T08:33:10"))
check("半夜跌 650 點沒碰到 0.75 ATR → 提醒 08:45 平倉", "08:45 開盤平倉" in sent[0][0])
g = json.load(open(os.path.join(tmp, "night.json"))); g.pop("morning"); json.dump({**g, "risk": .02}, open(os.path.join(tmp, "night.json"), "w")); sent.clear(); night.run_morning(tmp, now=D("2026-12-30T08:33:10"))
check("進場時是 2%（0.5 ATR）→ 照當時的停損算", "已碰到停損" in sent[0][0])
os.remove(os.path.join(tmp, "tx_15m.csv"))


# 7. 各種不做的情況
def go(t="2026-12-28T23:00:20", q=Q, **k):
    setup(**k); sent.clear(); c = Clk(t); return night.run_entry(tmp, now=c, fetch=(q if callable(q) else lambda: q), sleep=c.sleep)


check("休市日不做", go("2026-12-25T23:00:20") is None and not sent)
check("冬令 21:57 還沒到時間 → 不做、不留紀錄", go("2026-12-28T21:57:20") is None and not sent and not os.path.exists(os.path.join(tmp, "night.json")))
check("規則資料不是今天的 → 不推", go(sig=S(d="2026-12-24"))["status"] == "nodata" and not sent)
check("規則有部位 → 不做", go(sig=S(L={"pos": {"x": 1}}))["status"] == "busy" and not sent)
check("明天休市 → 不做", go("2026-12-31T23:00:20", sig=S(d="2026-12-31"))["status"] == "cal" and not sent)
check("停用線到了 → 不推", go(sig=S(night={"stats": {"stop": True}}))["status"] == "paused" and not sent)
L15 = {"stats": {}, "live": [[f"2027-01-{i:02d}", 1200.0, -.8, -.55] for i in range(4, 11)]}
r = go(sig=S(night=L15, gap10=L15))
check("和早盤跳空單合計賠超過帳戶 15% → 不推", r["status"] == "paused" and "合計" in r["why"] and not sent)
check("只有夜盤單賠、合計還不到 15% → 照推", go(sig=S(night=L15))["status"] == "signal" and len(sent) == 1)
check("以前碰過合計停用線 → 不推", go(state={"flat2": night.gap10.both_key()})["status"] == "paused" and not sent)
check("自己的規則帳戶（1.5 倍）暫停中 → 不推；只有標準那份暫停不影響", go(state={"acctS": 2})["status"] == "paused" and not sent and go(state={"acct": 2})["status"] == "signal")
check("動得不夠多 → 不推", go(q=quote("2026-12-28", {"15:01": 38300, "22:30": 38000, "23:00": 38170, "23:01": 38170}, "23:01"))["status"] == "none" and not sent)
check("放空也會推", go(q=quote("2026-12-28", {"15:01": 38300, "22:30": 38000, "23:00": 37700, "23:01": 37700}, "23:01"))["dir"] == -1 and "放空微台" in sent[0][0] and "停損 38,300" in sent[0][1])
r = go(t="2026-12-28T23:11:00")
check("超過 10 分鐘 → 不追", r["status"] == "late" and not sent)
old = quote("2026-12-24", {"15:01": 38300}, "23:01")
check("行情日期不對 → 第一次不推", go(t="2026-12-28T22:57:30", q=old)["status"] == "nodata")
r = go(t="2026-12-28T23:03:00", q=old)
check("第二次還是抓不到 → 推一則請自己看", r["status"] == "nodata" and len(sent) == 1 and "自己看" in sent[0][0] and "超過 180 點" in sent[0][1])
check("自己看：寫自己的口數和停損，提醒取消預約單", "微台 1 口，停損 600 點（0.5 ATR）" in sent[0][1] and "預約單要取消" in sent[0][1])
def boom(): raise RuntimeError("x")
check("抓價當掉不會中斷程式", go(t="2026-12-28T22:59:00", q=boom)["status"] == "nodata")
os.environ["SWING_CAPITAL"] = "200000"
r = go(); check("20 萬連 0.5 ATR 都不夠 → 推播寫今晚不做", r["status"] == "signal" and "資金不夠" in sent[0][0] and "今晚不做" in sent[0][1])
os.environ["SWING_CAPITAL"] = "2000000"
r = go(); check("200 萬 → 4 口、0.75 ATR", "微台 4 口" in sent[0][0] and "0.75 ATR" in sent[0][1]); os.environ.pop("SWING_CAPITAL")
setup(); c = Clk("2026-12-28T23:00:20"); sent.clear(); night.run_entry(tmp, now=c, fetch=lambda: Q, sleep=c.sleep, dry=True)
check("試跑不推播、不存檔", not sent and not os.path.exists(os.path.join(tmp, "night.json")))
check("auto：看時間決定模式", [night.auto(D("2026-12-28T" + t)) for t in ("21:57", "22:57", "08:33", "12:00")] == ["entry", "entry", "morning", ""])
swing.send = real_send
print("全部通過" if not bad else f"{bad} 項沒過"); sys.exit(1 if bad else 0)
