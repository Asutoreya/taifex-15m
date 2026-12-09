"""盤中連續更新的開關：印出 run（在交易時段內，執行一次）、wait（快開盤了，等）、stop（收工）。
交易時段（台北）：週一到週五日盤 08:45–13:50；夜盤 15:00–翌日 05:05（週六清晨也算）。前後各留幾分鐘。
GitHub 排程常延遲或提早，所以離開盤 WAIT_MIN 分鐘內都回 wait（等開盤），不要直接收工。
（12/9 那輪 02:35 的排程被延到 07:48 才開始，舊版只等 20 分鐘，直接收工，日盤整段沒更新。）"""
import sys
from datetime import datetime, timedelta, timezone

TPE = timezone(timedelta(hours=8))
WAIT_MIN = 90


def in_window(t):
    wd, m = t.weekday(), t.hour * 60 + t.minute
    if wd < 5 and 8 * 60 + 44 <= m <= 13 * 60 + 52:
        return True
    if wd < 5 and m >= 14 * 60 + 59:
        return True
    if 1 <= wd <= 5 and m <= 5 * 60 + 7:
        return True
    return False


def gate(now):
    if in_window(now):
        return "run"
    for k in range(1, WAIT_MIN + 1):
        if in_window(now + timedelta(minutes=k)):
            return "wait"
    return "stop"


if __name__ == "__main__":
    now = datetime.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(TPE).replace(tzinfo=None)
    print(gate(now))
