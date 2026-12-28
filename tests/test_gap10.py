"""tools/gap10.py（空手日的早盤跳空單）的假資料測試：python tests/test_gap10.py"""
import csv
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import gap10  # noqa: E402
gap10._night = lambda: None          # 測試不連網（行情資訊網、備援行情另外測）
import swing  # noqa: E402

fails = 0


def check(name, cond):
    global fails
    print(("OK  " if cond else "FAIL"), name)
    fails += 0 if cond else 1


for k in ("NTFY_TOPIC", "SWING_LIVE", "NOTIFY_LIVE", "SWING_CAPITAL"):
    os.environ.pop(k, None)
D = lambda s: datetime.fromisoformat(s)

# 1. 日期
check("12/28 的前一個交易日是 12/24（12/25 休市）", gap10.prev_day("2026-12-28") == "2026-12-24")
check("結算日：2027/1/20、2026/12/16", gap10.settle_day("2027-01-20") and gap10.settle_day("2026-12-16") and not gap10.settle_day("2026-12-23"))

# 2. 判斷（12/7 的實際數字：ATR 2068）
check("12/7 做空", gap10.judge(40698, 40223, 39523, 2068) == (-1, ""))
check("跳空剛好等於門檻不算", gap10.judge(40000, 40200, 40300, 1000)[0] == 0)
check("往上跳、10 點跌回開盤價下 → 不做", gap10.judge(40000, 40300, 40250, 1000) == (0, "10 點已經被拉回開盤價"))
check("10 點剛好在開盤價 → 不做", gap10.judge(40000, 40300, 40300, 1000)[0] == 0)
check("往上跳、守住 → 做多", gap10.judge(40000, 40300, 40301, 1000) == (1, ""))
L = gap10.levels(38162, 1443.5)
check("門檻價位：開盤 38451 以上、37873 以下", (L["up"], L["dn"], L["thr"], L["sl"], L["slS"], L["tp"]) == (38451, 37873, 289, 1083, 722, 2165))
check("門檻價位和判斷一致", gap10.judge(38162, L["up"], L["up"] + 1, 1443.5)[0] == 1 and gap10.judge(38162, L["up"] - 1, L["up"] + 1, 1443.5)[0] == 0
      and gap10.judge(38162, L["dn"], L["dn"] - 1, 1443.5)[0] == -1 and gap10.judge(38162, L["dn"] + 1, L["dn"] - 1, 1443.5)[0] == 0)

# 3. 口數：停損一次最多賠 2%（2026/12/28 以前）、3%（波動 ≥1.5%）、1.5%（波動 <1.5%）
check("60 萬、ATR 1443.5：1 口、0.75 ATR", gap10.size(600000, 1443.5, .02) == (1, .75))
check("40 萬：0.75 不夠 → 停損縮到 0.5 ATR、1 口", gap10.size(400000, 1443.5, .02) == (1, .5))
check("20 萬：做不了", gap10.size(200000, 1443.5, .02) == (0, .5))
check("300 萬：5 口", gap10.size(3000000, 1443.5, .02) == (5, .75))
check("剛好整除不會少 1 口", gap10.size(150000, 400, .02) == (1, .75))
R_ = gap10.risk_of
check("口數看波動：剛好 1.5% 算大、差一點算小、沒有資料用小的", R_(570, 38000) == .03 and R_(569.9, 38000) == .015 and R_(None, 38000) == R_(570, None) == R_(None, None) == .015)
check("2026/12/29 起才用新的", R_(1443.5, 38000, "2026-12-28") == .02 and R_(1443.5, 38000, "2026-12-29") == .03 and R_(400, 38000, "2026-12-28") == .02)
check("40 萬、ATR 1443.5（3.8%）→ 1 口、停損放寬到 0.75 ATR", gap10.size(400000, 1443.5, .03) == (1, .75))
check("40 萬、ATR 500（1.3%）→ 1 口；以前 2 口", gap10.size(400000, 500, .015) == (1, .75) and gap10.size(400000, 500, .02) == (2, .75))

# 4. 規則有沒有部位
S = lambda **k: {"systems": {"txLong": k.get("L", {}), "txShort": k.get("H", {})}, "postShort": k.get("P"), "tx": {"date": "2026-12-24", "close": 38000.0, "atr": 1443.5}}
P = lambda a: {"pending": {"action": a}}
check("空手", gap10.busy_today(S()) == "")
check("今天要進場做多", "進場做多" in gap10.busy_today(S(L=P("enter"))))
check("抱著多單", "多單" in gap10.busy_today(S(L={"pos": {"x": 1}})))
check("多單今天開盤出場、反手放空 → 有部位", "空單" in gap10.busy_today(S(L={"pos": {"x": 1}, **P("exit")}, P={"status": "pending"})))
check("空單今天開盤回補 → 空手", gap10.busy_today(S(P={"status": "cover"})) == "")
check("空單抱著", "空單" in gap10.busy_today(S(P={"status": "hold"})))
check("昨天已回補 → 空手", gap10.busy_today(S(P={"status": "done"})) == "")
check("散戶放空進場", "放空" in gap10.busy_today(S(H=P("enter"))))
check("散戶空單今天出場 → 空手", gap10.busy_today(S(H={"pos": {"x": 1}, **P("exit")})) == "")

# 5. 盤中流程：假的行情
tmp = tempfile.mkdtemp()
def setup(day="2026-12-28", sig=None, state=None, night=38162, night_t="2026-12-25 04:45", contract="202701"):
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    json.dump(sig or S(), open(os.path.join(tmp, "signals.json"), "w"))
    if state:
        json.dump(state, open(os.path.join(tmp, "signals_state.json"), "w"))
    with open(os.path.join(tmp, "tx_15m.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close", "volume", "contract", "session"])
        w.writerow(["2026-12-24 13:30", 38000, 38000, 38000, 38000, 1, contract, "day"])
        w.writerow([night_t, night, night, night, night, 1, contract, "night"])


def quote(day, px, upto="10:01", contract="202701", extra=()):
    """px：{分鐘結束: 收盤}；其他分鐘照前一個價格。"""
    t, last, out = D(day + "T08:46"), None, []
    while t.strftime("%H:%M") <= upto:
        k = t.strftime("%H:%M"); o = last if last is not None else px.get(k)
        last = px.get(k, last)
        out.append((k, o if o is not None else last, max(o or last, last), min(o or last, last), last)); t += timedelta(minutes=1)
    return {"sym": "TXFA7-F", "contract": contract, "cdate": day, "ticks": out}


class Clk:
    def __init__(s, t): s.t = D(t)
    def __call__(s): return s.t
    def sleep(s, n): s.t += timedelta(seconds=n)


sent = []
real_send = swing.send
swing.send = lambda t, m, p=3: (sent.append((t, m, p)) or (True, "HTTP 200"))
Q = quote("2026-12-28", {"08:46": 38600, "10:00": 38720, "10:01": 38730})
Q["ticks"][0] = ("08:46", 38600, 38610, 38580, 38600)
setup(); c = Clk("2026-12-28T09:56:20"); r = gap10.run_entry(tmp, now=c, fetch=lambda: Q, sleep=c.sleep)
check("等到 10:00 才判斷", c.t >= D("2026-12-28T10:00:08") and c.t < D("2026-12-28T10:00:30"))
check("往上跳 438 點、守住 → 做多訊號", r["status"] == "signal" and r["dir"] == 1 and r["gap"] == 438 and r["entry"] == 38720)
check("推播一則、最高等級", len(sent) == 1 and sent[0][2] == 5 and "做多微台 1 口" in sent[0][0])
m = sent[0][1]
check("40 萬 → 停損 0.5 ATR＝37,998、停利 40,885", "停損 37,998（0.5 ATR，722 點，1 口約賠 7,218 元）" in m and "停利 40,885" in m)
check("內容寫了平倉時間和資金", "13:44 前平倉" in m and "40 萬" in m)
print("----\n" + sent[0][0] + "\n" + m + "\n----")
pub = open(os.path.join(tmp, "gap10.json"), encoding="utf-8").read()
check("公開檔不含資金、口數", "capital" not in pub and "口" not in pub and "400000" not in pub)
r2 = gap10.run_entry(tmp, now=Clk("2026-12-28T10:03:00"), fetch=lambda: Q, sleep=lambda n: None)
check("第二次觸發不重複推", len(sent) == 1 and r2["status"] == "signal")

# 6. 平倉提醒
sent.clear()
Q2 = quote("2026-12-28", {"08:46": 38600, "10:00": 38720, "10:01": 38730, "13:30": 39100}, "13:37")
check("13:22 不是結算日 → 還不推", gap10.run_exit(tmp, now=D("2026-12-28T13:22:30"), fetch=lambda: Q2) is None and not sent)
r = gap10.run_exit(tmp, now=D("2026-12-28T13:37:20"), fetch=lambda: Q2)
check("13:37 提醒平倉、寫現在損益", len(sent) == 1 and "13:44 前平倉" in sent[0][0] and "+380 點" in sent[0][1])
print("----\n" + sent[0][0] + "\n" + sent[0][1] + "\n----")
gap10.run_exit(tmp, now=D("2026-12-28T13:40:20"), fetch=lambda: Q2)
check("平倉提醒只推一次", len(sent) == 1)
Q2b = quote("2026-12-28", {"08:46": 38600, "10:00": 38720, "10:01": 38730, "11:20": 37990, "11:30": 38500, "13:44": 39210, "13:45": 38900}, "13:45")
c = Clk("2026-12-28T13:40:20"); gap10.run_exit(tmp, now=c, fetch=lambda: Q2b, sleep=c.sleep)
g = gap10.load_log(tmp)["2026-12-28"]
check("收盤後用 1 分K 記結果：0.75 ATR 抱到 13:44 的 39,210、0.5 ATR 先碰停損 37,998", c.t >= D("2026-12-28T13:45:20") and g["exit"] == 39210 and g["how"] == "13:44"
      and abs(g["exitS"] - (38720 - .5 * 1443.5)) < .1 and g["howS"] == "停損" and len(sent) == 1)
os.remove(os.path.join(tmp, "gap10.json")); sent.clear()
c = Clk("2026-12-28T10:00:30"); gap10.run_entry(tmp, now=c, fetch=lambda: Q, sleep=c.sleep); sent.clear()
Q3 = quote("2026-12-28", {"08:46": 38600, "10:00": 38720, "10:01": 38730, "11:20": 37990, "11:30": 38500}, "13:37")
gap10.run_exit(tmp, now=D("2026-12-28T13:37:20"), fetch=lambda: Q3)
check("盤中碰過停損 → 提醒寫已碰到停損", "11:20 已碰到停損" in sent[0][0] and "還沒出的話現在就平倉" in sent[0][1])

# 7. 各種不做的情況
def go(t="2026-12-28T10:00:20", q=Q, **k):
    setup(**k); sent.clear(); c = Clk(t); return gap10.run_entry(tmp, now=c, fetch=(q if callable(q) else lambda: q), sleep=c.sleep)
check("休市日不做", go("2026-12-25T10:00:20") is None and not sent)
check("規則資料不是前一個交易日 → 不推", go(sig={**S(), "tx": {"date": "2026-12-23", "atr": 1443.5}})["status"] == "nodata" and not sent)
check("規則有部位 → 不做", go(sig=S(L={"pos": {"x": 1}}))["status"] == "busy" and not sent)
check("停用線到了 → 不推", go(sig={**S(), "gap10": {"stats": {"stop": True}}})["status"] == "paused" and not sent)
os.environ["SWING_CAPITAL"] = "350000"
check("停用線看自己的版本：35 萬做 0.5 ATR，只有 0.75 那個停用 → 照推", go("2026-12-29T10:00:20", quote("2026-12-29", {"08:46": 38600, "10:00": 38720, "10:01": 38730}), night_t="2026-12-29 04:45",
      sig={**S(), "tx": {"date": "2026-12-28", "close": 38000.0, "atr": 1443.5}, "gap10": {"stats": {"stop": True}, "statsS": {"stop": False}}})["status"] == "signal" and "0.5 ATR" in sent[0][1])
os.environ.pop("SWING_CAPITAL")
check("一張成交要取消另一張", "一張成交，另一張馬上取消" in sent[0][1])
bad2 = {**S(), "gap10": {"stats": {}, "live": [[f"2027-01-{i:02d}", 1400.0, -.78, -.53] for i in range(4, 9)]}, "night": {"stats": {}, "live": [[f"2027-01-{i:02d}", 1400.0, -.78, -.53] for i in range(4, 9)]}}
r = go(sig=bad2)
check("兩招合計賠超過帳戶 15% → 不推；公開檔只寫停用，不寫賠幾 %", r["status"] == "paused" and "合計" in r["why"] and "15%" in r["why"] and not sent and "18" not in open(os.path.join(tmp, "gap10.json"), encoding="utf-8").read())
check("以前碰過合計停用線 → 之後漲回來、換資金也不會自己恢復", go(state={"flat2": gap10.both_key()})["status"] == "paused" and not sent)
check("檢查完改了 START → 舊的記號失效，照常推", go(state={"flat2": "2026-12-01|2026-12-01"})["status"] == "signal" and len(sent) == 1)
os.environ["SWING_SMALL"] = "0"
check("規則帳戶 −35% 暫停中 → 不推", go(state={"acct": 2})["status"] == "paused" and not sent)
os.environ["SWING_SMALL"] = "1"
check("小帳戶看 1.5 倍那一份：標準那份暫停、自己這份沒有 → 照推", go(state={"acct": 2, "acctS": 1})["status"] == "signal" and len(sent) == 1)
check("小帳戶看 1.5 倍那一份：自己這份暫停 → 不推", go(state={"acct": 1, "acctS": 2})["status"] == "paused" and not sent)
check("跳空不夠大", go(q=quote("2026-12-28", {"08:46": 38300, "10:00": 38400}))["why"] == "跳空不夠大" and not sent)
check("被拉回", go(q=quote("2026-12-28", {"08:46": 38600, "10:00": 38590}))["why"] == "10 點已經被拉回開盤價" and not sent)
check("10:20 以後不追", go("2026-12-28T10:21:00")["status"] == "late" and not sent)
check("行情一直沒到 10:00 → nodata", go(q=quote("2026-12-28", {"08:46": 38600}, "09:40"))["status"] == "nodata" and not sent)
check("行情日期不對 → nodata", go(q=quote("2026-12-24", {"08:46": 38600, "10:00": 38720}))["status"] == "nodata" and not sent)
def boom(): raise RuntimeError("x")
check("行情抓不到 → nodata、不當掉", go(q=boom)["status"] == "nodata" and not sent)
check("第二次還抓不到 → 請使用者自己看，寫出門檻", go("2026-12-28T10:03:20", q=boom)["status"] == "nodata" and len(sent) == 1 and "38,451 以上或 37,873 以下" in sent[0][1])
m = sent[0][1]
check("自己看：40 萬寫 0.5 ATR 的停損和口數、13:44 平倉", "微台 1 口。停損 722 點（0.5 ATR）、停利 2,165 點" in m and "13:44 前平倉" in m and "結算" not in m)
r = gap10.run_entry(tmp, now=Clk("2026-12-28T10:08:20"), fetch=boom, sleep=lambda n: None)
check("自己看：同一天只推一次", r["warned"] and len(sent) == 1)
sent.clear(); gap10.run_exit(tmp, now=D("2026-12-28T13:22:30"), fetch=boom); check("自己看的那天：13:22 不是結算日，還不推", not sent)
gap10.run_exit(tmp, now=D("2026-12-28T13:37:20"), fetch=boom); gap10.run_exit(tmp, now=D("2026-12-28T13:40:20"), fetch=boom)
check("自己看的那天也提醒平倉，只推一次", len(sent) == 1 and "13:44 前平倉" in sent[0][0] and "沒做就不用管" in sent[0][1])
SD0 = {**S(), "tx": {"date": "2027-01-19", "close": 38000.0, "atr": 1443.5}}
go("2027-01-20T10:03:20", q=boom, sig=SD0, night_t="2027-01-20 04:45")
check("自己看：結算日寫 13:29、看今天到期的那個月", "13:29 前平倉" in sent[0][1] and "今天到期的那個月" in sent[0][1])
sent.clear(); gap10.run_exit(tmp, now=D("2027-01-20T13:22:30"), fetch=boom); check("自己看：結算日 13:22 就提醒", len(sent) == 1 and "13:29 前平倉" in sent[0][0])
os.environ["SWING_CAPITAL"] = "200000"; go("2026-12-28T10:03:20", q=boom); check("自己看：資金不夠 1 口就不推", not sent); os.environ.pop("SWING_CAPITAL")
QL = {**Q, "ticks": [x for x in Q["ticks"] if x[0] >= "09:10"]}
check("行情從 09:10 才開始 → 不拿它當開盤價", go(q=QL)["why"] == "沒有 08:45 開盤那一分鐘的價格" and not sent)
old_night = gap10._night
gap10._night = lambda: None
check("夜盤收盤沒有 → nodata", go(night_t="2026-12-25 03:45")["status"] == "nodata" and not sent)
gap10._night = lambda: {"bars": [(D("2026-12-25T04:45"), 1, 1, 1, 38162, 5)], "contract": "202701"}
check("tx_15m 還沒更新 → 改用行情資訊網的夜盤", go(night_t="2026-12-25 03:45")["status"] == "signal" and len(sent) == 1)
gap10._night = old_night
check("合約不同（換月）→ 不拿舊合約的夜盤來比", go(contract="202612", q=Q)["status"] in ("nodata",) and not sent)
os.environ["SWING_CAPITAL"] = "200000"
go(); check("資金不夠 1 口 → 說明今天不做", "資金不夠" in sent[0][0] and "今天不做" in sent[0][1])
r = gap10.run_exit(tmp, now=D("2026-12-28T13:37:20"), fetch=lambda: Q2); check("資金不夠的那天不提醒平倉", len(sent) == 1)
os.environ["SWING_CAPITAL"] = "3000000"
go(); check("300 萬 → 5 口", "做多微台 5 口" in sent[0][0]); os.environ.pop("SWING_CAPITAL")
# 口數看波動：12/29 起進場的單；平倉提醒用進場時記下來的比例
def go2(atr, close, risk_is, txt):
    setup(sig={**S(), "tx": {"date": "2026-12-28", "close": close, "atr": atr}}, night_t="2026-12-29 04:45"); sent.clear(); c = Clk("2026-12-29T10:00:20")
    r = gap10.run_entry(tmp, now=c, fetch=lambda: quote("2026-12-29", {"08:46": 38600, "10:00": 38720, "10:01": 38730}), sleep=c.sleep)
    check(f"12/29、ATR {atr:g}：{txt}", r["status"] == "signal" and r["risk"] == risk_is and txt in sent[0][1])
go2(1443.5, 38000.0, .03, "停損 37,637（0.75 ATR，1,083 點，1 口約賠 10,826 元）"); check("寫停損一次最多賠 3% 和原因", "停損一次最多賠 3%：波動大" in sent[0][1])
g_ = json.load(open(os.path.join(tmp, "gap10.json"))); Q5 = quote("2026-12-29", {"08:46": 38600, "10:00": 38720, "11:00": 37900, "11:01": 38800, "13:37": 38800}, "13:37")
sent.clear(); gap10.run_exit(tmp, now=D("2026-12-29T13:37:20"), fetch=lambda: Q5); check("跌 820 點沒碰到 0.75 ATR 停損", "前平倉" in sent[0][0])
json.dump({**g_, "risk": .02}, open(os.path.join(tmp, "gap10.json"), "w")); sent.clear(); gap10.run_exit(tmp, now=D("2026-12-29T13:37:20"), fetch=lambda: Q5); check("進場時是 2%（0.5 ATR）→ 照當時的停損算，已碰到", "已碰到停損" in sent[0][0])
go2(500, 38000.0, .015, "停損 38,345（0.75 ATR，375 點，1 口約賠 3,750 元）"); check("寫停損一次最多賠 1.5% 和原因", "停損一次最多賠 1.5%：波動小" in sent[0][1])
SD = {**S(), "tx": {"date": "2027-01-19", "close": 38000.0, "atr": 1443.5}}
setup(sig=SD, night_t="2027-01-20 04:45"); sent.clear(); Q4 = quote("2027-01-20", {"08:46": 38600, "10:00": 38720, "10:01": 38730}); c = Clk("2027-01-20T10:00:20")
r = gap10.run_entry(tmp, now=c, fetch=lambda: Q4, sleep=c.sleep)
check("結算日寫 13:29", r["settle"] and "13:29 前平倉（今天結算）" in sent[0][1])
sent.clear(); gap10.run_exit(tmp, now=D("2027-01-20T13:22:30"), fetch=lambda: Q4); check("結算日 13:22 就提醒", len(sent) == 1 and "13:29 前平倉" in sent[0][0])
swing.send = real_send

# 8. 收盤後重算成績
def bars(day, px, c="202701", ses="day"):
    return [{"time": f"{day} {t}", "open": o, "high": h, "low": l, "close": cl, "contract": c, "session": ses} for t, o, h, l, cl in px]
night = lambda day, p, c="202701": bars(day, [("04:45", p, p, p, p)], c, "night")
base = [("08:45", 38600, 38700, 38550, 38650), ("09:45", 38650, 38750, 38640, 38720), ("10:00", 38730, 38800, 38700, 38790), ("13:30", 39000, 39100, 38990, 39050)]
rows = night("2026-12-25", 38162) + bars("2026-12-28", base) + night("2026-12-29", 39000) + bars("2026-12-29", [("08:45", 39100, 39100, 39000, 39050), ("09:45", 39050, 39060, 39040, 39050), ("10:00", 39050, 39060, 39040, 39050), ("13:30", 39000, 39000, 39000, 39000)])
tx = [{"d": d, "atr": 1443.5} for d in ("2026-12-24", "2026-12-28", "2026-12-29")]
H = gap10.history(rows, tx, lambda d: False)
check("收盤後重算：12/28 做多 38730→39050", H[0]["dir"] == 1 and H[0]["entry"] == 38730 and H[0]["exit"] == 39050 and H[0]["pts"] == 320 and H[0]["how"] == "13:44")
check("報酬＝ATR 單位、扣成本", abs(H[0]["r"] - round((320 / 38730 - .00025) * 38730 / 1443.5, 3)) < 1e-9)
check("12/29 跳空不夠", H[1]["dir"] == 0 and H[1]["why"] == "跳空不夠大")
lg = {"2026-12-28": {"dir": 1, "entry": 38720.0, "exit": 39210.0, "how": "13:44", "exitS": 37998.3, "howS": "停損"}}
h1 = gap10.history(rows, tx, lambda d: False, lg)[0]
check("有 1 分K 紀錄就用紀錄", (h1["entry"], h1["exit"], h1["pts"], h1["exitS"], h1["ptsS"]) == (38720, 39210, 490, 37998, -722) and h1["rS"] < -.5 < h1["r"])
check("規則有部位的日子不算", gap10.history(rows, tx, lambda d: True)[0]["why"] == "規則有部位")
check("今天還沒收盤先不算成績", len(gap10.history(night("2026-12-25", 38162) + bars("2026-12-28", base[:3]), tx, lambda d: False)) == 0)
sl = [("10:00", 38730, 38740, 38700, 38700), ("10:15", 38700, 38700, 37600, 37700), ("13:30", 39000, 39100, 38990, 39050)]
check("先碰停損", gap10.replay([(f"2026-12-28 {t}", o, h, l, c, "") for t, o, h, l, c in sl], 1, 1083, 2165) == (38730 - 1083, "停損"))
gapdn = [("10:00", 38730, 38740, 38700, 38700), ("10:15", 37000, 37100, 36900, 37000)]
check("跳過停損用開盤價", gap10.replay([(f"2026-12-28 {t}", o, h, l, c, "") for t, o, h, l, c in gapdn], 1, 1083, 2165) == (37000, "停損"))
check("做空停利", gap10.replay([("2026-12-28 10:00", 38730, 38740, 36000, 36500, "")], -1, 1083, 2165) == (38730 - 2165, "停利"))
T = [{"d": "2026-12-20", "r": 9}] + [{"d": f"2027-01-{i:02d}", "r": -1.0} for i in range(4, 9)]
s = gap10.stats(T)
check("停用線：從高點回落 5 ATR", s["n"] == 5 and s["cum"] == -5 and s["stop"] and not gap10.stats(T[:-1])["stop"])
back = T + [{"d": "2027-01-11", "r": 3.0, "rS": -9}, {"d": "2027-01-12", "r": 1.5, "rS": 9}]
check("停用以後漲回來也不會自己恢復", gap10.stats(back)["dd"] == -.5 and gap10.stats(back)["stop"] and gap10.stats(back)["maxDD"] == -5)
sec = {"stats": {"stop": False, "v": 1}, "statsS": {"stop": True, "v": 2}}
check("看自己在做的版本：30 萬（或低波動的 40 萬）＝0.5 ATR、40 萬和 300 萬＝0.75 ATR；沒有 0.5 的就用 0.75", gap10.mine(sec, 300000, 1443.5, 38000)["v"] == 2 and gap10.mine(sec, 400000, 1443.5, 38000)["v"] == 1 and gap10.mine(sec, 400000, 1443.5, 99000)["v"] == 2 and gap10.mine(sec, 3000000, 1443.5, 38000)["v"] == 1
      and gap10.mine({"stats": {"v": 1}}, 300000, 1443.5, 38000)["v"] == 1 and gap10.mine(None, 400000, None, None) == {})
check("0.5 ATR 版本另外算", gap10.stats(back, key="rS")["cum"] == -5 and gap10.stats(back, key="rS")["maxDD"] == -14)
# 9. 兩招合計停用線（帳戶的 15%）
F = lambda g=(), n=(), atr=1000.0: {"tx": {"atr": atr}, "gap10": {"live": [list(x) for x in g]}, "night": {"live": [list(x) for x in n]}}
b = gap10.both(F([("2027-01-04", 1000.0, -.8, -.6)], [("2027-01-04", 1000.0, -.8, -.6)]), 400000)
check("40 萬、ATR 1000 做 1 口 0.75 ATR：兩筆各賠 0.8 ATR＝帳戶的 4%", b == {"n": 2, "cum": -.04, "dd": -.04, "maxDD": -.04, "stop": False})
b = gap10.both(F([("2027-01-04", 1416.2, -.8, -.6)], atr=1416.2), 400000)
check("40 萬、ATR 1416 只能做 0.5 ATR 停損 → 用 rS 那個版本", abs(b["cum"] + .6 * 1416.2 * 10 / 400000) < 1e-4)
check("60 萬、ATR 1416 做 1 口 0.75 ATR；300 萬做 5 口", abs(gap10.both(F([("2027-01-04", 1416.2, -.8, -.6)]), 600000)["cum"] + .8 * 14162 / 600000) < 1e-4
      and abs(gap10.both(F([("2027-01-04", 1416.2, -.8, -.6)]), 3000000)["cum"] + .8 * 14162 * 5 / 3000000) < 1e-4)
check("20 萬連 1 口都做不到 → 不算", gap10.both(F([("2027-01-04", 1416.2, -.8, -.6)]), 200000)["n"] == 0)
b = gap10.both(F([("2027-01-04", 1000.0, 2.0, 2.0), ("2027-01-05", 1000.0, 1.0, 1.0)], [("2027-01-04", 1000.0, -2.0, -2.0)]), 400000)
check("同一天先算早盤單、再算夜盤單", b["maxDD"] == -.05 and b["cum"] == .025 and b["dd"] == -.025)
loss = lambda n, r=-.8, d0=1: [(f"2027-02-{i:02d}", 1000.0, r, r) for i in range(d0, d0 + n)]
check("剛好 15% 就停、差一點不停", gap10.both(F(loss(3, -1.0), loss(3, -1.0)), 400000)["stop"] and not gap10.both(F(loss(3, -.99), loss(3, -.99)), 400000)["stop"])
b = gap10.both(F(loss(4, -1.0) + [("2027-02-20", 1000.0, 9.0, 9.0)], loss(3, -1.0)), 400000)
check("停用以後漲回來還是停用", b["stop"] and b["dd"] == 0)
b = gap10.both(F(loss(2, .1), loss(12, -.5)), 1000000)
check("夜盤單自己掉 5 ATR 先停用 → 之後那幾筆沒做，不算進合計", b["n"] == 12 and abs(b["cum"] - (2 * .1 - 10 * .5) * 1000 * 10 * 2 / 1000000) < 1e-9)
b = gap10.both(F([("2027-01-04", 1000.0, -.8, -.6, .03)], [("2027-01-04", 400.0, -.8, -.6, .015)]), 400000)
check("合計：每筆用進場時的比例（3% 做 1 口、1.5% 做 2 口）", b["n"] == 2 and abs(b["cum"] + .8 * (1000 * 10 + 400 * 10 * 2) / 400000) < 1e-4)
b = gap10.both(F([("2027-01-04", 1443.5, -.8, -.6, .03)]), 400000)
check("40 萬、ATR 1443.5 用 3% → 0.75 ATR 那個版本", abs(b["cum"] + .8 * 14435 / 400000) < 1e-4)
check("沒有資料也不會當掉", gap10.both({}, 400000) == {"n": 0, "cum": 0.0, "dd": 0.0, "maxDD": 0.0, "stop": False} and gap10.both({"tx": {}, "gap10": None, "night": None}, 400000)["n"] == 0)
check("記號用程式裡的 START，不看 signals.json", gap10.both_key() == "2026-12-28|2026-12-28" and gap10.both_off(tmp, {"gap10": None, "night": None}, 400000) is False)
check("實戰清單只放 START 以後的單", gap10.live_rows([{"d": "2026-12-20", "atr": 1000.04, "r": 1, "rS": 2}, {"d": "2026-12-28", "atr": 1000.04, "r": -.1, "rS": -.2}]) == [["2026-12-28", 1000.0, -.1, -.2, .02]]
      and gap10.live_rows([{"d": "2027-01-04", "atr": 1000.04, "r": -.1, "rS": -.2, "risk": .015}]) == [["2027-01-04", 1000.0, -.1, -.2, .015]])
check("夜盤還沒收完 → 門檻先不算", gap10.day_ref(bars("2026-12-24", base) + bars("2026-12-24", [("23:45", 1, 1, 1, 1)], ses="night"), "2026-12-24") is None)
check("夜盤收完 → 有 05:00 收盤", gap10.day_ref(bars("2026-12-24", base) + night("2026-12-25", 38162), "2026-12-24") == 38162)
check("auto：看時間決定模式", gap10.auto(D("2026-12-28T09:57")) == "entry" and gap10.auto(D("2026-12-28T13:37")) == "exit" and gap10.auto(D("2026-12-28T12:00")) == "")
shutil.rmtree(tmp)
print("全部通過" if not fails else f"{fails} 項沒過")
sys.exit(1 if fails else 0)
