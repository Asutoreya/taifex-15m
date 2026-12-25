"""
外資台指選擇權淨部位 z（台指做多的第二個進場訊號）。

定義：
  淨多金額（千元）＝外資 TXO 買權（多方未平倉金額 − 空方未平倉金額）−（賣權 多方 − 空方）
  z ＝（今天 − 5 個交易日前）÷ 前 60 個交易日「5 日變化」的標準差（不含今天），和 foreign.py 同一套算法
  z ≥ +1.5 且台指收盤在 60 日線上 → 台指做多也可以進場（跟外資期貨 z ≥ +1.5 任一個成立就進）；出場、停損不變。
  季線條件：2018/8～2026/12 選擇權單 35 → 20 筆、平均 +0.55R → +0.88R，40 萬全台灣 約 3,620 萬 → 約 3,870 萬，
  2026 年回檔 −32% → −19%（40～120 日線結果相近，60 日線剛好最好）。
研究（2018/8～2026/12，tools 外的研究腳本）：台指做多加這個進場，多出 36 筆、平均 +0.54R、t≈2.3，前後兩段都正；
  40 萬全放台灣帳戶 約 1,831 萬 → 約 3,600 萬，回檔仍約 −35%。只用選擇權 z 進出場很差；費半帳戶加這個進場大幅變差，不用。
資料：FinMind TaiwanOptionInstitutionalInvestors（TXO），還沒有的最新一天用期交所開放資料 API（數字一樣），累積在 data/opt_foreign.csv（由 data/research/opt_inst.csv 起始），
輸出 data/opt_foreign.json。測試：python tests/test_opt_foreign.py
"""
import csv, json, os, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
COLS = ["date", "call_net", "put_net", "net"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
LOOK, WIN, ENTER = 5, 60, 1.5


def from_rows(items):
    """FinMind／研究 CSV 的列 → {date: {call_net, put_net, net}}（只取外資，兩邊都有才算）"""
    cp = {}
    for r in items:
        if r.get("institutional_investors") != "外資":
            continue
        try:
            v = float(r["long_open_interest_balance_amount"]) - float(r["short_open_interest_balance_amount"])
        except (KeyError, TypeError, ValueError):
            continue
        cp.setdefault(r["date"][:10], {})["call" if r["call_put"] == "買權" else "put"] = v
    return {d: {"date": d, "call_net": x["call"], "put_net": x["put"], "net": x["call"] - x["put"]}
            for d, x in cp.items() if "call" in x and "put" in x}


def load(p):
    rows = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p, newline="")):
            rows[r["date"]] = {"date": r["date"], **{k: float(r[k]) for k in COLS[1:]}}
    return rows


def save(rows, p):
    tmp = p + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLS)
        for d in sorted(rows):
            w.writerow([d] + [int(rows[d][k]) if float(rows[d][k]).is_integer() else rows[d][k] for k in COLS[1:]])
    os.replace(tmp, p)


def seed(data_dir):
    p = os.path.join(data_dir, "research", "opt_inst.csv")
    return from_rows(csv.DictReader(open(p, newline=""))) if os.path.exists(p) else {}


def fetch_finmind(start):
    url = ("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanOptionInstitutionalInvestors"
           f"&data_id=TXO&start_date={start.isoformat()}&end_date={date.today().isoformat()}")
    j = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
    if j.get("status") != 200:
        raise RuntimeError(f"FinMind: {j.get('msg')}")
    return from_rows(j.get("data", []))


OPENAPI = "https://openapi.taifex.com.tw/v1/MarketDataOfMajorInstitutionalTradersDetailsOfCallsAndPutsBytheDate"


def from_openapi_rows(items):
    """期交所開放資料（只有最新一天）→ 同 from_rows。"""
    num = lambda x: float(str(x).replace(",", ""))
    return from_rows([{"institutional_investors": "外資", "date": f"{r['Date'][:4]}-{r['Date'][4:6]}-{r['Date'][6:8]}", "call_put": "買權" if r["CallPut"] == "CALL" else "賣權",
                       "long_open_interest_balance_amount": num(r["ContractValueofOpenInterest(Long)(Thousands)"]),
                       "short_open_interest_balance_amount": num(r["ContractValueofOpenInterest(Short)(Thousands)"])}
                      for r in items if r.get("ContractCode") == "臺指選擇權" and str(r.get("Item", "")).startswith("外資")])


def fetch_openapi():
    return from_openapi_rows(json.loads(urllib.request.urlopen(urllib.request.Request(OPENAPI, headers=UA), timeout=40).read()))


def z_hist(rows):
    ds = sorted(rows)
    nv = [rows[d]["net"] for d in ds]
    hist = []
    for i in range(len(ds)):
        z = chg = None
        if i >= LOOK:
            chg = nv[i] - nv[i - LOOK]
            ch = [nv[k] - nv[k - LOOK] for k in range(max(LOOK, i - WIN), i)]
            if len(ch) >= 40:
                m = sum(ch) / len(ch)
                sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** 0.5
                z = round(chg / sd, 2) if sd else None
        hist.append({"date": ds[i], "net": round(nv[i]), "chg5": None if chg is None else round(chg), "z": z})
    return hist


def z_all(p):
    """全部日期的 z（signals.py 從 LIVE_START 重跑規則要用；opt_foreign.json 的 history 只有 30 天）。"""
    return {h["date"]: h["z"] for h in z_hist(load(p)) if h["z"] is not None}


def compute(rows):
    hist = z_hist(rows)
    if not hist:
        return {"error": "沒有外資選擇權資料"}
    last = hist[-1]
    yi = lambda v: f"{abs(v) / 1e5:,.1f} 億"   # 千元 → 億
    text = f"外資選擇權淨{'多' if last['net'] >= 0 else '空'} {yi(last['net'])}"
    if last["chg5"] is not None:
        text += f"，5 日{'增加' if last['chg5'] >= 0 else '減少'} {yi(last['chg5'])}"
    if last["z"] is not None:
        text = f"z {last['z']:+.2f}（≥+{ENTER} 台指做多也進場）｜" + text
    return {"date": last["date"], "net": last["net"], "chg5": last["chg5"], "z": last["z"], "text": text,
            "rule": "淨多金額＝外資台指選擇權 買權淨未平倉金額 − 賣權淨未平倉金額（千元）；z＝5 日變化 ÷ 前 60 個交易日 5 日變化標準差；z ≥ +1.5 台指做多也進場",
            "history": hist[-30:], "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}


def z_by_date(oj):
    return {h["date"]: h["z"] for h in (oj or {}).get("history", []) if h.get("z") is not None}


def load_json(data_dir):
    try:
        return json.load(open(os.path.join(data_dir, "opt_foreign.json"), encoding="utf-8"))
    except Exception:  # noqa
        return {}


def main(data_dir=DATA, offline=False):
    cp = os.path.join(data_dir, "opt_foreign.csv")
    rows = load(cp)
    if not rows:
        rows = seed(data_dir)
        print("從研究資料建立", len(rows), "天")
    errs = []
    if not offline:
        last = max(rows) if rows else "2018-06-01"
        try:
            new = fetch_finmind(datetime.strptime(last, "%Y-%m-%d").date() - timedelta(days=10))
            rows.update(new)
            print("FinMind 取得", len(new), "天", max(new) if new else "")
        except Exception as e:  # noqa
            errs.append(f"FinMind: {e!r}"[:300])
        try:
            import foreign
            new = foreign.latest_only(rows, fetch_openapi())
            if new:
                rows.update(new); print("期交所開放資料 補上", max(new))
        except Exception as e:  # noqa
            errs.append(f"期交所開放資料: {e!r}"[:300])
    if not rows:
        print("沒有資料", errs); sys.exit(1)
    save(rows, cp)
    out = compute(rows)
    if errs:
        out["errors"] = errs
    json.dump(out, open(os.path.join(data_dir, "opt_foreign.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(out.get("date"), out.get("text"), errs or "")
    return out


if __name__ == "__main__":
    d = DATA
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    main(d, offline="--offline" in sys.argv)
