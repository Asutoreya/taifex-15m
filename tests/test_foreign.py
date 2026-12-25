"""foreign.py 測試（不連網）：z 值計算、門檻判讀、FinMind／期交所格式解析、attach。"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import foreign as F

# 1. 假資料：前 70 天淨部位每天 +100 / -100 交替小波動，最後一天 5 日內大增
rows = {}
net = 0.0
for i in range(70):
    net += 100 if i % 2 else -100
    d = f"2025-01-{i + 1:02d}" if i < 31 else (f"2025-02-{i - 30:02d}" if i < 59 else f"2025-03-{i - 58:02d}")
    rows[d] = {"date": d, "tx_long": 0, "tx_short": 0, "mtx_long": 0, "mtx_short": 0, "net": net}
last = max(rows)
rows[last]["net"] += 5000
out = F.compute(rows)
assert out["date"] == last, out["date"]
assert out["z"] is not None and out["z"] > 1.5, out["z"]
assert out["signal"] == "long" and out["text"].startswith("偏多（外資大增）"), out["text"]
assert len(out["history"]) == 20

# 2. 門檻
assert F.label(1.5)[1] == "long" and F.label(-1.5)[1] == "short"
assert F.label(1.2)[1] == "long_weak" and F.label(-1.2)[1] == "short_weak"
assert F.label(0.3)[1] == "neutral" and F.label(None)[1] == "neutral"

# 3. 資料不足（不到 45 天）→ z 是 None
few = dict(list(sorted(rows.items()))[:30])
assert F.compute(few)["z"] is None

# 4. FinMind 列：小台除以 4、只取外資
fm = [
    {"futures_id": "TX", "date": "2026-12-10", "institutional_investors": "外資", "long_open_interest_balance_volume": 1000, "short_open_interest_balance_volume": 3000},
    {"futures_id": "MTX", "date": "2026-12-10", "institutional_investors": "外資", "long_open_interest_balance_volume": 800, "short_open_interest_balance_volume": 400},
    {"futures_id": "TX", "date": "2026-12-10", "institutional_investors": "投信", "long_open_interest_balance_volume": 9, "short_open_interest_balance_volume": 9999},
]
r = F.from_finmind_rows(fm)["2026-12-10"]
assert r["net"] == -2000 + 100, r

# 5. 期交所 CSV 解析
txt = ("日期,商品名稱,身份別,多方交易口數,多方交易契約金額(千元),空方交易口數,空方交易契約金額(千元),多空交易口數淨額,多空交易契約金額淨額(千元),"
       "多方未平倉口數,多方未平倉契約金額(千元),空方未平倉口數,空方未平倉契約金額(千元),多空未平倉口數淨額,多空未平倉契約金額淨額(千元)\n"
       "2026/12/10,臺股期貨,自營商,1,1,1,1,0,0,5,5,6,6,-1,-1\n"
       "2026/12/10,臺股期貨,外資及陸資,1,1,1,1,0,0,\"12,000\",1,\"40,000\",1,-28000,1\n")
p = F.parse_taifex(txt, "TXF")
assert p == {"2026-12-10": (12000.0, 40000.0)}, p

# 6. attach：不帶 history；沒檔案不動
with tempfile.TemporaryDirectory() as d:
    jp = os.path.join(d, "f.json")
    json.dump(out, open(jp, "w"))
    snap = F.attach({"x": 1}, jp)
    assert snap["foreign"]["signal"] == "long" and "history" not in snap["foreign"]
    assert F.attach({"x": 1}, os.path.join(d, "none.json")) == {"x": 1}
    # save/load 來回
    cp = os.path.join(d, "f.csv")
    F.save(rows, cp)
    back = F.load(cp)
    assert abs(back[last]["net"] - rows[last]["net"]) < 1e-6

# 7. 單日變化與門檻（外資轉空後放空 1 天還是 2 天）
import statistics
import random
rnd = random.Random(7)
nets, cur = [], 0.0
for _ in range(80):
    cur += rnd.randint(-3000, 3000)
    nets.append(cur)
days = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(80)]
rw = {d: {"net": n} for d, n in zip(days, nets)}
dc = F.day_changes(rw)
chg = [b - a for a, b in zip(nets, nets[1:])]
x = dc[days[79]]
assert x["chg"] == chg[78] and abs(x["sd"] - statistics.stdev(chg[18:78])) < 1e-9, x      # 前 60 天、不含當天
assert abs(x["k"] - chg[78] / x["sd"]) < 1e-12
assert days[40] not in dc and days[41] in dc                                             # 至少要有 40 個單日變化
assert abs(F.next_sd(rw) - statistics.stdev(chg[-60:])) < 1e-9                            # 明天的門檻含今天
assert F.next_sd({d: rw[d] for d in days[:30]}) is None

# 8. 期交所開放資料：格式、只接下一個交易日、FinMind 有的那天以 FinMind 為準；三個來源的順序
api = [{"Date": "20261224", "ContractCode": c, "Item": w, "OpenInterest(Long)": a, "OpenInterest(Short)": b} for c, w, a, b in
       (("臺股期貨", "自營商", "1749", "4420"), ("臺股期貨", "外資及陸資", "6071", "105555"), ("小型臺指期貨", "外資及陸資", "3641", "2254"), ("微型臺指期貨", "外資及陸資", "15226", "776"))]
o = F.from_openapi_rows(api); assert o == {"2026-12-24": {"date": "2026-12-24", "tx_long": 6071.0, "tx_short": 105555.0, "mtx_long": 3641.0, "mtx_short": 2254.0, "net": -99137.25}}, o
real = F.load()
if "2026-12-24" in real: assert real["2026-12-24"] == o["2026-12-24"]                      # 和 FinMind 存下來的一模一樣
assert F.from_openapi_rows(api[:2]) == {}                                                 # 小台還沒有 → 先不要
assert F.latest_only({"2026-12-23": 1}, o) == o and F.latest_only({"2026-12-22": 1}, o) == {} and F.latest_only({"2026-12-24": 1}, o) == {}
def boom(*a): raise OSError("掛了")
with tempfile.TemporaryDirectory() as d:
    F.CSV_P, F.JSON_P, F.DATA = os.path.join(d, "f.csv"), os.path.join(d, "f.json"), d
    F.load.__defaults__ = F.save.__defaults__ = (F.CSV_P,)
    base = {k: v for k, v in real.items() if k <= "2026-12-23"}
    F.save(base); F.fetch_openapi = lambda s=None: o; calls = []
    F.fetch_taifex = lambda s: (calls.append(1), boom())[1]
    F.fetch_finmind = lambda s: {"2026-12-23": base["2026-12-23"]}; F.main()                # FinMind 晚一天 → 開放資料補
    assert max(F.load()) == "2026-12-24" and json.load(open(F.JSON_P))["date"] == "2026-12-24" and not calls
    F.save(base); F.fetch_finmind = boom; F.main(); assert max(F.load()) == "2026-12-24" and not calls       # FinMind 掛了 → 一樣有
    F.save(base); F.fetch_openapi = boom; F.main(); assert max(F.load()) == "2026-12-23" and calls and len(json.load(open(F.JSON_P))["errors"]) == 3
    F.save(base); calls.clear(); F.fetch_finmind = lambda s: {"2026-12-24": o["2026-12-24"]}; F.main(); assert max(F.load()) == "2026-12-24" and not calls
print("test_foreign OK")
