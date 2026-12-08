"""測試 tools/tech_brief.py 的固定計算：選檔、ATR14、未走完K排除、asOf、延遲檢查、部位 R 倍數。
執行：python tests/test_tech_brief.py"""
import os, sys
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import tech_brief as tb


def bars(n, start=40000.0, step=10.0, rng=30.0, partial_last=False):
    out = []
    for i in range(n):
        c = start + i * step
        b = {"t": f"2026-12-08 {8 + (45 + 15 * i) // 60 % 24:02d}:{(45 + 15 * i) % 60:02d}", "o": c - 5, "h": c + rng / 2, "l": c - rng / 2, "c": c, "v": 100,
             **{f"ma{p}": c - p for p in tb.MAS}}
        out.append(b)
    if partial_last:
        out[-1].update({"h": out[-1]["c"] + 500, "l": out[-1]["c"] - 500, "partial": True})
    return out


def snap(b, t=None, partial=False, intraday=False):
    k = b[-1]
    s = {"last": {"time": t or k["t"], "session": "日盤", "o": k["o"], "h": k["h"], "l": k["l"], "c": k["c"], "v": k["v"]},
         "ma": {f"ma{p}": {"value": k[f"ma{p}"], "above": k["c"] > k[f"ma{p}"], "slope5": 1.0} for p in tb.MAS},
         "maOrder": "5 > 20 > 60 > 120 > 200 > 240", "trend1h": {"dir": "up", "text": "多方", "ma60_1h": 39000.0},
         "long": [{"name": "黃金交叉", "status": "成立", "barsAgo": 0, "time": b[-1]["t"], "missing": []}],
         "short": [{"name": "死亡交叉", "status": "形成中", "barsAgo": 0, "time": b[-1]["t"], "missing": ["x"]}],
         "bars15": b, "levels": {}, "session": {}, "prevSession": {}}
    if intraday:
        s["intraday"] = {"asOf": "2026-12-08 10:00", "barsAdded": 2, "lastBarPartial": partial}
    return s


def run():
    # ATR：每根 TR＝高低差 30（前收在區間內），平均 30
    b = bars(20)
    assert tb.atr14(b, False) == 30, tb.atr14(b, False)
    # 未走完K（高低差 1000）不能算進去
    bp = bars(20, partial_last=True)
    assert tb.atr14(bp, True) == 30
    assert tb.atr14(bp, False) > 30
    # 跳空：前收在區間外，TR 用 |高−前收|
    g = bars(16)
    g[-1].update({"h": g[-2]["c"] + 200, "l": g[-2]["c"] + 150})
    trs = [30] * 13 + [200]
    assert tb.atr14(g, False) == round(sum(trs) / 14)

    # 選檔：intraday 較新才用它，一樣新用 latest
    L, I = snap(bars(20), t="2026-12-08 09:45"), snap(bars(20), t="2026-12-08 10:00", intraday=True)
    assert tb.pick_tx(L, I)[1] == "intraday"
    I2 = snap(bars(20), t="2026-12-08 09:45", intraday=True)
    assert tb.pick_tx(L, I2)[1] == "latest"

    assert tb.as_of("2026-12-08 15:15") == "12/8（二）15:15"
    assert tb.as_of("2026-12-13 05:00") == "12/13（日）05:00"
    assert tb.trading_now(datetime(2026, 12, 8, 9, 0)) and tb.trading_now(datetime(2026, 12, 12, 3, 0))
    assert not tb.trading_now(datetime(2026, 12, 8, 14, 0)) and not tb.trading_now(datetime(2026, 12, 13, 10, 0))
    assert not tb.trading_now(datetime(2026, 12, 7, 3, 0))  # 週一清晨沒有夜盤

    # build：partial、BUF、entry 候選、延遲 note
    b = bars(20, partial_last=True)
    I = snap(b, t="2026-12-08 11:00", partial=True, intraday=True)
    o = tb.build(None, I, None, None, datetime.fromisoformat("2026-12-08 13:00"))
    assert o["tech"]["partial"] is True and o["tech"]["source"] == "盤中" and o["tech"]["atr"] == 30
    assert o["helper"]["BUF"] == 10  # max(10, 0.3×30=9)
    assert [x["name"] for x in o["helper"]["entryCandidates"]] == ["黃金交叉"]
    assert o["helper"]["entryCandidates"][0]["signalBar"]["c"] == b[-1]["c"]
    assert any("延遲" in x for x in o["notes"]), o["notes"]
    # 30 小時沒更新（跨週末不算）
    o = tb.build(snap(bars(20), t="2026-12-04 13:30"), None, None, None, datetime(2026, 12, 7, 8, 0))
    assert o["stale"] is False
    o = tb.build(snap(bars(20), t="2026-12-03 13:30"), None, None, None, datetime(2026, 12, 7, 8, 0))
    assert o["stale"] is True

    # 部位：做多 40000 進、初始停損 39900（1R=100），現價 b[-1].c
    L = snap(bars(20))
    close = L["last"]["c"]
    pos = [{"id": "a", "dir": "做多", "size": 1, "entryPrice": close - 150, "stopPrice": close - 150, "initStop": close - 250},
           {"id": "b", "dir": "做空", "size": 1, "entryPrice": close - 50, "stopPrice": close + 50, "initStop": close + 50}]
    p = tb.build(L, None, None, pos, datetime(2026, 12, 8, 13, 0))["helper"]["positions"]
    assert p[0]["pts"] == 150 and p[0]["R"] == 1.5 and p[0]["stopAtOrBeyondEntry"] is True and p[0]["against1h"] is False
    assert p[1]["pts"] == -50 and p[1]["R"] == -0.5 and p[1]["toStopPts"] == 50 and p[1]["toStopR"] == 0.5 and p[1]["against1h"] is True
    print("OK test_tech_brief")


if __name__ == "__main__":
    run()

# 盤勢狀態：來回震盪＝盤整；單邊走＝大段
def _bars(cs):
    return [{"t": f"b{k}", "o": c, "h": c + 5, "l": c - 5, "c": c, "ma20": 100} for k, c in enumerate(cs)]
_r = tb.regime(_bars([100 + (10 if k % 2 else -10) for k in range(30)]), False)
assert _r["state"] == "盤整" and _r["x20"] >= 3, _r
_r = tb.regime(_bars([100 + 10 * k for k in range(30)]), False)
assert _r["state"] == "大段", _r
assert tb.regime(_bars([100] * 10), False) is None
print("OK regime")

# 停利關鍵價：取離進場 ≥1R 的最近一個，沒有就 2R
_lv = {"long": [{"name": "近20根高", "value": 105}, {"name": "15分60MA", "value": 130}], "short": []}
assert tb.pick_target(_lv, "long", 100, 90)["price"] == 130          # 105 只有 0.5R，跳過
assert tb.pick_target(_lv, "short", 100, 110)["price"] == 80         # 沒有 → 2R
_b = [{"t": f"b{k}", "o": 100, "h": 100 + k, "l": 100 - k, "c": 100, "ma60": 150} for k in range(30)]
_t = tb.tp_levels(_b, False)
assert _t["long"][0]["name"] == "近20根高" and _t["long"][-1]["value"] == 150 and _t["short"][0]["name"] == "近20根低", _t
print("OK tp")
