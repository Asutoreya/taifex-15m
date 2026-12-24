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
print("ok")
