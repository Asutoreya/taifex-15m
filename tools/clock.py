"""準時觸發每日更新、空手時的早盤跳空單和夜盤單的檢查（.github/workflows/clock.yml 用）。

GitHub 的 cron 排程常常延遲好幾個小時，甚至整個沒跑：
12/17、12/18 晚上 16:50 的排程都到 23:20 左右才開始，12/21 16:50、17:15 到 17:20 都還沒啟動，
頁面就一直停在前一天的資料。所以改成讓一個一直在跑的 job 自己看台北時間，到點就觸發 update.yml。

用法：python tools/clock.py STATE_FILE
到點時每個時段印一行「日期 時間 workflow [mode]」（例如「2026-12-21 16:45 update.yml」、「2026-12-28 09:56 gap10.yml entry」），
並記進 STATE_FILE，同一天同一時段只觸發一次；沒到點就什麼都不印。
update.yml、gap10.yml、night.yml 重跑都不會重複推播，所以多觸發幾次沒關係；休市日 gap10.py、night.py 自己會跳過。
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktdays  # noqa: E402  美股開盤的台北時間（夏令 21:30、冬令 22:30）

TPE = timezone(timedelta(hours=8))
# 週一～週五：期交所日盤資料約 16:40 公布（外資部位約 15:00）。晚的時段是備援。
EVE = ["16:45", "17:00", "17:15", "17:30", "18:00", "19:30", "21:00"]
# 週二～週六清晨：夜盤資料約 05:15 公布；美股收盤（台北 05:00，夏天 04:00）也在這時候進來。
MORN = ["05:20", "05:40", "06:00"]
# 空手日的早盤跳空單（tools/gap10.py，2026/12/28 起）：09:56 先開好機器、等到 10:00 判斷；13:37 平倉提醒（結算日 13:29 就收，所以 13:22 也看一次）。
# 10:03、13:40 是備援：前一次成功的話什麼都不做。
GAP = {"09:56": "entry", "10:03": "entry", "13:22": "exit", "13:37": "exit", "13:40": "exit"}
# 空手時的夜盤單（tools/night.py，2026/12/28 起）：美股開盤 27 分後先開好機器、等到 30 分判斷，33 分是備援；隔天 08:33 提醒 08:45 平倉，08:38 是備援。
NIGHT_M = [27, 33]
NIGHT_OUT = ["08:33", "08:38"]
# 日盤收盤後先存當天的K線（tools/txalt.py，期交所網站擋住時的備援；15:00 夜盤一開就拿不到了）。14:10 是備援。
BARS = ["13:50", "14:10"]
WIN = 15   # 到點後 15 分鐘內都算（job 接力的空檔、sleep 誤差）


def night_in(now):
    """今晚檢查夜盤單的時間：夏令 21:57、22:03；冬令 22:57、23:03。"""
    h, mi = map(int, mktdays.us_open_tpe(f"{now:%Y-%m-%d}").split(":"))
    return [f"{(h * 60 + mi + k) // 60:02d}:{(h * 60 + mi + k) % 60:02d}" for k in NIGHT_M]


def due(now, done):
    wd, m = now.weekday(), now.hour * 60 + now.minute
    slots = (EVE + list(GAP) + BARS if wd < 5 else []) + (MORN if 1 <= wd <= 5 else [])
    slots += (night_in(now) if wd < 4 else []) + (NIGHT_OUT if 1 <= wd <= 4 else [])      # 週五晚上不做，所以週六早上也不用提醒
    out = []
    for s in slots:
        h, mi = map(int, s.split(":"))
        k = f"{now:%Y-%m-%d} {s}"
        if h * 60 + mi <= m < h * 60 + mi + WIN and k not in done:
            out.append(k)
    return out


def job(k):
    """時段 → 要觸發的 workflow 和參數。"""
    t = k.split()[-1]
    if t in GAP:
        return f"gap10.yml {GAP[t]}"
    if t in BARS:
        return "bars.yml"
    if t in NIGHT_OUT:
        return "night.yml morning"
    return "night.yml entry" if t > "21:30" else "update.yml"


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
            print(k, job(k))


if __name__ == "__main__":
    main(sys.argv[1], datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else None)
