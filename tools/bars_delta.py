"""
K棒增量輸出（給交易日誌頁面的互動K線圖用，省 token）。

頁面按「更新技術面」時會在觸發訊息附 {"barsSince":{"b15":"202612091315","b60":"202612091245"}}，
是頁面已存的最後一根K。這支程式只輸出那根（可能還沒走完，要更新）以及之後的K，
技術面任務把輸出原樣寫進 meta/tech 的 newBars，頁面再自己併進 meta/bars15、meta/bars60。

用法：
  python tools/bars_delta.py --data DIR [--since15 KEY] [--since60 KEY] [--n15 360] [--n60 300]
  DIR 底下要有 tx_15m.csv、tx_60m.csv、latest.json，可選 intraday.json。
  沒給 since 就輸出最後 n 根（第一次回填用）。
輸出（stdout 一行 JSON）：
  {"b15": ["YYYYMMDDHHMM,o,h,l,c,v[,1]", ...], "b60": [...], "last15": KEY, "last60": KEY, "partial": bool}
  每根一個字串；結尾 ,1 表示這根還沒走完。
"""
import argparse, csv, json, os
from datetime import datetime, timedelta


def key(t):
    return t.replace("-", "").replace(" ", "").replace(":", "")


def num(x):
    x = float(x)
    return int(x) if x.is_integer() else round(x, 1)


def load_csv(p):
    out = {}
    if not os.path.exists(p):
        return out
    with open(p) as f:
        for r in csv.DictReader(f):
            out[r["time"]] = {"t": r["time"], "o": r["open"], "h": r["high"], "l": r["low"], "c": r["close"], "v": r["volume"]}
    return out


def load_json(p):
    try:
        with open(p) as f:
            j = json.load(f)
        return j if j.get("last") else None
    except Exception:
        return None


def build(data, since15=None, since60=None, n15=360, n60=300):
    b15 = load_csv(os.path.join(data, "tx_15m.csv"))
    b60 = load_csv(os.path.join(data, "tx_60m.csv"))
    lat = load_json(os.path.join(data, "latest.json"))
    itd = load_json(os.path.join(data, "intraday.json"))
    snaps = [s for s in (lat, itd) if s]
    # 較舊的先蓋、較新的後蓋（和 tech_brief.pick_tx 一樣：intraday 要比 latest 新才算新）
    newest = None
    if lat and itd and itd["last"]["time"] > lat["last"]["time"]:
        snaps, newest = [lat, itd], itd
    elif lat and itd:
        snaps, newest = [itd, lat], lat
    elif snaps:
        newest = snaps[0]
    for s in snaps:
        for x in s.get("bars15", []):
            b15[x["t"]] = dict(x)
        for x in s.get("bars60", []):
            b60[x["t"]] = dict(x)
    partial = bool(newest is itd and itd and (itd.get("intraday") or {}).get("lastBarPartial"))
    k15 = sorted(b15)
    k60 = sorted(b60)
    # 舊檔的 partial 標記不可信：只有最新檔的最後一根才算沒走完
    for t in k15:
        b15[t].pop("partial", None)
    if partial and k15:
        b15[k15[-1]]["partial"] = True
    # 1小時K：最後一根若還沒湊滿 4 根 15分K、或最後一根 15分K 沒走完，就是沒走完
    if k60 and k15:
        t60 = datetime.strptime(k60[-1], "%Y-%m-%d %H:%M")
        inside = [t for t in k15 if t60 <= datetime.strptime(t, "%Y-%m-%d %H:%M") < t60 + timedelta(hours=1)]
        if len(inside) < 4 or (inside and b15[inside[-1]].get("partial")):
            b60[k60[-1]]["partial"] = True

    def rows(bars, keys, since, n):
        sel = [t for t in keys if key(t) >= since] if since else keys
        sel = sel[-n:]
        out = []
        for t in sel:
            x = bars[t]
            s = ",".join([key(t)] + [str(num(x[c])) for c in "ohlc"] + [str(int(float(x["v"])))])
            out.append(s + (",1" if x.get("partial") else ""))
        return out

    return {"b15": rows(b15, k15, since15, n15), "b60": rows(b60, k60, since60, n60),
            "last15": key(k15[-1]) if k15 else None, "last60": key(k60[-1]) if k60 else None, "partial": partial}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--since15")
    ap.add_argument("--since60")
    ap.add_argument("--n15", type=int, default=360)
    ap.add_argument("--n60", type=int, default=300)
    a = ap.parse_args()
    print(json.dumps(build(a.data, a.since15, a.since60, a.n15, a.n60), ensure_ascii=False, separators=(",", ":")))
