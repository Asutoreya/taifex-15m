"""tools/usmkt.py 測試（假資料、不連網）：標普 20 天報酬、費半距 200 日線、VIX 加大、只用台股日期之前的美股收盤、資料缺不套用；
以及 swing.py 套用濾網（擋掉進場、口數減半、VIX 加大 1.5 倍）。"""
import os; os.environ["SWING_SMALL"] = "0"      # 這裡測標準倍數；小帳戶加大在 test_swing.py
import csv, json, os, sys, tempfile
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import usmkt as U  # noqa: E402
import swing  # noqa  # noqa: E402


def series(n, start, f):
    d0 = date(2026, 1, 1); out = {}
    for i in range(n):
        c = f(i); out[(d0 + timedelta(days=i)).isoformat()] = [c, c, c, c]
    return out


# 標普：最後一天比 20 根前跌 8%；費半：一直 100（距 200 日線 0%）
spx = series(260, 0, lambda i: 100.0 if i < 259 else 92.0)
sox = series(260, 0, lambda i: 100.0)
last = max(spx)
nxt = (date.fromisoformat(last) + timedelta(days=1)).isoformat()
f = U.risk_filter(spx, sox, nxt)
assert f["skip"] and f["size"] == 0 and abs(f["spx20"] + 0.08) < 1e-9 and f["usDate"] == last, f
# 同一天（台股日期 = 美股日期）不能用當天美股收盤 → 用前一天，還沒跌
f = U.risk_filter(spx, sox, last)
assert not f["skip"] and f["half"] and f["size"] == 0.5 and f["spx20"] == 0, f      # 費半距 200 日線 0% < +10% → 減半
# 費半強（距 200 日線 > +10%）→ 正常口數
sox2 = series(260, 0, lambda i: 100.0 if i < 255 else 120.0)
f = U.risk_filter(spx, sox2, last)
assert not f["skip"] and not f["half"] and f["size"] == 1.0 and f["soxGap"] > 0.1, f
# 資料缺／太舊 → 不套用
f = U.risk_filter({}, {}, nxt)
assert f["size"] == 1.0 and "資料缺" in f["text"], f
f = U.risk_filter(spx, sox, (date.fromisoformat(last) + timedelta(days=30)).isoformat())
assert f["size"] == 1.0 and f["spx20"] is None, f
# VIX：標普沒擋時 VIX ≥ 25 → 不減半、×1.5；VIX 用台股日期之前的收盤；標普不進場優先；VIX 缺／太舊 → 照舊
vix_hi = series(260, 0, lambda i: 30.0)
vix_lo = series(260, 0, lambda i: 18.0 if i < 259 else 40.0)     # 只有最後一天（= last）高
f = U.risk_filter(spx, sox, last, vix_hi)
assert f["boost"] and not f["half"] and f["size"] == U.VIX_MULT == 1.5 and f["vix"] == 30.0 and "×1.5" in f["text"], f
f = U.risk_filter(spx, sox, last, vix_lo)                          # 當天的 40 還不能用 → 18 → 回到費半減半
assert not f["boost"] and f["half"] and f["size"] == 0.5 and f["vix"] == 18.0 and "VIX 18.0" in f["text"], f
f = U.risk_filter(spx, sox, nxt, vix_hi)                           # 標普跌 8% → 不進場（VIX 高也一樣）
assert f["skip"] and f["size"] == 0 and not f["boost"], f
f = U.risk_filter(spx, sox, last, {})                             # VIX 缺 → 照費半減半
assert f["half"] and f["size"] == 0.5 and "VIX 資料缺" in f["text"], f
f = U.risk_filter(spx, sox, (date.fromisoformat(last) + timedelta(days=30)).isoformat(), vix_hi)
assert not f["boost"] and f["vix"] is None and f["size"] == 1.0, f
f = U.risk_filter(spx, sox, last, series(260, 0, lambda i: 25.0))  # 剛好 25 算
assert f["boost"], f
f = U.risk_filter(spx, sox, last, vix_hi, True)                     # 台指在季線上 → 加大
assert f["boost"] and f["size"] == 1.5 and "季線上" in f["text"] and f["twAbove"] is True, f
f = U.risk_filter(spx, sox, last, vix_hi, False)                    # 台指在季線下 → 不加大，回到費半減半
assert not f["boost"] and f["half"] and f["size"] == 0.5 and "季線下，不加大" in f["text"], f
f = U.risk_filter(spx, sox2, last, vix_hi, False)                   # 季線下、費半強 → 正常口數
assert not f["boost"] and not f["half"] and f["size"] == 1.0, f
f = U.risk_filter(spx, sox2, last, vix_hi, True, True)              # 200 日線下：VIX 高也不加大、費半強也只半倉
assert f["half"] and not f["boost"] and f["size"] == 0.5 and f["below200"] and "200 日線下 → 最多半倉" in f["text"] and "200 日線下，不加大" in f["text"], f
f = U.risk_filter(spx, sox, nxt, vix_hi, True, True)                # 標普擋住優先
assert f["skip"] and f["size"] == 0, f
f = U.risk_filter(spx, sox2, last, vix_lo, True, False)             # 200 日線上 → 照舊
assert f["size"] == 1.0 and not f["half"], f
# 讀寫檔（offline 不連網）
tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, "spx_1d.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["time", "open", "high", "low", "close"])
    for d, v in spx.items():
        w.writerow([d] + v)
rows = U.update(tmp, "^GSPC", "spx_1d.csv", offline=True)
assert rows == spx and U.load(tmp)[0] == spx

# 還沒收盤的那天不存（排程延遲到盤中才跑）
from datetime import datetime as DT, timezone as TZ
u = lambda *k: DT(*k, tzinfo=TZ.utc)
assert not U.is_closed("2026-12-22", "US", u(2026, 12, 22, 18, 9)) and not U.is_closed("2026-12-22", "US", u(2026, 12, 22, 21, 10))   # 台北 02:09、05:10
assert U.is_closed("2026-12-22", "US", u(2026, 12, 22, 21, 20)) and U.is_closed("2026-07-01", "US", u(2026, 7, 1, 20, 20))              # 冬令 05:20、夏令 04:20
assert not U.is_closed("2026-07-01", "US", u(2026, 7, 1, 19, 50))
assert not U.is_closed("2026-12-23", "TW", u(2026, 12, 23, 2, 28)) and U.is_closed("2026-12-23", "TW", u(2026, 12, 23, 6, 0))           # 台北 10:28、14:00
keep_now = U.now_utc
last_d = max(spx)
U.now_utc = lambda: DT.fromisoformat(last_d + "T18:00:00+00:00")            # 最後一天美股還在盤中 → 那根不能留（檔案裡已經有的也清掉）
rows = U.update(tmp, "^GSPC", "spx_1d.csv", offline=True)
assert last_d not in rows and last_d not in U.load(tmp)[0] and len(rows) == len(spx) - 1
U.now_utc = keep_now
# 下一個訊號日：平常＝下一個平日；台股休市、美股照開 → 跟著最新的美股走
assert U.next_signal_day("2026-12-22", {"2026-12-22": 1}) == "2026-12-23"
assert U.next_signal_day("2026-12-24", {"2026-12-24": 1}) == "2026-12-28"
assert U.next_signal_day("2026-12-31", {"2027-01-05": 1}, {}) == "2027-01-06"

# swing.py：外資 z ≥ 1.5 的那天，標普急跌 → 不進場；費半弱 → 口數減半
HDR = ["time", "open", "high", "low", "close", "volume", "contract", "session"]


def day(i):
    return (date(2026, 11, 1) + timedelta(days=i)).isoformat()


def run(tmp, n, zs):
    with open(os.path.join(tmp, "tx_15m.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(HDR)
        for i in range(n):
            c = 10000 + i * 10
            w.writerow([f"{day(i)} 08:45", c, c + 100, c - 100, c, 1, 1, "day"])
    hist = [{"date": d, "z": z} for d, z in zs.items()]
    json.dump({"date": day(n - 1), "z": zs.get(day(n - 1)), "history": hist, "text": "t"}, open(os.path.join(tmp, "foreign.json"), "w"))
    return swing.run(tmp)


def write(tmp, name, rows):
    with open(os.path.join(tmp, name), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["time", "open", "high", "low", "close"])
        for d, v in sorted(rows.items()):
            w.writerow([d] + v)


def us(n, f):   # 美股日期：台股日期的前一天
    d0 = date.fromisoformat(day(30)) - timedelta(days=n)
    return {(d0 + timedelta(days=i)).isoformat(): [f(i)] * 4 for i in range(n)}


for case, spxf, soxf, want, vixf in (("skip", lambda i: 100.0 if i < 299 else 90.0, lambda i: 100.0, "skip", None),
                                     ("skip+vix", lambda i: 100.0 if i < 299 else 90.0, lambda i: 100.0, "skip", lambda i: 35.0),
                                     ("half", lambda i: 100.0, lambda i: 100.0, 0.5, None),
                                     ("half+lowvix", lambda i: 100.0, lambda i: 100.0, 0.5, lambda i: 20.0),
                                     ("boost", lambda i: 100.0, lambda i: 100.0, 1.5, lambda i: 30.0),
                                     ("boost-below", lambda i: 100.0, lambda i: 100.0, 0.5, lambda i: 30.0),
                                     ("below200", lambda i: 100.0, lambda i: 100.0 if i < 299 else 130.0, 0.5, lambda i: 30.0),
                                     ("full", lambda i: 100.0, lambda i: 100.0 if i < 299 else 130.0, 1.0, None)):
    tmp = tempfile.mkdtemp()
    write(tmp, "spx_1d.csv", us(300, spxf)); write(tmp, "sox_1d.csv", us(300, soxf))
    if vixf:
        write(tmp, "vix_1d.csv", us(300, vixf))
    # 台指日K補長（季線）：前 80 天收盤 9,000（之後在季線上）；boost-below 用 30,000（在季線下）
    lvl = 30000.0 if case in ("boost-below", "below200") else 9000.0
    nd = 250 if case == "below200" else 80      # below200：夠 200 天、季線和 200 日線都在台指上面
    with open(os.path.join(tmp, "tx_1d.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["time", "open", "high", "low", "close"])
        for i in range(nd, 0, -1):
            w.writerow([(date.fromisoformat(day(0)) - timedelta(days=i)).isoformat(), lvl, lvl, lvl, lvl])
    run(tmp, 30, {})                       # 第一次：建立狀態
    o = run(tmp, 31, {day(30): 1.8})       # 第 31 天外資 z 1.8
    if want == "skip":
        assert o["status"] == "skip" and o["pending"] is None and "不進場" in o["message"], o
    else:
        assert o["status"] == "enter" and o["pending"]["size"] == want and o["sizing"]["size"] == want, o
        if case == "below200":
            assert "200 日線下" in o["message"], o["message"]
        if want == 0.5:
            assert "減半" in o["message"] and o["sizing"]["microAdj"] <= o["sizing"]["micro"] and abs(o["sizing"]["target"] * 2 - o["sizing"]["levCap"]) < 0.02, o["message"]
        if want == 1.5:
            assert "加大" in o["title"] and "VIX" in o["message"] and abs(o["sizing"]["target"] - min(1.5 * o["sizing"]["levCap"], swing.MAX_LEV)) < 0.02, o["message"]
        o = run(tmp, 32, {day(30): 1.8})
        assert o["pos"]["size"] == want, o["pos"]
        if want == 1.5:   # 目標槓桿 ×1.5，總槓桿最多 3 倍（2026/12/20 起）；1R 仍是「全倉停損一次」→ 損益是 (3÷全倉槓桿) 倍 R
            k = min(1.5, swing.MAX_LEV / o["pos"]["lev"])
            assert abs(swing.target_lev(o["pos"]) - k * o["pos"]["lev"]) < 1e-9 and "加大" in o["message"], o["message"]
            p = o["pos"]; px = p["entry"] - 2 * p["atr0"]
            assert abs(swing.weighted_R(p, px) + k) < 0.02, swing.weighted_R(p, px)
print("test_usmkt OK")
