import sys, os
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from loop_gate import gate

C = [
    ("2026-12-09T07:48", "wait"),   # 延後啟動，等日盤
    ("2026-12-09T07:10", "stop"),   # 離開盤 >90 分
    ("2026-12-09T08:44", "run"),
    ("2026-12-09T13:52", "run"),
    ("2026-12-09T13:55", "wait"),   # 收盤後等夜盤（66 分內）
    ("2026-12-09T05:07", "run"),
    ("2026-12-09T05:10", "stop"),
    ("2026-12-12T05:00", "run"),    # 週六清晨夜盤
    ("2026-12-12T08:00", "stop"),   # 週六
    ("2026-12-14T07:30", "wait"),   # 週一開盤前
]
bad = [(t, e, gate(datetime.fromisoformat(t))) for t, e in C if gate(datetime.fromisoformat(t)) != e]
print("bad:", bad) if bad else print("ok", len(C))
sys.exit(1 if bad else 0)
