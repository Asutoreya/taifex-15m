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

# 3. swing.step：期貨 z 沒到、選擇權 z 到 → 隔天開盤進場
bars = [{"d": f"2026-12-{i:02d}", "o": 100 + i, "h": 102 + i, "l": 99 + i, "c": 101 + i, "atr": 5.0} for i in range(1, 6)]
st = {"lastBar": "2026-12-01", "pos": None, "pending": None, "trades": []}
ev = swing.step(st, bars[:3], {"2026-12-03": 0.4}, {"2026-12-03": 1.8})
assert st["pending"] and st["pending"]["action"] == "enter" and "選擇權" in st["pending"]["why"], st
swing.step(st, bars, {}, {})
assert st["pos"] and st["pos"]["entryDate"] == "2026-12-04" and st["pos"]["entry"] == 104, st
# 都沒到 → 不進
st = {"lastBar": "2026-12-01", "pos": None, "pending": None, "trades": []}
swing.step(st, bars, {"2026-12-03": 1.4}, {"2026-12-03": 1.4})
assert not st["pos"] and not st["pending"], st
# 沒給 ozmap（舊用法）照常
st = {"lastBar": "2026-12-01", "pos": None, "pending": None, "trades": []}
swing.step(st, bars[:3], {"2026-12-03": 1.6})
assert st["pending"]["why"].startswith("外資期貨 z +1.60"), st
print("test_opt_foreign OK")
