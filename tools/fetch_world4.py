"""一次性研究（補充 2）：FinMind 還原股價（TaiwanStockPriceAdj）、原始股價、股利，以及加權報酬指數，用來校正 Yahoo 台股資料的錯誤。
用法：python tools/fetch_world4.py GROUP（adj_1 / adj_2 / adj_3 / tri）"""
import json, os, sys, time
from datetime import date, datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_world2 as F   # noqa: E402

IDS = ["0050", "006208", "0056", "00713", "00878", "2412", "3045", "4904", "1216", "2912", "2886", "2892", "5880", "2884",
       "2880", "9910", "1101", "8926", "9908", "1301", "2330", "00679B", "00687B", "00719B", "00864B", "00632R", "00635U",
       "2207", "6505", "2317", "2454"]
CH = [(2000, 2005), (2006, 2010), (2011, 2015), (2016, 2020), (2021, date.today().year)]
FM = "https://api.finmindtrade.com/api/v4/data?dataset={ds}&data_id={sid}&start_date={a}-01-01&end_date={b}-12-31"


def pull(ds, sid, tag):
    rows, keys = [], None
    for a, b in CH:
        if F.left() < 30:
            F.err("budget", f"{ds} {sid}"); break
        try:
            j = json.loads(F.get(FM.format(ds=ds, sid=sid, a=a, b=b), timeout=60, hard=150))
            if j.get("status") != 200:
                F.err(f"{ds} {sid} {a}", j.get("msg")); time.sleep(8); continue
            data = j.get("data") or []
            if data and keys is None:
                keys = list(data[0].keys())
            rows += [[x.get(k) for k in keys] for x in data] if keys else []
        except Exception as e:  # noqa
            F.err(f"{ds} {sid} {a}", e)
        time.sleep(1.2)
    if keys:
        di = keys.index("date")
        out = sorted(([r[di]] + [v for i, v in enumerate(r) if i != di] for r in rows), key=lambda r: str(r[0]))
        F.save(f"fm_{tag}_{sid}.csv", ["date"] + [k for k in keys if k != "date"], out)


def adj(part):
    for sid in IDS[part::3]:
        pull("TaiwanStockPriceAdj", sid, "adj")
        pull("TaiwanStockPrice", sid, "px")
        pull("TaiwanStockDividendResult", sid, "divres")


def tri():
    for sid in ("TAIEX", "TPEx"):
        pull("TaiwanStockTotalReturnIndex", sid, "tri")


GROUPS = {"adj_1": lambda: adj(0), "adj_2": lambda: adj(1), "adj_3": lambda: adj(2), "tri": tri}

if __name__ == "__main__":
    F.dump()
    try:
        GROUPS[F.G]()
    except Exception as e:  # noqa
        F.err("group " + F.G, e)
    F.MAN["finished"] = datetime.now(timezone.utc).isoformat()
    F.dump()
    print("檔案", len(F.MAN["files"]), "錯誤", len(F.MAN["errors"]), "請求", F.MAN["req"])
