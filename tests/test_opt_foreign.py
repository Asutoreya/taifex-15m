"""opt_foreign.py 測試（假資料、不連網）：外資選擇權淨額、z 算法，以及 swing／signals 的「選擇權 z ≥ +1.5 也進場」。"""
import json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import opt_foreign as OF
import swing

# 1. 只取外資，買權淨 − 賣權淨
rows = []
for d, cl, cs, pl, ps in (("2026-01-02", 100, 30, 50, 80), ("2026-01-05", 10, 0, 0, 0)):
    rows.append({"date": d, "call_put": "買權", "institutional_investors": "外資",
                 "long_open_interest_balance_amount": cl, "short_open_interest_balance_amount": cs})
    rows.append({"date": d, "call_put": "賣權", "institutional_investors": "外資",
                 "long_open_interest_balance_amount": pl, "short_open_interest_balance_amount": ps})
    rows.append({"date": d, "call_put": "買權", "institutional_investors": "自營商",
                 "long_open_interest_balance_amount": 9999, "short_open_interest_balance_amount": 0})
rows.append({"date": "2026-01-06", "call_put": "買權", "institutional_investors": "外資",
             "long_open_interest_balance_amount": 1, "short_open_interest_balance_amount": 0})  # 只有買權 → 不算
r = OF.from_rows(rows)
assert set(r) == {"2026-01-02", "2026-01-05"}, r
assert r["2026-01-02"]["net"] == (100 - 30) - (50 - 80) == 100, r

# 1b. 期交所開放資料：和 FinMind 存下來的一樣；FinMind 晚一天就用它補，缺一天就不補
api = [{"Date": "20261224", "ContractCode": "臺指選擇權", "CallPut": cp, "Item": w, "ContractValueofOpenInterest(Long)(Thousands)": a, "ContractValueofOpenInterest(Short)(Thousands)": b}
       for cp, w, a, b in (("CALL", "自營商", "961132", "388899"), ("CALL", "外資及陸資", "1151362", "464339"), ("PUT", "外資及陸資", "545047", "532133"))]
x = OF.from_openapi_rows(api); assert x["2026-12-24"]["net"] == 674109, x
real = OF.load(os.path.join(ROOT, "data", "opt_foreign.csv"))
if "2026-12-24" in real: assert real["2026-12-24"] == x["2026-12-24"]
fm, op = OF.fetch_finmind, OF.fetch_openapi
with tempfile.TemporaryDirectory() as d:
    cp = os.path.join(d, "opt_foreign.csv"); base = {k: v for k, v in real.items() if k <= "2026-12-23"}
    OF.fetch_openapi = lambda: x
    for fin, keep, want in ((lambda s: {}, "2026-12-23", "2026-12-24"), (lambda s: 1 / 0, "2026-12-23", "2026-12-24"), (lambda s: {}, "2026-12-22", "2026-12-22")):
        OF.save({k: v for k, v in base.items() if k <= keep}, cp); OF.fetch_finmind = fin; OF.main(d); assert max(OF.load(cp)) == want, want
OF.fetch_finmind, OF.fetch_openapi = fm, op

# 2. z：和 foreign.py 一樣，前 60 天 5 日變化母體標準差（不含今天）
import random
random.seed(1)
v, data = 0.0, {}
for i in range(120):
    v += random.choice((-1, 1)) * 1000
    d = f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"
    data[d] = {"date": d, "call_put": 0, "put_net": 0, "net": v}
ds = sorted(data)
data[ds[-1]]["net"] = data[ds[-6]]["net"] + 50000     # 最後一天大增
o = OF.compute(data)
nv = [data[d]["net"] for d in ds]
ch = [nv[k] - nv[k - 5] for k in range(max(5, len(ds) - 1 - 60), len(ds) - 1)]
m = sum(ch) / len(ch); sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** 0.5
assert abs(o["z"] - round(50000 / sd, 2)) < 1e-9 and o["z"] >= 1.5, o["z"]
assert o["date"] == ds[-1] and len(o["history"]) == 30 and "億" in o["text"]
assert OF.z_by_date(o)[ds[-1]] == o["z"]

# 3. swing.step：期貨 z 沒到、選擇權 z 到且台指在 60 日線上 → 隔天開盤進場
def mkbars(last_close):
    bs = [{"d": f"2026-{9 + i // 28:02d}-{1 + i % 28:02d}", "o": 100.0, "h": 102.0, "l": 99.0, "c": 100.0, "atr": 5.0} for i in range(63)]
    bs[61]["c"] = last_close          # 訊號日收盤（60 日線約 100）
    bs[62].update(o=104.0, h=106.0, l=103.0, c=105.0)
    return bs
bars = mkbars(110.0); sd = bars[61]["d"]; st0 = bars[60]["d"]
st = {"lastBar": st0, "pos": None, "pending": None, "trades": []}
swing.step(st, bars[:62], {sd: 0.4}, {sd: 1.8})
assert st["pending"] and st["pending"]["action"] == "enter" and "選擇權" in st["pending"]["why"], st
swing.step(st, bars, {}, {})
assert st["pos"] and st["pos"]["entryDate"] == bars[62]["d"] and st["pos"]["entry"] == 104, st
# 台指在 60 日線下 → 選擇權訊號不算
bars = mkbars(90.0)
st = {"lastBar": st0, "pos": None, "pending": None, "trades": []}
swing.step(st, bars, {sd: 0.4}, {sd: 1.8})
assert not st["pos"] and not st["pending"], st
# 在季線下但期貨 z 到 → 照常進
st = {"lastBar": st0, "pos": None, "pending": None, "trades": []}
swing.step(st, bars[:62], {sd: 1.6}, {sd: 1.8})
assert st["pending"]["why"].startswith("外資期貨 z +1.60") and "選擇權" not in st["pending"]["why"], st
# 都沒到 → 不進
bars = mkbars(110.0)
st = {"lastBar": st0, "pos": None, "pending": None, "trades": []}
swing.step(st, bars, {sd: 1.4}, {sd: 1.4})
assert not st["pos"] and not st["pending"], st
# 沒給 ozmap（舊用法）照常
st = {"lastBar": st0, "pos": None, "pending": None, "trades": []}
swing.step(st, bars[:62], {sd: 1.6})
assert st["pending"]["why"].startswith("外資期貨 z +1.60"), st
# 4. add_ma60：tx_15m 太短時用 tx_1d.csv 補長
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, "tx_1d.csv"), "w") as f:
        f.write("time,open,high,low,close\n" + "".join(f"2026-0{1 + i // 28}-{1 + i % 28:02d},1,1,1,10\n" for i in range(70)))
    bs = [{"d": "2026-04-01", "c": 70.0}]
    swing.add_ma60(bs, tmp)
    assert abs(bs[0]["ma60"] - (59 * 10 + 70) / 60) < 1e-9, bs
print("test_opt_foreign OK")
