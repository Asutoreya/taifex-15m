"""tools/mypos.py 的假資料測試：python tests/test_mypos.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mypos  # noqa: E402

fails = 0


def check(name, cond):
    global fails
    print(("OK  " if cond else "FAIL"), name)
    fails += 0 if cond else 1


os.environ.pop("MY_POS", None)
os.environ.pop("NOTIFY_LIVE", None)
os.environ.pop("SWING_LIVE", None)
bars = [["2026-12-10", 39736, 38668, 38930, 1932.0], ["2026-12-11", 37584, 36480, 36554, 2000.0],
        ["2026-12-14", 38000, 36600, 37900, 2000.0], ["2026-12-15", 39000, 37800, 38800, 2000.0]]
m = {"dir": 1, "mul": 10, "qty": 1, "px": 30000.0, "date": "2026-12-11"}

# 1. 停損：初始 30000−2×2000＝26000；之後最高 39000−3×2000＝33000
c = mypos.calc(m, bars, z=0.5)
check("移動停損＝最高−3ATR", c["stop"] == 33000 and c["hit"] is None)
check("損益與 R", c["pnl"] == (38800 - 30000) * 10 and abs(c["R"] - round(8800 / 4000, 2)) < 1e-9)
check("z 中性不出場", not c["zExit"] and not c["zNear"])
# 2. 碰停損
c2 = mypos.calc(m, bars + [["2026-12-16", 38000, 32900, 33500, 2000.0]], z=0.5)
check("碰到停損", c2["hit"] == "2026-12-16" and c2["stop"] == 33000)
check("碰停損的推播", mypos.daily_msg(m, c2)[1] == "規則已在 12/16 出場" and "碰到停損 33,000" in mypos.daily_msg(m, c2)[2][0])
# 3. z 出場
c3 = mypos.calc(m, bars, z=-1.6)
check("外資 z ≤ −1.5 明天出場", c3["zExit"] and mypos.daily_msg(m, c3)[1] == "明天開盤出場")
check("z −1.2 接近", mypos.calc(m, bars, z=-1.2)["zNear"] and "注意" in mypos.daily_msg(m, mypos.calc(m, bars, z=-1.2))[1])
# 3b. z 到過出場線、隔天的日盤已經過了 → 已經出場，之後 z 回升也不會變回續抱（2026/12/31：12/21 到 −2.34，12/23 回到 +0.21 又推「續抱」）
b6 = [b + [b[3] - 50] for b in bars] + [["2026-12-16", 39500, 38300, 39000, 2000.0, 38500], ["2026-12-17", 40000, 38900, 39900, 2000.0, 39100]]
zz = {"2026-12-10": -1.9, "2026-12-14": 0.2, "2026-12-15": -1.5, "2026-12-16": -1.7, "2026-12-17": 0.4}
upto = lambda n, last: mypos.calc(m, b6[:n], zz[last], {d: v for d, v in zz.items() if d <= last})
c4 = upto(4, "2026-12-15")
check("到出場線那天收盤 → 明天出場", c4["zExit"] and not c4["zOut"] and mypos.daily_msg(m, c4)[1] == "明天開盤出場")
for n, d in ((5, "2026-12-16"), (6, "2026-12-17")):
    cz = upto(n, d)
    check(f"隔天起＝已經出場（{d}）", cz["zOut"] == {"d": "2026-12-16", "px": 38500, "zd": "2026-12-15", "z": -1.5} and not cz["zExit"]
          and mypos.daily_msg(m, cz)[1] == "規則已在 12/16 出場")
tx_ = "\n".join(mypos.daily_msg(m, cz)[2])
check("寫出場價、損益、要刪 MY_POS", "38,500" in tx_ and "+85,000" in tx_ and "MY_POS" in tx_)
check("外資資料晚到：前一天到出場線、今天的日盤過了 → 已經出場", mypos.calc(m, b6[:5], -1.5, {"2026-12-15": -1.5})["zOut"]["d"] == "2026-12-16")
check("進場前的 z 不算", mypos.calc(m, b6[:3], 0.2, {"2026-12-10": -1.9, "2026-12-14": 0.2})["zOut"] is None)
check("先碰停損就算停損", mypos.calc(m, bars + [["2026-12-16", 38000, 32900, 33500, 2000.0, 37900], b6[5]], .4, {"2026-12-16": -1.6})["hit"] == "2026-12-16")
low = mypos.calc(m, bars + [["2026-12-16", 38000, 32900, 33500, 2000.0, 37900]], -1.6, {"2026-12-15": -1.6})
check("同一天開盤出場早於盤中停損", low["hit"] is None and low["zOut"]["px"] == 37900)
sh = dict(m, dir=-1, px=39500.0, date="2026-12-15")
check("空單：z ≥ +1.5 隔天起已經出場", mypos.calc(sh, b6, .1, {"2026-12-15": 1.6})["zOut"]["d"] == "2026-12-16")
check("沒有開盤價（舊格式）也不會壞", "已在 12/16" in mypos.daily_msg(m, mypos.calc(m, [b[:5] for b in b6], .4, zz))[1])
# 4. 空單方向
ms = dict(m, dir=-1)
cs = mypos.calc(ms, bars, z=1.6)
check("空單初始停損往上、z ≥ +1.5 出場", cs["stop"] == 34000 and cs["hit"] == "2026-12-14" and cs["zExit"])
# 空單夜盤緊急停損（停損 ＋ 0.5 ATR）：到了就回補；只過停損沒到緊急停損 → 提醒
cx = {"hit": None, "stop": 34000, "atr": 1000}
nt = {"session": {"name": "夜盤", "high": 34600, "low": 33000}, "last": {"time": "2026-12-16 22:00", "c": 34550}}
ev = mypos.intraday_events(ms, cx, nt)
check("空單夜盤碰到緊急停損 → 回補", len(ev) == 1 and ev[0][1] == 5 and "緊急停損" in ev[0][2] and "34,500" in ev[0][3])
nt["session"]["high"] = 34200
ev = mypos.intraday_events(ms, cx, nt)
check("空單夜盤只過停損 → 提醒緊急停損價", len(ev) == 1 and ev[0][1] == 4 and "34,500" in ev[0][3])
nt["session"]["high"] = 36000; nt["session"]["low"] = 32000
ev = mypos.intraday_events(m, dict(cx, stop=33000), nt)
check("多單夜盤不用緊急停損（只提醒）", len(ev) == 1 and ev[0][1] == 4 and "只看日盤" in ev[0][2])
check("空單每日訊息有緊急停損價", "緊急停損" in "\n".join(mypos.daily_msg(dict(ms, px=37000.0), mypos.calc(dict(ms, px=37000.0), bars))[2]))

# 5. run：每日只推一次；盤中碰停損只推一次；換部位就重來
d = tempfile.mkdtemp()
json.dump({"txBars": bars}, open(os.path.join(d, "signals.json"), "w"))
json.dump({"z": 0.3}, open(os.path.join(d, "foreign.json"), "w"))
json.dump(m, open(os.path.join(d, "my_pos.json"), "w"))
check("daily 第一次推", len(mypos.run("daily", d)) == 1)
check("daily 同一天不重推", mypos.run("daily", d) == [])
intra = {"session": {"name": "日盤", "high": 38900, "low": 33100}, "last": {"time": "2026-12-16 10:00", "c": 33500},
         "foreign": {"date": "2026-12-15", "z": 0.3}}
json.dump(intra, open(os.path.join(d, "intraday.json"), "w"))
ev = mypos.run("intraday", d)
check("盤中接近停損（<0.3ATR）", len(ev) == 1 and ev[0][2] == "接近停損")
check("同一段不重推", mypos.run("intraday", d) == [])
intra["session"] = {"name": "夜盤", "high": 38900, "low": 32990}; intra["last"]["time"] = "2026-12-16 21:00"
json.dump(intra, open(os.path.join(d, "intraday.json"), "w"))
ev = mypos.run("intraday", d)
check("夜盤過停損只提醒（停損只看日盤）", len(ev) == 1 and ev[0][1] == 4 and "只看日盤" in ev[0][2] and "不用動" in ev[0][3])
intra["session"] = {"name": "日盤", "high": 38900, "low": 32990}; intra["last"]["time"] = "2026-12-17 10:00"
json.dump(intra, open(os.path.join(d, "intraday.json"), "w"))
ev = mypos.run("intraday", d)
check("盤中碰到停損", len(ev) == 1 and ev[0][2] == "碰到停損，出場")
check("碰停損不重推", mypos.run("intraday", d) == [])
intra["session"]["low"] = 37000; intra["last"]["c"] = 38000; intra["foreign"] = {"date": "2026-12-16", "z": -1.7}
json.dump(intra, open(os.path.join(d, "intraday.json"), "w"))
ev = mypos.run("intraday", d)
check("盤中外資 z 轉空", len(ev) == 1 and ev[0][2].startswith("外資轉向"))
json.dump(dict(m, px=31000), open(os.path.join(d, "my_pos.json"), "w"))
check("換部位重新推 daily", len(mypos.run("daily", d)) == 1)
# 5b. 照規則已經出場：只推一次，之後的交易日、盤中都不再推；更早的日子從 signals.json 的 foreign.ext 找
json.dump(m, open(os.path.join(d, "my_pos.json"), "w"))
def day(n, last, hist, ext=()):
    json.dump({"txBars": b6[:n], "foreign": {"ext": list(ext)}}, open(os.path.join(d, "signals.json"), "w"))
    json.dump({"date": last, "z": zz[last], "history": [{"date": k, "z": zz[k]} for k in hist]}, open(os.path.join(d, "foreign.json"), "w"))
    return [e[2] for e in mypos.run("daily", d)]
check("推播順序：明天出場 → 已出場一次 → 不再推", [day(4, "2026-12-15", ["2026-12-15"]), day(5, "2026-12-16", ["2026-12-15", "2026-12-16"]), day(6, "2026-12-17", ["2026-12-15", "2026-12-16", "2026-12-17"])]
      == [["明天開盤出場"], ["規則已在 12/16 出場"], []])
check("已經出場，盤中不推", mypos.run("intraday", d) == [])
os.remove(os.path.join(d, "mypos_state.json"))
check("超過 20 天前的看 foreign.ext", day(6, "2026-12-17", ["2026-12-17"], [["2026-12-15", -1.5]]) == ["規則已在 12/16 出場"])
# 6. 沒部位／MY_POS 優先
os.remove(os.path.join(d, "my_pos.json"))
check("沒部位不推", mypos.run("daily", d) == [])
os.environ["MY_POS"] = json.dumps(m)
check("MY_POS 環境變數", mypos.load_pos(d)["px"] == 30000.0)
os.environ["MY_POS"] = "{}"
check("MY_POS={} 視為沒部位", mypos.load_pos(d) is None)
os.environ.pop("MY_POS")


# 每日明細與變化說明
c = mypos.calc(m, bars, z=0.5)
check("每日明細從進場日開始", [r["d"] for r in c["rows"]] == ["2026-12-11", "2026-12-14", "2026-12-15"])
check("初始停損與上移門檻", c["stop0"] == 26000 and c["moveAt"] == 33000 + 3 * 2000)
cl = mypos.change_lines(m, c)
check("變化說明有 ATR 與停損", any("ATR" in x and "停損" in x for x in cl) and any("超過 39,000" in x for x in cl))

print("全部通過" if not fails else f"{fails} 項失敗")
sys.exit(1 if fails else 0)
