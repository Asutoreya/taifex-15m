"""準時觸發每日更新（.github/workflows/clock.yml 用）。

GitHub 的 cron 排程常常延遲好幾個小時，甚至整個沒跑：
12/17、12/18 晚上 16:50 的排程都到 23:20 左右才開始，12/21 16:50、17:15 到 17:20 都還沒啟動，
頁面就一直停在前一天的資料。所以改成讓一個一直在跑的 job 自己看台北時間，到點就觸發 update.yml。

用法：python tools/clock.py STATE_FILE
到點時每個時段印一行（例如「2026-12-21 16:45」），並記進 STATE_FILE，同一天同一時段只觸發一次；
沒到點就什麼都不印。update.yml 重跑不會重複推播，所以多觸發幾次沒關係。
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

TPE = timezone(timedelta(hours=8))
# 週一～週五：期交所日盤資料約 16:40 公布（外資部位約 15:00）。晚的時段是備援。
EVE = ["16:45", "17:00", "17:15", "17:30", "18:00", "19:30", "21:00"]
# 週二～週六清晨：夜盤資料約 05:15 公布；美股收盤（台北 05:00，夏天 04:00）也在這時候進來。
MORN = ["05:20", "05:40", "06:00"]
WIN = 15   # 到點後 15 分鐘內都算（job 接力的空檔、sleep 誤差）


def due(now, done):
    wd, m = now.weekday(), now.hour * 60 + now.minute
    slots = (EVE if wd < 5 else []) + (MORN if 1 <= wd <= 5 else [])
    out = []
    for s in slots:
        h, mi = map(int, s.split(":"))
        k = f"{now:%Y-%m-%d} {s}"
        if h * 60 + mi <= m < h * 60 + mi + WIN and k not in done:
            out.append(k)
    return out


def main(path, now=None):
    now = now or datetime.now(TPE).replace(tzinfo=None)
    try:
        done = set(json.load(open(path)))
    except Exception:
        done = set()
    hit = due(now, done)
    if hit:
        done |= set(hit)
        keep = sorted(done)[-40:]
        with open(path, "w") as f:
            json.dump(keep, f)
        for k in hit:
            print(k)


if __name__ == "__main__":
    main(sys.argv[1], datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else None)
