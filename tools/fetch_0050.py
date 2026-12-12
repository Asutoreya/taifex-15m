"""一次性：抓 0050.TW、^TWII、EWT、美元台幣匯率日K（Yahoo，含還原股價 adjclose），存 data/research/0050_1d.csv、twii_1d.csv。"""
import csv, json, os, urllib.request
from datetime import datetime, timezone
def get(sym):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=1199145600&period2=9999999999&interval=1d&events=div"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]; adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose")
    out = []
    for i, t in enumerate(r["timestamp"]):
        if q["close"][i] is None: continue
        d = datetime.fromtimestamp(t + 8 * 3600, timezone.utc).strftime("%Y-%m-%d")
        out.append([d, q["open"][i], q["high"][i], q["low"][i], q["close"][i], adj[i] if adj else q["close"][i]])
    return out
os.makedirs("data/research", exist_ok=True)
for sym, fn in (("0050.TW", "0050_1d.csv"), ("%5ETWII", "twii_1d.csv"), ("EWT", "ewt_1d.csv"), ("TWD%3DX", "usdtwd_1d.csv"), ("00631L.TW", "00631l_1d.csv")) + tuple((t, "us_" + t.lower() + "_1d.csv") for t in ("NVDA", "AMD", "MU", "AVGO", "INTC", "TXN", "QCOM", "AMAT", "LRCX", "KLAC", "TSM", "ASML", "ADI", "MRVL", "NXPI", "MCHP", "ON", "SOXX", "USD")):
    rows = get(sym)
    with open(f"data/research/{fn}", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "open", "high", "low", "close", "adjclose"]); w.writerows(rows)
    print(fn, len(rows), rows[0][0], rows[-1][0])
