"""一次性：抓小那 1 小時K（Yahoo 1h 最多約 730 天）存成 data/nq_1h_hist.csv，給盤整判斷研究用。
Claude 雲端連不到 Yahoo，所以由 GitHub Actions（nq-history.yml）執行。"""
import csv, json, os, sys, urllib.request
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nq

OUT = os.path.join(nq.ROOT, "data", "nq_1h_hist.csv")
for sym in nq.SYMS:
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym.replace('=', '%3D')}?interval=60m&range=730d&includePrePost=true"
        with urllib.request.urlopen(urllib.request.Request(url, headers=nq.UA), timeout=60) as r:
            res = json.loads(r.read())["chart"]["result"][0]
        break
    except Exception as e:  # noqa
        print(sym, e)
else:
    sys.exit(1)
q = res["indicators"]["quote"][0]
rows = []
for i, ts in enumerate(res["timestamp"]):
    o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
    if None in (o, h, l, c):
        continue
    dt = datetime.fromtimestamp(ts, nq.TPE)
    rows.append([dt.strftime("%Y-%m-%d %H:%M"), round(o, 2), round(h, 2), round(l, 2), round(c, 2), int(v or 0), res["meta"]["symbol"]])
with open(OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close", "volume", "symbol"]); w.writerows(rows)
print("寫入", len(rows), "根", rows[0][0], "~", rows[-1][0])
