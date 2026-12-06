"""用 data/bars 裡已知的 15 分K 反推成 mis.taifex 的 1 分K 格式，拿掉歷史後看 intraday 能不能還原。
執行：python tests/test_intraday.py"""
import sys, os
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fetch, intraday


def fake_chart(bars, ses, cdate, closed=True):
    """每根 15 分K 拆成 15 根 1 分K（第一分鐘=開、中間碰高低、最後=收），T 為分鐘結束時間"""
    ticks = []
    for b in bars:
        k = datetime.strptime(b["t"], "%Y-%m-%d %H:%M")
        vs = [b["v"] // 15] * 15
        vs[-1] += b["v"] - sum(vs)
        for i in range(15):
            st = k + timedelta(minutes=i)
            en = st + timedelta(minutes=1)
            T = en.strftime("%H%M00")
            if ses == "night" and T == "050000":
                T = "046000"  # 期交所真的會出現 046000
            o = b["o"] if i == 0 else b["c"]
            h = b["h"] if i == 5 else max(o, b["c"])
            l = b["l"] if i == 9 else min(o, b["c"])
            ticks.append([T, f"{o:.2f}", f"{h:.2f}", f"{l:.2f}", f"{b['c']:.2f}", str(vs[i])])
    if ses == "day" and closed:  # 收盤那一筆 134500 量 0、價同收盤
        last = bars[-1]["c"]
        ticks.append(["134500", f"{last:.2f}", f"{last:.2f}", f"{last:.2f}", f"{last:.2f}", "0"])
    return {"Quote": {"CDate": cdate, "CLastPrice": str(bars[-1]["c"])}, "Field": list("TOHLCV"), "Ticks": ticks,
            "Info": {"Status": "4"}}


def run():
    allb = fetch.load_all_15m()
    night = [b for b in allb if b["s"] == "night" and "2026-12-04 15:00" <= b["t"] <= "2026-12-05 04:45"]
    day = [b for b in allb if b["s"] == "day" and b["t"].startswith("2026-12-04")]
    assert len(night) == 56 and len(day) == 20, (len(night), len(day))
    ok = True
    # 1) 夜盤：轉換正確
    nb, cd = intraday.chart_to_15m(fake_chart(night, "night", "20261204"), "night")
    got = [(k.strftime("%Y-%m-%d %H:%M"), o, h, l, c, round(v)) for k, o, h, l, c, v in nb]
    exp = [(b["t"], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in night]
    if got != exp:
        ok = False; print("夜盤不符", [x for x in zip(got, exp) if x[0] != x[1]][:3])
    db, _ = intraday.chart_to_15m(fake_chart(day, "day", "20261204"), "day")
    got = [(k.strftime("%Y-%m-%d %H:%M"), o, h, l, c, round(v)) for k, o, h, l, c, v in db]
    exp = [(b["t"], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in day]
    if got != exp:
        ok = False; print("日盤不符", [x for x in zip(got, exp) if x[0] != x[1]][:3])
    # 2) 拿掉 12/4 日盤之後的歷史，盤中補回；最後一根未走完
    hist = [b for b in allb if b["t"] < "2026-12-04 08:45"]
    half = day[:7]  # 08:45 ~ 10:15，假設現在 10:20
    part = dict(half[-1])
    s_day = {"sym": "TXFL6-F", "contract": "202612", "cdate": "20261204", "ses": "day", "last": part["c"], "status": "1",
             "bars": intraday.chart_to_15m(fake_chart(half, "day", "20261204", closed=False), "day")[0]}
    old_night = [b for b in allb if b["s"] == "night" and "2026-12-03 15:00" <= b["t"] <= "2026-12-04 04:45"]
    s_night = {"sym": "TXFL6-M", "contract": "202612", "cdate": "20261203", "ses": "night", "last": 0, "status": "4",
               "bars": intraday.chart_to_15m(fake_chart(old_night, "night", "20261203"), "night")[0]}
    snap = intraday.build(hist, [s_night, s_day], datetime(2026, 12, 4, 10, 20))
    i = snap["intraday"]
    print("盤中補K", i)
    print("last", snap["last"]["time"], snap["last"]["c"], "session", snap["session"], "trend1h", snap["trend1h"])
    if i["barsAdded"] != 7 or not i["lastBarPartial"] or snap["last"]["time"] != "2026-12-04 10:15":
        ok = False; print("合併結果不對")
    # 均線要和完整歷史算出來的一樣
    full = fetch.add_ma([dict(b) for b in allb if b["t"] <= "2026-12-04 10:15"])
    if abs(full[-1]["ma20"] - snap["ma"]["ma20"]["value"]) > 0.1:
        ok = False; print("ma20 不符", full[-1]["ma20"], snap["ma"]["ma20"])
    # 3) 走完之後不是 partial
    snap2 = intraday.build(hist, [s_night, s_day], datetime(2026, 12, 4, 10, 31))
    if snap2["intraday"]["lastBarPartial"]:
        ok = False; print("10:31 應該已走完")
    # 4) 收盤後：歷史已有全部，不補任何K
    snap3 = intraday.build(allb, [s_night, s_day], datetime(2026, 12, 6, 22, 0))
    if snap3["intraday"]["barsAdded"] != 0:
        ok = False; print("歷史已完整卻補了K", snap3["intraday"])
    print("通過" if ok else "失敗")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
