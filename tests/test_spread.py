"""tools/spread.py 假資料測試：z 的天數、避險三腳的方向和口數、看 4／6 天兩份要做的事、只有 100 萬以上才推。python tests/test_spread.py"""
import json, math, os, random, statistics, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, ROOT)
import foreign, opt_foreign  # noqa: E402
import signals as S  # noqa: E402
import spread as P  # noqa: E402
import swing, usmkt  # noqa: E402
os.environ.pop("SWING_CAPITAL", None); os.environ.pop("SWING_SMALL", None)
# 0. 停用中（2026/12/28 起）：沒有 spread、100 萬以上什麼都不推；下面打開 SPLIT 只是確認留著的程式還能用
assert swing.SPLIT is False
tmp0 = tempfile.mkdtemp(); os.system(f"cp -r {ROOT}/data/. {tmp0}/")
o0 = S.build(tmp0, offline=True)
assert o0["spread"] is None and P.messages(o0, S, 5000000, {}) == []
same = S.qty(o0, 3000000, "long")
swing.SPLIT = True; assert S.qty(o0, 3000000, "long") != same
print("test_spread 0 OK", same)
near = lambda a, b, e=1e-9: abs(a - b) < e

# 1. 看 5 天的算法和規則現在用的一模一樣（外資期貨、選擇權）；4、6 天只有天數不同
fr = foreign.load(os.path.join(ROOT, "data", "foreign.csv")); orr = opt_foreign.load(os.path.join(ROOT, "data", "opt_foreign.csv"))
assert P.z_look(fr, 5) == foreign.z_all(os.path.join(ROOT, "data", "foreign.csv")), "期貨"
assert P.z_look(orr, 5) == opt_foreign.z_all(os.path.join(ROOT, "data", "opt_foreign.csv")), "選擇權"
assert P.z_look(fr, 4) != P.z_look(fr, 5) and set(P.LOOKS) == {4, 6} and swing.THIRDS == len(P.LOOKS) + 1
print("test_spread 1 OK")

# 2. 避險三腳：站上 100 日線才抱；債券看殖利率（在均線下才抱）；口數＝帳戶 ÷ perLot
random.seed(1)
x = [random.gauss(0, 1) for _ in range(300)]
w = [(1 - 2 / 41) ** (299 - i) for i in range(300)]; m = sum(a * b for a, b in zip(w, x)) / sum(w)
v = sum(a * (b - m) ** 2 for a, b in zip(w, x)) / sum(w); k = 1 - sum(a * a for a in w) / sum(w) ** 2
assert near(P.ewm_sd(x), (v / k) ** .5) and 0.6 < P.ewm_sd(x) < 1.5
def series(c0, drift, vol, n=200, add=False):
    random.seed(7); c, out = c0, {}
    for i in range(n):
        c = c + random.gauss(drift, vol) if add else c * (1 + random.gauss(drift, vol)); out[f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"] = [c] * 4
    return out
up, dn, y = series(400, .002, .01), series(100, -.002, .004), series(4.5, -.004, .05, add=True)
t = P.trend({"gld": up, "dxy": dn, "tnx": y, "eur": {"2026-08-01": [1.1] * 4}}, 32.0)
g, d, b = t["legs"]
assert g["on"] and not d["on"] and b["on"] == (b["close"] < b["ma"]) and t["n"] == 1 + b["on"], t
sd = P.ewm_sd([q / p - 1 for p, q in zip([r[3] for r in up.values()], [r[3] for r in list(up.values())[1:]])])
assert near(g["w"], round(min(3, .1 / math.sqrt(3) / (sd * 252 ** .5)), 2)), g
one = list(up.values())[-1][3] / P.OZ_GLD * P.OZ_TAEL * 32
assert abs(g["perLot"] - one / (.1 / math.sqrt(3) / (sd * 252 ** .5))) < 1 and P.lots(g, 1e6) == int(1e6 / g["perLot"] + .5) and P.lots(d, 1e9) == 0, g
assert P.trend({"gld": up, "dxy": {}, "tnx": y, "eur": {}}, 32.0) is None
z = P.trend({"gld": up, "dxy": up, "tnx": y, "eur": {}}, None)
assert z["legs"][0]["perLot"] is None and P.lots(z["legs"][0], 1e6) == 0          # 沒有匯率：只寫方向，口數 0
print("test_spread 2 OK")

# 3. 用真的資料跑：看 5 天的那一份要和 signals.build 的部位一樣；頁面要的欄位都在、很小
tmp = tempfile.mkdtemp(); os.system(f"cp -r {ROOT}/data/. {tmp}/")
o = S.build(tmp, offline=True)
sp = o["spread"]
assert [q["look"] for q in sp["thirds"]] == [4, 6] and all(q["date"] == o["foreign"]["date"] for q in sp["thirds"]) and len(json.dumps(sp)) < 3000, sp
print("test_spread 3 OK", json.dumps(sp, ensure_ascii=False)[:300])

# 4. 要做的事的文字；資金 100 萬以下完全不推；同一件事只推一次
base = {"tx": {"date": "2027-04-01", "close": 40000.0, "atr": 1200.0}, "usFilter": {"size": .5}, "etf": {"close": 90.0}, "lev8": {"on": False}}
def out(**k):
    q = {"look": 4, "date": "2027-04-01", "z": 0, "oz": 0, "long": None, "pending": None, "post": None, "etf": {"action": "cash", "held": 0, "weight": 0}, **k}
    return {**base, "spread": {"thirds": [q], "trend": None}}
T = lambda o_, c=1200000: P.third_text(o_["spread"]["thirds"][0], o_, S, c)
assert T(out()) == ""
o1 = out(pending={"action": "enter", "why": "外資期貨 z +1.60 ≥ +1.5"})
assert T(o1) == "做多 微台 1 口＋正2 約 5.0 萬元，停損＝成交價 − 2,400 點", T(o1)          # 120 萬 ÷ 3 ＝ 40 萬 × 1.25 倍（半倉）＝ 50 萬
assert T({**o1, "lev8": {"on": True}}) == "做多 微台 1 口，停損＝成交價 − 2,400 點"            # 行情差 0.8 倍 → 40 萬
long_ = {"entryDate": "2027-03-01", "entry": 38000, "stop": 39000, "size": 1.0, "eff": 2.2, "target": 2.5, "eq": 1.1}
assert T(out(long=long_, pending={"action": "exit", "why": "x"}, post={"status": "pending", "stopDist": 2400})) == "多單全部出場；同一個開盤放空 微台 3 口，停損＝成交價 + 2,400 點"
assert T(out(long=long_, pending={"action": "add", "why": "x"})).startswith("多單補到約 2.50 倍：微台 2 口＋正2")
assert T(out(post={"status": "cover"}, etf={"action": "buy", "held": 0, "weight": .3})) == "空單回補；買 小型 0050 期貨 1 口" and T(out(etf={"action": "sell", "held": .3, "weight": 0})) == "小型 0050 期貨全部出場"
assert P.messages(o1, S, 999999, {}) == []
m = P.messages(o1, S, 1200000, {})
assert len(m) == 1 and "看 4 天那一份" in m[0][0] and "用 40 萬算" in m[0][1] and "z +1.60" in m[0][1], m
assert P.messages(o1, S, 1200000, {m[0][2]: m[0][3]}) == []
assert P.messages({**o1, "tx": {**base["tx"], "date": "2027-04-02"}}, S, 1200000, {}) == []      # 外資資料不是今天的：先不推
o2 = out(); o2["spread"]["trend"] = t
m = P.messages(o2, S, 1200000, {})
assert len(m) == 1 and m[0][0] == "避險三腳有變" and "黃金：買 台幣黃金期貨（1 台兩）" in m[0][1] and "美元：不做" in m[0][1] and P.messages(o2, S, 1200000, {"trend": m[0][3]}) == [], m
print("test_spread 4 OK")
