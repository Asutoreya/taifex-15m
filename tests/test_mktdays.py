"""tools/mktdays.py：休市日、下一個交易日、推播的「明天」。"""
import os, sys
from datetime import datetime, date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import mktdays as M  # noqa: E402

assert all(date.fromisoformat(d).weekday() < 5 for d in M.TW | M.US)
assert M.next_day("2026-12-23") == "2026-12-24" and M.next_day("2026-12-24") == "2026-12-28"            # 12/25 行憲紀念日
assert M.next_day("2026-12-31") == "2027-01-04" and M.next_day("2027-02-01") == "2027-02-11"            # 元旦、春節
assert M.next_day("2026-12-24", "US") == "2026-12-28" and M.next_day("2027-01-01", "US") == "2027-01-04"
t = lambda *k: datetime(*k, tzinfo=M.TPE)
s = "台指｜明天 08:45 開盤回補空單"
assert M.fix_when(s, t(2026, 12, 23, 17, 15)) == s                                                      # 平日傍晚：明天就是明天
assert M.fix_when(s, t(2026, 12, 24, 5, 20)) == "台指｜今天 08:45 開盤回補空單"                          # 凌晨推的
assert M.fix_when(s, t(2026, 12, 24, 17, 15)) == "台指｜12/28（一） 08:45 開盤回補空單"                  # 隔天休市
assert M.fix_when(s, t(2027, 1, 8, 17, 15)) == "台指｜1/11（一） 08:45 開盤回補空單"                     # 週五
assert M.fix_when("沒有日期", t(2027, 1, 8, 17, 15)) == "沒有日期"
u = M.upcoming("2026-12-22")
assert "2026-12-25" in u["tw"] and "2026-12-25" in u["us"] and "2027-12-24" in u["tw"] and "2026-10-26" not in u["tw"]
print("test_mktdays OK")
