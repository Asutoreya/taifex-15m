"""tools/fair.py 假資料測試：未來 12 個月 EPS 加權、本益比、區間、市場隱含反映比例。"""
import os, sys
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import fair as F  # noqa: E402

eps = {"2026": {"low": 2000, "mid": 2000, "high": 2000}, "2027": {"low": 2400, "mid": 2500, "high": 2600}}
assert F.fwd_eps(eps, date(2026, 12, 31)) == 2500
assert abs(F.fwd_eps(eps, date(2026, 7, 2)) - 2250) < 3
assert F.fwd_eps({"2027": eps["2027"]}, date(2027, 6, 1)) == 2500        # 沒有明年 → 用今年
assert abs(F.pe(2.69, 0.5) - 17.06) < 1e-9 and abs(F.pe(4.88, 0) - 17.06) < 1e-9
assert abs(F.pe(4.88, 1.0) - 12.42) < 0.01 and abs(F.pe(4.88, 0.5) - 14.37) < 0.01   # 和研究的 12.4／14.4 倍一致
inp = {"eps": eps, "basePE": 17.06, "baseY": 2.69, "updated": "2026-12-15"}
o = F.compute(inp, 36000, "2026-12-31", 4.88, "2026-12-30", 4.60)
assert o["mid"] == round(F.pe(4.88, 0.5) * 2500) and o["low"] < o["mid"] < o["high"], o
assert o["table"][1][1] == o["mid"] and o["table"][0][1] == o["low"] and o["table"][2][1] == o["high"]
assert abs(o["impliedPE"] - 14.4) < 0.01 and 0.4 < o["impliedP"] < 0.6, o           # 36000/2500＝14.4 倍 ≈ 反映一半
assert -11 < o["sens1pt"] < -5 and o["y10Chg20"] == 0.28, o
assert "合理區間" in o["text"], o["text"]
o = F.compute(inp, 50000, "2026-12-31", 4.88, "2026-12-30")
assert "偏貴" in o["text"] and o["impliedP"] < 0, o
o = F.compute(inp, 25000, "2026-12-31", 4.88, "2026-12-30")
assert "偏便宜" in o["text"] and o["impliedP"] > 1, o
print("test_fair OK")
