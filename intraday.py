"""
盤中即時技術面：用期交所行情資訊網（mis.taifex.com.tw，免註冊）的 1 分K，
補上 data/bars/ 裡還沒有的K線（當天還沒收盤、或收盤檔案尚未公布的盤別），
重算均線與型態，輸出 data/intraday.json（格式和 latest.json 相同，多一個 "intraday" 欄位）。

- 日盤 API 代號 TXF??-F、夜盤 TXF??-M；每個盤別取當下成交量最大的 TX 一般月份契約
- 1 分K 的時間是「該分鐘結束時間」（084600 = 08:45 那一分鐘）；收盤那一筆（134500、050000）併入最後一根
- 夜盤 CDate 是開盤那天（15:00 那天），過午夜的分鐘換到下一個日曆日
- 成交量是單邊，和 data/bars 一致
- 還沒走完的那根 15 分K 會標 partial；型態只用走完的K線判斷，均線位置用含最新價的K線
"""
import json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

import fetch
import analyze

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "intraday.json")
MIS = "https://mis.taifex.com.tw/futures/api/"
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept": "application/json, text/plain, */*", "Content-Type": "application/json",
      "Origin": "https://mis.taifex.com.tw",
      "Referer": "https://mis.taifex.com.tw/futures/RegularSession/EquityIndices/FuturesDomestic/"}


def post(api, body, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(MIS + api, data=json.dumps(body).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read())
            if str(j.get("RtCode")) != "0":
                raise RuntimeError(f"{api} RtCode={j.get('RtCode')} {j.get('RtMsg')}")
            return j["RtData"]
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 403:          # 網站要求真人驗證：重試沒有用，馬上換備援（tools/txalt.py）
                break
            time.sleep(3 * (i + 1))
        except Exception as e:  # noqa
            last = e
            time.sleep(3 * (i + 1))
    raise last


def near_symbol(market):
    """market: '0'=日盤 '1'=夜盤。回傳成交量最大的 TX 一般月份契約代號"""
    d = post("getQuoteList", {"MarketType": market, "SymbolType": "F", "KindID": "1", "CID": "TXF", "ExpireMonth": "",
                              "RowSize": "全部", "PageNo": "", "SortColumn": "", "AscDesc": "A"})
    best, bv = None, -1
    for q in d.get("QuoteList", []):
        s = q.get("SymbolID", "")
        if not s.startswith("TXF") or s.startswith("TXF-") or "/" in s:
            continue
        try:
            v = float(q.get("CTotalVolume") or 0)
        except ValueError:
            v = 0
        if v > bv:
            best, bv = s, v
    return best


def contract_of(sym, cdate):
    """TXFL6-F → 202612（月份代碼 A–L，年份個位數）"""
    try:
        m = ord(sym[3]) - ord("A") + 1
        y = int(sym[4])
        base = int(cdate[:4])
        year = base - base % 10 + y
        if year < base - 1:
            year += 10
        return f"{year}{m:02d}"
    except Exception:
        return ""


def chart_to_15m(d, ses):
    """getChartData1M 的 RtData → [(datetime, o, h, l, c, v)] 15 分K，及這個盤別的 CDate"""
    cdate = d.get("Quote", {}).get("CDate") or ""
    if not cdate:
        return [], cdate
    base = datetime.strptime(cdate, "%Y%m%d")
    fld = d.get("Field") or ["T", "O", "H", "L", "C", "V"]
    ix = {k: fld.index(k) for k in "TOHLCV"}
    bars = {}
    for t in d.get("Ticks") or []:
        try:
            T = str(t[ix["T"]]).zfill(6)
            o, h, l, c = (float(t[ix[k]]) for k in "OHLC")
            v = float(t[ix["V"]])
        except (ValueError, IndexError, TypeError):
            continue
        if c <= 0:
            continue
        hh, mm = int(T[:2]), int(T[2:4])
        tot = hh * 60 + mm
        if ses == "night" and hh < 15:
            tot += 1440
        start = base + timedelta(minutes=tot - 1)  # 分鐘開始時間
        if ses == "day":
            start = min(start, base + timedelta(hours=13, minutes=44))
        k = start.replace(minute=start.minute // 15 * 15)
        b = bars.get(k)
        if b is None:
            bars[k] = [o, h, l, c, v]
        else:
            b[1] = max(b[1], h); b[2] = min(b[2], l); b[3] = c; b[4] += v
    return [(k, *v) for k, v in sorted(bars.items())], cdate


def get_session(market, ses):
    sym = near_symbol(market)
    if not sym:
        return None
    d = post("getChartData1M", {"SymbolID": sym})
    bars, cdate = chart_to_15m(d, ses)
    q = d.get("Quote", {})
    return {"sym": sym, "contract": contract_of(sym, cdate or "20000101"), "cdate": cdate, "bars": bars, "ses": ses,
            "last": float(q.get("CLastPrice") or 0) or None, "status": (d.get("Info") or {}).get("Status")}


def merge(hist, sessions, now):
    """hist：fetch.load_all_15m() 的結果。只補 hist 沒有的時間點。回傳 (合併後K線, 補上的K線清單)"""
    have = {b["t"] for b in hist}
    last_t = hist[-1]["t"] if hist else ""
    added = []
    for s in sessions:
        if not s:
            continue
        for k, o, h, l, c, v in s["bars"]:
            t = k.strftime("%Y-%m-%d %H:%M")
            if t in have or t <= last_t:
                continue
            end = k + timedelta(minutes=15)
            ses_end = k.replace(hour=13, minute=45) if s["ses"] == "day" else \
                (k.replace(hour=5, minute=0) if k.hour < 15 else (k + timedelta(days=1)).replace(hour=5, minute=0))
            partial = now < min(end, ses_end)
            added.append({"t": t, "o": o, "h": h, "l": l, "c": c, "v": int(round(v)), "m": s["contract"], "s": s["ses"],
                          "partial": partial})
    added.sort(key=lambda b: b["t"])
    # 只有最後一根可能是 partial
    for b in added[:-1]:
        b["partial"] = False
    return hist + added, added


def build(hist, sessions, now):
    b15, added = merge(hist, sessions, now)
    partial = bool(added) and added[-1]["partial"]
    done15 = b15[:-1] if partial else b15
    live15 = fetch.add_ma([dict(b) for b in b15])
    live60 = fetch.add_ma(fetch.to_60m(live15))
    snap = analyze.snapshot(live15, live60)
    if partial:
        d15 = fetch.add_ma([dict(b) for b in done15])
        d60 = fetch.add_ma(fetch.to_60m(d15))
        snap["long"] = analyze.scan(d15, 0)
        snap["short"] = analyze.scan(analyze.mirror(d15), 1)
        snap["trend1h"] = analyze.trend_1h(d60)
        snap.update(analyze.scan60(d60, done15[-1]["t"]))
    snap["source"] = "期交所行情資訊網 1 分K（盤中）＋ 每筆成交資料（收盤後）；TX 近月"
    srcs = [s for s in sessions if s]
    snap["intraday"] = {
        "asOf": now.strftime("%Y-%m-%d %H:%M"),
        "barsAdded": len(added),
        "firstAdded": added[0]["t"] if added else None,
        "lastBarPartial": partial,
        "patternsFrom": "已走完的K線（最後一根還沒走完，不列入型態判斷）" if partial else "全部K線",
        "historyLast": hist[-1]["t"] if hist else None,
        "symbols": {s["ses"]: {"sym": s["sym"], "cdate": s["cdate"], "last": s["last"], "status": s["status"]} for s in srcs},
    }
    if snap.get("bars15"):
        snap["bars15"][-1]["partial"] = partial
    return snap


def main():
    now = datetime.now(TPE).replace(tzinfo=None)
    sessions, errs = [], []
    for market, ses in (("1", "night"), ("0", "day")):
        try:
            sessions.append(get_session(market, ses))
        except Exception as e:  # noqa
            errs.append(f"{ses}: {e!r}"[:300])
            sessions.append(None)
    hist = fetch.load_all_15m()
    snap = build(hist, sessions, now)
    if errs:
        snap["intraday"]["errors"] = errs
    import foreign
    foreign.attach(snap)
    old = None
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT))
        except Exception:
            old = None

    def strip(x):
        if not x:
            return x
        x = dict(x); x.pop("generated", None)
        i = dict(x.get("intraday") or {}); i.pop("asOf", None); x["intraday"] = i
        return x
    if old and strip(old) == strip(snap):
        print("沒有變動", snap["intraday"])
        return
    json.dump(snap, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("寫入", OUT, snap["intraday"], "last", snap.get("last"))


if __name__ == "__main__":
    main()
