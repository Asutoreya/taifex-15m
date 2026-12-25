"""python tests/test_clock.py"""
import os, sys, json, tempfile
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import clock
D = lambda s: datetime.fromisoformat(s)
assert clock.due(D("2026-12-21T16:44"), set()) == []
assert clock.due(D("2026-12-21T16:45"), set()) == ["2026-12-21 16:45"]
assert clock.due(D("2026-12-21T16:59"), {"2026-12-21 16:45"}) == []
assert clock.due(D("2026-12-21T17:00"), set()) == ["2026-12-21 17:00"]
assert clock.due(D("2026-12-21T05:20"), set()) == []                  # 週一清晨沒有夜盤資料
assert clock.due(D("2026-12-22T05:25"), set()) == ["2026-12-22 05:20"]  # 週二
assert clock.due(D("2026-12-26T05:40"), set()) == ["2026-12-26 05:40"]  # 週六清晨
assert clock.due(D("2026-12-26T16:45"), set()) == []                  # 週六晚上不用
p = os.path.join(tempfile.mkdtemp(), "s.json")
clock.main(p, D("2026-12-21T16:46")); clock.main(p, D("2026-12-21T16:47"))
assert json.load(open(p)) == ["2026-12-21 16:45"]
assert clock.due(D("2026-12-28T09:56"), set()) == ["2026-12-28 09:56"] and clock.due(D("2026-12-26T09:56"), set()) == []   # 跳空單只有平日
assert clock.due(D("2026-12-28T10:04"), {"2026-12-28 09:56"}) == ["2026-12-28 10:03"]
assert clock.job("2026-12-28 09:56") == "gap10.yml entry" and clock.job("2026-12-28 13:37") == "gap10.yml exit" and clock.job("2026-12-28 16:45") == "update.yml"
# 夜盤單：週一～四晚上，夏令 21:57、22:03，冬令 22:57、23:03；隔天（週二～五）08:33、08:38 提醒平倉
assert clock.night_in(D("2026-12-28T20:00")) == ["22:57", "23:03"] and clock.night_in(D("2027-07-01T20:00")) == ["21:57", "22:03"]
assert clock.due(D("2026-12-28T22:58"), set()) == ["2026-12-28 22:57"] and clock.due(D("2026-12-28T23:04"), {"2026-12-28 22:57"}) == ["2026-12-28 23:03"]
assert clock.due(D("2026-12-28T21:58"), set()) == [] and clock.due(D("2027-01-08T22:58"), set()) == []          # 冬令 21:57 不用；週五晚上不用
assert clock.due(D("2026-12-29T08:33"), set()) == ["2026-12-29 08:33"] and clock.due(D("2026-12-28T08:33"), set()) == [] and clock.due(D("2027-01-09T08:33"), set()) == []
assert clock.job("2026-12-28 22:57") == clock.job("2027-07-01 21:57") == "night.yml entry" and clock.job("2026-12-29 08:33") == "night.yml morning" and clock.job("2026-12-28 21:00") == "update.yml"
assert clock.due(D("2026-12-28T13:51"), {"2026-12-28 13:37", "2026-12-28 13:40"}) == ["2026-12-28 13:50"] and clock.job("2026-12-28 13:50") == "bars.yml" and clock.due(D("2026-12-26T13:50"), set()) == []
print("ok")
