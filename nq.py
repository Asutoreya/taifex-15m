"""
小那（CME 微型那斯達克期貨 MNQ）15 分K 技術面。
資料：Yahoo Finance chart API（MNQ=F，失敗改 NQ=F），免費、非官方，約延遲 10 分鐘。
均線（5/20/60/120/200/240）、1 小時方向、多空型態，判斷標準和台指（analyze.py）完全相同。
時間一律換成台北時間；盤別分「美股盤中」（美東 09:30–16:00）與「盤外」。
輸出 data/nq.json，格式同 latest.json，另有 "nq" 欄位（symbol、asOf、dataTime、delayMin、lastBarPartial）。
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import fetch
import analyze

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "nq.json")
ARCH = os.path.join(ROOT, "data", "nq_bars")   # 長期保存：每月一個 CSV，只存已走完的K（Yahoo 15分K 最多只給 60 天）
ARCH_COLS = ["time", "open", "high", "low", "close", "volume", "symbol", "session"]
TPE = ZoneInfo("Asia/Taipei")
NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept": "application/json, text/plain, */*"}
SYMS = ["MNQ=F", "NQ=F"]


def get_chart(sym, tries=3):
    last = None
    for i in range(tries):
        for host in ("query1", "query2"):
            try:
                url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym.replace('=', '%3D')}?interval=15m&range=60d&includePrePost=true"
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                    j = json.loads(r.read())
                res = j["chart"]["result"][0]
                if not res.get("timestamp"):
                    raise RuntimeError("沒有K線")
                return res
            except Exception as e:  # noqa
                last = e
        time.sleep(3 * (i + 1))
    raise last


def us_regular(dt_tpe):
    ny = dt_tpe.astimezone(NY)
    if ny.weekday() >= 5:
        return False
    m = ny.hour * 60 + ny.minute
    return 9 * 60 + 30 <= m < 16 * 60


def chart_to_15m(res):
    """Yahoo 回傳 → [{t,o,h,l,c,v,m,s}]（台北時間、15 分對齊）。最後一筆即時點會併進它那根K。"""
    q = res["indicators"]["quote"][0]
    bars = {}
    for i, ts in enumerate(res["timestamp"]):
        try:
            o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
            v = q.get("volume", [0] * len(res["timestamp"]))[i] or 0
        except (IndexError, KeyError, TypeError):
            continue
        if None in (o, h, l, c) or c <= 0:
            continue
        dt = datetime.fromtimestamp(ts, TPE)
        k = dt.replace(minute=dt.minute // 15 * 15, second=0, microsecond=0)
        b = bars.get(k)
        if b is None:
            bars[k] = {"o": o, "h": h, "l": l, "c": c, "v": v}
        else:  # 同一根的即時點：更新高低收，量取大的（避免重複計算）
            b["h"] = max(b["h"], h); b["l"] = min(b["l"], l); b["c"] = c; b["v"] = max(b["v"], v)
    out = []
    for k in sorted(bars):
        b = bars[k]
        out.append({"t": k.strftime("%Y-%m-%d %H:%M"), "o": round(b["o"], 2), "h": round(b["h"], 2), "l": round(b["l"], 2),
                    "c": round(b["c"], 2), "v": int(b["v"]), "m": res.get("meta", {}).get("symbol", ""),
                    "s": "day" if us_regular(k) else "night", "_dt": k})
    return out


def to_60m(b15):
    """整點對齊的 1 小時K（CME 交易時段以整點開始）"""
    out = {}
    for b in b15:
        dt = datetime.strptime(b["t"], "%Y-%m-%d %H:%M")
        key = dt.replace(minute=0).strftime("%Y-%m-%d %H:%M")
        o = out.get(key)
        if o is None:
            out[key] = {"t": key, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "m": b["m"], "s": b["s"]}
        else:
            o["h"] = max(o["h"], b["h"]); o["l"] = min(o["l"], b["l"]); o["c"] = b["c"]; o["v"] += b["v"]
    return [out[k] for k in sorted(out)]


def relabel(snap):
    nm = {"日盤": "美股盤中", "夜盤": "盤外"}
    for key in ("last", "session", "prevSession"):
        x = snap.get(key)
        if isinstance(x, dict):
            k2 = "session" if key == "last" else "name"
            if x.get(k2) in nm:
                x[k2] = nm[x[k2]]
    return snap


def build(res, now):
    bars = chart_to_15m(res)
    if not bars:
        raise RuntimeError("沒有可用的K線")
    last_dt = bars[-1]["_dt"]
    partial = now < last_dt + timedelta(minutes=15)
    for b in bars:
        b.pop("_dt", None)
    live15 = fetch.add_ma([dict(b) for b in bars])
    live60 = fetch.add_ma(to_60m(live15))
    snap = analyze.snapshot(live15, live60)
    for k in ("long60", "short60", "last60Done"):   # 1 小時K型態只給台指推播用；小那整點對齊不同，不輸出
        snap.pop(k, None)
    if partial:
        done = fetch.add_ma([dict(b) for b in bars[:-1]])
        d60 = fetch.add_ma(to_60m(done))
        snap["long"] = analyze.scan(done, 0)
        snap["short"] = analyze.scan(analyze.mirror(done), 1)
        snap["trend1h"] = analyze.trend_1h(d60)
    if snap.get("bars15"):
        snap["bars15"][-1]["partial"] = partial
    snap["_done15"] = bars[:-1] if partial else bars
    meta = res.get("meta", {})
    data_time = meta.get("regularMarketTime")
    dt_data = datetime.fromtimestamp(data_time, TPE) if data_time else None
    snap["source"] = f"Yahoo Finance {meta.get('symbol', '')}（CME 微型那斯達克期貨，免費報價約延遲 10 分鐘）"
    snap["nq"] = {
        "symbol": meta.get("symbol"),
        "asOf": now.strftime("%Y-%m-%d %H:%M"),
        "dataTime": dt_data.strftime("%Y-%m-%d %H:%M") if dt_data else None,
        "delayMin": round((now - dt_data).total_seconds() / 60) if dt_data else None,
        "price": meta.get("regularMarketPrice"),
        "lastBarPartial": partial,
        "patternsFrom": "已走完的K線（最後一根還沒走完，不列入型態判斷）" if partial else "全部K線",
        "sessions": "美股盤中＝美東 09:30–16:00（冬令台北 22:30–05:00）；其他為盤外",
    }
    return relabel(snap)


def archive(done15, arch=ARCH):
    """已走完的K併進 data/nq_bars/YYYY-MM.csv。同一時間已存在：同代號就用新值覆蓋（Yahoo 偶爾修正），
    不同代號（備援 NQ=F）不覆蓋原本的 MNQ=F。回傳新增筆數。"""
    import csv
    os.makedirs(arch, exist_ok=True)
    by_month = {}
    for b in done15:
        by_month.setdefault(b["t"][:7], []).append(b)
    added = 0
    for ym, rows in by_month.items():
        path = os.path.join(arch, f"{ym}.csv")
        cur = {}
        if os.path.exists(path):
            with open(path, newline="") as f:
                for r in csv.DictReader(f):
                    cur[r["time"]] = r
        for b in rows:
            old = cur.get(b["t"])
            if old and old["symbol"] != b["m"] and old["symbol"] == SYMS[0]:
                continue
            if not old:
                added += 1
            cur[b["t"]] = {"time": b["t"], "open": b["o"], "high": b["h"], "low": b["l"], "close": b["c"],
                           "volume": b["v"], "symbol": b["m"], "session": b["s"]}
        tmp = path + ".tmp"
        with open(tmp, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ARCH_COLS)
            w.writeheader()
            for k in sorted(cur):
                w.writerow({c: cur[k].get(c, "") for c in ARCH_COLS})
        os.replace(tmp, path)
    return added


def load_archive(arch=ARCH):
    """讀回全部保存的小那15分K（給統計用），格式同 bars15：[{t,o,h,l,c,v,m,s}]"""
    import csv
    out = []
    if not os.path.isdir(arch):
        return out
    for fn in sorted(os.listdir(arch)):
        if fn.endswith(".csv"):
            with open(os.path.join(arch, fn), newline="") as f:
                for r in csv.DictReader(f):
                    out.append({"t": r["time"], "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]),
                                "c": float(r["close"]), "v": int(float(r["volume"] or 0)), "m": r["symbol"], "s": r["session"]})
    return out


def main():
    now = datetime.now(TPE).replace(second=0, microsecond=0)
    errs = []
    for sym in SYMS:
        try:
            snap = build(get_chart(sym), now)
            break
        except Exception as e:  # noqa
            errs.append(f"{sym}: {e!r}"[:300])
    else:
        print("小那資料抓不到", errs)
        if os.path.exists(OUT):  # 保留舊檔，只標記錯誤
            try:
                old = json.load(open(OUT))
                old.setdefault("nq", {})["error"] = errs
                old["nq"]["errorAt"] = now.strftime("%Y-%m-%d %H:%M")
                json.dump(old, open(OUT, "w"), ensure_ascii=False, indent=1)
            except Exception:
                pass
        return
    if errs:
        snap["nq"]["fallback"] = errs
    done15 = snap.pop("_done15", [])
    try:
        print("保存小那K線：新增", archive(done15), "根")
    except Exception as e:  # noqa  保存失敗不影響即時資料
        print("保存小那K線失敗", repr(e))
    json.dump(snap, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("寫入", OUT, snap["nq"], "last", snap.get("last"), snap.get("trend1h"))


if __name__ == "__main__":
    main()
