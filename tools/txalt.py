"""台指期的備援行情：期交所網站擋住自動抓取時用（2026/12/25 早上起 www.taifex.com.tw、mis.taifex.com.tw 都要求真人驗證，GitHub 抓不到；不去繞過它）。

- 1 分K：鉅亨網 TWF:TXF:FUTURES（近月連續）。只有「現在這個交易日」的夜盤＋日盤，15:00 夜盤一開就換成下一個交易日，
  所以日盤要在 13:45～15:00 之間存（bars.yml，clock.yml 在 13:50、14:10 觸發）。2026/12/24 夜盤 56 根 15 分K 和期交所每筆成交合成的比：
  只有第一根的開盤、最後一根的收盤差 10 點（開收盤集合競價），其他完全一樣。
- 官方的開高低收：期交所開放資料 API（openapi.taifex.com.tw，給程式用的，只有最新一天）和 FinMind TaiwanFuturesDaily（有歷史，夜盤也有）。
  拿來校正頭尾兩根；1 分K 沒抓到、或合約不同（結算日）時，就用它做兩根K棒代替，日K（停損、ATR 用的）仍然是對的。
用法：
  python tools/txalt.py save      把已經收盤的盤別存進 data/bars/<交易日>.csv（期交所的檔案已經有就不動）
  fetch.py 每次都會呼叫 fill()；gap10.py、night.py 在行情資訊網抓不到時用 live()
期交所恢復以後，備援存的那幾天（state.json 的 alt）會自動用官方的每筆成交重抓蓋掉。測試：python tests/test_txalt.py
"""
import csv
import json
import os
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktdays  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
CNYES = "https://ws.api.cnyes.com/ws/api/v1/charting/history?resolution=1&symbol=TWF:TXF:FUTURES&from={}&to={}"
OPENAPI = "https://openapi.taifex.com.tw/v1/DailyMarketReportFut"
FINMIND = "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesDaily&data_id=TX&start_date={}"
TOL = 0.0015           # 1 分K 和官方開高低收差多少以內算同一個合約


def _json(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read())


def now_tpe():
    return datetime.now(TPE).replace(tzinfo=None)


# ---------- 合約 ----------
def settle_of(y, m):
    """y 年 m 月的結算日（第三個週三，休市就順延）。"""
    x = date(y, m, 1)
    x += timedelta(days=(2 - x.weekday()) % 7 + 14)
    while not mktdays.is_open(x.isoformat()):
        x += timedelta(days=1)
    return x.isoformat()


def near(td, ses):
    """交易日 td 的近月合約（和 fetch.py 照成交量挑的一樣：結算日的日盤已經換到下個月）。"""
    y, m = int(td[:4]), int(td[5:7])
    s = settle_of(y, m)
    if td > s or (td == s and ses == "day"):
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y}{m:02d}"


# ---------- 1 分K ----------
def cnyes(get=_json):
    """現在這個交易日的 1 分K：{"td": 交易日, "night"／"day": {"start", "end", "bars": [(開始時間, 開, 高, 低, 收, 量)]}}。"""
    n = int(time.time())
    d = get(CNYES.format(n, n - 5 * 86400)).get("data") or {}
    t = [datetime.fromtimestamp(x, TPE).replace(tzinfo=None) for x in d.get("t") or []]
    rows = sorted((t[i], *(float(d[k][i]) for k in "ohlcv")) for i in range(len(t)) if all(d[k][i] is not None for k in "ohlc"))
    out = {"td": None}
    for a, b in d.get("session") or []:
        a, b = (datetime.fromtimestamp(x, TPE).replace(tzinfo=None) for x in (a, b))
        k = "night" if a.hour >= 14 else "day"
        out[k] = {"start": a, "end": b, "bars": [r for r in rows if a <= r[0] < b]}
        if k == "day":
            out["td"] = a.strftime("%Y-%m-%d")
    if not out["td"] and out.get("night"):
        out["td"] = mktdays.next_day(out["night"]["start"].strftime("%Y-%m-%d"))
    return out


def to_15m(bars):
    """1 分K → [[時間 'YYYY-MM-DD HH:MM', 開, 高, 低, 收, 量]]。"""
    out = {}
    for t, o, h, l, c, v in bars:
        k = t.replace(minute=t.minute // 15 * 15, second=0).strftime("%Y-%m-%d %H:%M")
        q = out.get(k)
        if q is None:
            out[k] = [k, o, h, l, c, v]
        else:
            q[2], q[3], q[4], q[5] = max(q[2], h), min(q[3], l), c, q[5] + v
    return [out[k] for k in sorted(out)]


# ---------- 官方的開高低收 ----------
def official(start, get=_json):
    """{交易日: {"day"／"night": {"contract", "ohlc": (開, 高, 低, 收), "vol"}}}：每個盤別取成交量最大的月份。"""
    rows = []

    def add(d, ses, month, vals, vol):
        try:                            # 遠月常常沒成交（"-"）：跳過
            q = [float(x) for x in vals]
            if min(q) > 0:
                rows.append((d, ses, month, q, float(vol or 0)))
        except (TypeError, ValueError):
            pass
    try:
        for r in get(OPENAPI):
            if r.get("Contract") == "TX":
                d = r["Date"]
                add(f"{d[:4]}-{d[4:6]}-{d[6:8]}", "night" if r.get("TradingSession") == "盤後" else "day", r["ContractMonth(Week)"].strip(), [r[k] for k in ("Open", "High", "Low", "Last")], r.get("Volume"))
    except Exception as e:  # noqa
        print("期交所開放資料讀不到", repr(e)[:120])
    try:
        for r in get(FINMIND.format(start)).get("data") or []:
            add(r["date"], "night" if r["trading_session"] == "after_market" else "day", str(r["contract_date"]), [r[k] for k in ("open", "max", "min", "close")], r.get("volume"))
    except Exception as e:  # noqa
        print("FinMind 期貨日K讀不到", repr(e)[:120])
    out = {}
    for d, s, m, q, v in rows:
        if d >= start and len(m) == 6 and m.isdigit() and v > (out.get(d, {}).get(s) or {"vol": 0})["vol"]:
            out.setdefault(d, {})[s] = {"contract": m, "ohlc": tuple(q), "vol": v}
    return out


def same(bars, q):
    """15 分K 的開高低收和官方對不對得上。"""
    a = (bars[0][1], max(b[2] for b in bars), min(b[3] for b in bars), bars[-1][4])
    return all(abs(x - y) <= TOL * y for x, y in zip(a, q))


def patch(bars, q):
    """把 15 分K 的整段開高低收改成官方的（頭尾集合競價那幾點）。"""
    o, h, l, c = q
    B = [list(b) for b in bars]
    for b in B:
        b[2], b[3] = min(b[2], h), max(b[3], l)
    B[0][1], B[-1][4] = o, c
    for b in B:
        b[2], b[3] = max(b[1], b[2], b[4]), min(b[1], b[3], b[4])
    max(B, key=lambda b: b[2])[2] = h
    min(B, key=lambda b: b[3])[3] = l
    return B


def two(td, ses, q):
    """只有官方開高低收時：頭尾兩根K棒，日K和夜盤收盤價是對的，中間的走勢沒有。"""
    o, h, l, c = q
    if ses == "day":
        a, b = f"{td} 08:45", f"{td} 13:30"
    else:
        x = date.fromisoformat(td) - timedelta(days=1)
        while not mktdays.is_open(x.isoformat()):
            x -= timedelta(days=1)
        a, b = f"{x} 15:00", f"{x + timedelta(days=1)} 04:45"
    return [[a, o, h, l, c, 0], [b, c, c, c, c, 0]]


# ---------- 存檔 ----------
HEAD = ["time", "open", "high", "low", "close", "volume", "contract", "session"]


def read_day(bars_dir, td):
    p = os.path.join(bars_dir, td + ".csv")
    out = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            out.setdefault(r["session"], []).append(([r["time"]] + [float(r[k]) for k in ("open", "high", "low", "close", "volume")], r["contract"]))
    return out


def write_day(bars_dir, td, S):
    """S＝{盤別: ([15 分K], 合約)}。"""
    os.makedirs(bars_dir, exist_ok=True)
    with open(os.path.join(bars_dir, td + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(HEAD)
        for ses in ("night", "day"):
            if ses in S:
                for b in S[ses][0]:
                    w.writerow([b[0], *b[1:5], int(b[5]), S[ses][1], ses])


def fname(td):
    return f"Daily_{td.replace('-', '_')}.zip"


def fill(bars_dir, done, now=None, get=_json, cur=None):
    """補上期交所還沒有、但已經收盤的盤別（最近 3 個交易日＋下一個交易日的夜盤）。done＝state.json 的 done，補的那天標 alt。回傳補了什麼。"""
    t = now or now_tpe()
    today = t.strftime("%Y-%m-%d")
    days, x = [], date.fromisoformat(today)
    while len(days) < 3:
        if mktdays.is_open(x.isoformat()):
            days.append(x.isoformat())
        x -= timedelta(days=1)
    days = sorted(days + [mktdays.next_day(today)])
    want = []
    for td in days:
        prev = date.fromisoformat(td) - timedelta(days=1)
        while not mktdays.is_open(prev.isoformat()):
            prev -= timedelta(days=1)
        for ses, end in (("night", datetime(prev.year, prev.month, prev.day, 5) + timedelta(days=1)), ("day", datetime.fromisoformat(td + "T13:45"))):
            st = done.get(fname(td)) or {}
            if t >= end and (st.get("alt") or ses not in st.get("sessions", [])):      # 收盤了、而且期交所的檔案還沒有這一段
                want.append((td, ses))
    if not want:
        return []
    if cur is None:
        try:
            cur = cnyes(get)
        except Exception as e:  # noqa
            print("鉅亨網 1 分K讀不到", repr(e)[:150]); cur = {"td": None}
    off, log = official(days[0], get), []
    for td in days:
        S = {k: ([b for b, _ in v], v[0][1]) for k, v in read_day(bars_dir, td).items()}
        chg = False
        for ses in ("night", "day"):
            if (td, ses) not in want:
                continue
            q = (off.get(td) or {}).get(ses)
            c = cur.get(ses) if cur.get("td") == td else None
            if ses in S and len(S[ses][0]) > 2:            # 已經存過整段的（期交所或之前的備援），只校正頭尾
                B = S[ses][0]
            else:
                B = to_15m(c["bars"]) if c and c["bars"] and t >= c["end"] else S[ses][0] if ses in S else None
            src = "1 分K"
            if q:
                if B and same(B, q["ohlc"]):
                    B = patch(B, q["ohlc"])
                else:
                    B, src = two(td, ses, q["ohlc"]), "只有開高低收"
            if not B:
                continue
            new = (B, q["contract"] if q else near(td, ses))
            if ses not in S or [list(map(float, b[1:5])) for b in S[ses][0]] != [list(map(float, b[1:5])) for b in B]:
                chg = True
                log.append(f"{td} {'日盤' if ses == 'day' else '夜盤'} {len(B)} 根（{src}{'' if q else '，還沒有官方價可校正'}）")
            S[ses] = new
        if chg:
            write_day(bars_dir, td, S)
            done[fname(td)] = {"bars": sum(len(v[0]) for v in S.values()), "alt": True, "sessions": sorted(S), "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    return log


# ---------- 盤中 ----------
def live(ses, get=_json):
    """盤中行情（格式同 gap10.parse）：{sym, contract, cdate（這個盤別開始那天）, ticks: [(那一分鐘結束 'HH:MM', 開, 高, 低, 收)]}。"""
    c = cnyes(get)
    s = c.get(ses)
    if not s or not s["bars"]:
        raise RuntimeError("鉅亨網沒有這個盤別的 1 分K")
    if ses == "day" and settle_of(int(c["td"][:4]), int(c["td"][5:7])) == c["td"]:
        raise RuntimeError("今天結算，備援行情的合約不確定")
    return {"sym": "鉅亨網 TXF", "contract": near(c["td"], ses), "cdate": s["start"].strftime("%Y-%m-%d"),
            "ticks": [((b[0] + timedelta(minutes=1)).strftime("%H:%M"), *b[1:5]) for b in s["bars"]]}


def night_15m(get=_json):
    """最近一段夜盤的 15 分K（格式同 intraday.get_session 的一部分）：給早盤跳空單找 05:00 收盤價。"""
    c = cnyes(get)
    B = to_15m(c["night"]["bars"]) if c.get("night") else []
    return {"contract": near(c["td"], "night"), "bars": [(datetime.strptime(b[0], "%Y-%m-%d %H:%M"), *b[1:]) for b in B]} if B else None


def main(data):
    p = os.path.join(data, "state.json")
    state = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"done": {}}
    log = fill(os.path.join(data, "bars"), state["done"])
    if log:
        json.dump(state, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("::notice title=備援行情::" + ("；".join(log) or "沒有要補的"))


if __name__ == "__main__":
    main(os.path.join(ROOT, "data"))
