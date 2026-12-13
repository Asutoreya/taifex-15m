"""一次性研究：抓全球市場、總經、新聞型風險指數、台股籌碼與防禦股的歷史資料。
輸出 data/research/world.tar.gz（所有 CSV）＋ data/research/world_manifest.json（每個檔的筆數、起訖、錯誤）。
來源：Yahoo Finance（日K＋除息）、FRED（fredgraph.csv，不用金鑰）、FinMind（免金鑰）、期交所（2004～2018 外資期貨／選擇權未平倉、P/C ratio）、
Caldara–Iacoviello 地緣政治風險指數（GPR）。每個來源各自 try，失敗只記錄不中斷。
"""
import csv, io, json, os, tarfile, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
TMP = "world_tmp"
os.makedirs(TMP, exist_ok=True)
MAN = {"files": {}, "errors": {}, "started": datetime.now(timezone.utc).isoformat()}


def get(url, data=None, headers=None, timeout=90, tries=4):
    body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    h = dict(UA); h.update(headers or {})
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h), timeout=timeout).read()
        except Exception:  # noqa
            if k == tries - 1:
                raise
            time.sleep(4 * (k + 1))


def save(name, header, rows):
    with open(os.path.join(TMP, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    MAN["files"][name] = {"rows": len(rows), "first": rows[0][0] if rows else None, "last": rows[-1][0] if rows else None}
    print(name, len(rows), MAN["files"][name]["first"], MAN["files"][name]["last"], flush=True)


def err(key, e):
    MAN["errors"][key] = repr(e)[:300]
    print("ERR", key, repr(e)[:200], flush=True)


# ---------- 1. Yahoo ----------
YAHOO = {
    # 台股指數、ETF、防禦股
    "^TWII": "twii", "0050.TW": "tw_0050", "006208.TW": "tw_006208", "0056.TW": "tw_0056", "00713.TW": "tw_00713",
    "00878.TW": "tw_00878", "00632R.TW": "tw_00632r", "00631L.TW": "tw_00631l", "00635U.TW": "tw_00635u",
    "00679B.TWO": "tw_00679b", "00687B.TWO": "tw_00687b", "00864B.TWO": "tw_00864b", "00719B.TWO": "tw_00719b",
    "2412.TW": "tw_2412", "3045.TW": "tw_3045", "4904.TW": "tw_4904", "1216.TW": "tw_1216", "2912.TW": "tw_2912",
    "2886.TW": "tw_2886", "2892.TW": "tw_2892", "5880.TW": "tw_5880", "2884.TW": "tw_2884", "2880.TW": "tw_2880",
    "9910.TW": "tw_9910", "1101.TW": "tw_1101", "2207.TW": "tw_2207", "8926.TWO": "tw_8926", "9908.TW": "tw_9908",
    "6505.TW": "tw_6505", "1301.TW": "tw_1301", "2330.TW": "tw_2330", "2317.TW": "tw_2317", "2454.TW": "tw_2454",
    # 美國／全球
    "^GSPC": "us_spx", "^IXIC": "us_ixic", "^SOX": "us_sox", "^VIX": "us_vix", "^VIX3M": "us_vix3m", "^VIX9D": "us_vix9d",
    "^MOVE": "us_move", "^TNX": "us_tnx", "^IRX": "us_irx", "^FVX": "us_fvx", "^TYX": "us_tyx", "DX-Y.NYB": "fx_dxy",
    "CL=F": "cm_oil", "GC=F": "cm_gold", "HG=F": "cm_copper", "HYG": "us_hyg", "LQD": "us_lqd", "TLT": "us_tlt",
    "IEF": "us_ief", "SHY": "us_shy", "BIL": "us_bil", "SGOV": "us_sgov", "GLD": "us_gld", "EEM": "us_eem", "EWT": "us_ewt",
    "SPY": "us_spy", "XLU": "us_xlu", "XLP": "us_xlp", "USMV": "us_usmv", "SMH": "us_smh", "USD": "us_usd",
    "^N225": "as_n225", "^KS11": "as_ks11", "^HSI": "as_hsi", "000001.SS": "as_sse", "TWD=X": "fx_twd", "JPY=X": "fx_jpy",
    "CNY=X": "fx_cny", "KRW=X": "fx_krw",
}


def yahoo(sym):
    u = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}"
         "?period1=0&period2=9999999999&interval=1d&events=div%7Csplit&includeAdjustedClose=true")
    r = json.loads(get(u))["chart"]["result"][0]
    off = (r.get("meta") or {}).get("gmtoffset") or 0
    q = r["indicators"]["quote"][0]
    adj = ((r["indicators"].get("adjclose") or [{}])[0]).get("adjclose")
    rows = {}
    for i, t in enumerate(r.get("timestamp") or []):
        c = q["close"][i]
        if c is None:
            continue
        d = datetime.fromtimestamp(t + off, timezone.utc).strftime("%Y-%m-%d")
        rows[d] = [d, q["open"][i], q["high"][i], q["low"][i], c, adj[i] if adj and adj[i] is not None else c, q["volume"][i]]
    divs = sorted([datetime.fromtimestamp(int(k) + off, timezone.utc).strftime("%Y-%m-%d"), v.get("amount")]
                  for k, v in ((r.get("events") or {}).get("dividends") or {}).items())
    return [rows[d] for d in sorted(rows)], divs


for sym, name in YAHOO.items():
    try:
        rows, divs = yahoo(sym)
        save(f"y_{name}.csv", ["date", "open", "high", "low", "close", "adjclose", "volume"], rows)
        if divs:
            save(f"y_{name}_div.csv", ["date", "dividend"], divs)
    except Exception as e:  # noqa
        err("yahoo " + sym, e)
    time.sleep(1.2)

# ---------- 2. FRED ----------
FRED = ["DFF", "DFEDTARU", "DFEDTAR", "DGS3MO", "DGS2", "DGS10", "T10Y2Y", "T10Y3M", "DTB3", "VIXCLS", "VXVCLS",
        "BAMLH0A0HYM2", "BAMLC0A0CM", "DTWEXBGS", "NFCI", "STLFSI4", "ICSA", "USEPUINDXD", "T5YIE", "T10YIE",
        "DCOILWTICO", "SAHMREALTIME", "UNRATE", "CPIAUCSL", "PCEPILFE", "INDPRO", "WALCL", "GEPUCURRENT", "DEXTAUS",
        "DEXJPUS", "DEXCHUS", "DEXKOUS", "RECPROUSM156N", "UMCSENT"]
for sid in FRED:
    try:
        txt = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}").decode("utf-8", "replace")
        rd = list(csv.reader(io.StringIO(txt)))
        rows = [[r[0], r[1]] for r in rd[1:] if len(r) > 1 and r[1] not in (".", "")]
        save(f"fred_{sid}.csv", ["date", sid], rows)
    except Exception as e:  # noqa
        err("fred " + sid, e)
    time.sleep(0.8)

# ---------- 3. GPR（地緣政治風險，新聞文字指數） ----------
try:
    import pandas as pd
    for url, name, cols in (
        ("https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls", "gpr_daily", None),
        ("https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls", "gpr_monthly", None),
    ):
        try:
            df = pd.read_excel(io.BytesIO(get(url, timeout=120)))
            keep = [c for c in df.columns if str(c).lower() in ("date", "month", "gpr", "gprd", "gprd_act", "gprd_threat", "gprd_ma7",
                                                                 "gprd_ma30", "gpr_act", "gpr_threat") or str(c).upper().startswith(("GPRC_", "GPRHC_"))]
            df = df[keep]
            dc = keep[0]
            df[dc] = pd.to_datetime(df[dc]).dt.strftime("%Y-%m-%d")
            save(f"{name}.csv", list(df.columns), df.astype(object).where(df.notna(), "").values.tolist())
        except Exception as e:  # noqa
            err("gpr " + name, e)
except Exception as e:  # noqa
    err("gpr import", e)

# ---------- 4. FinMind ----------
FM = "https://api.finmindtrade.com/api/v4/data?dataset={ds}{did}&start_date={a}&end_date={b}"


def finmind(ds, y0, did="", name=None, y1=None):
    rows, keys = [], None
    for y in range(y0, (y1 or date.today().year) + 1):
        try:
            j = json.loads(get(FM.format(ds=ds, did=f"&data_id={did}" if did else "", a=f"{y}-01-01", b=f"{y}-12-31"), timeout=120))
            data = j.get("data") or []
            if j.get("status") != 200:
                err(f"finmind {ds} {did} {y}", j.get("msg")); time.sleep(5); continue
            if data and keys is None:
                keys = list(data[0].keys())
            rows += [[x.get(k) for k in keys] for x in data] if keys else []
            print("finmind", ds, did, y, len(data), flush=True)
        except Exception as e:  # noqa
            err(f"finmind {ds} {did} {y}", e)
        time.sleep(2)
    if keys:
        rows.sort(key=lambda r: str(r[keys.index("date")]))
        di = keys.index("date")
        rows = [[r[di]] + [v for i, v in enumerate(r) if i != di] for r in rows]
        save(f"fm_{name or ds}.csv", ["date"] + [k for k in keys if k != "date"], rows)


finmind("TaiwanStockTotalInstitutionalInvestors", 2004, name="spot_inst")
finmind("TaiwanStockTotalMarginPurchaseShortSale", 2001, name="margin")
finmind("TaiwanFuturesDaily", 1998, did="TX", name="tx_daily")
finmind("TaiwanFuturesDaily", 2001, did="MTX", name="mtx_daily")
finmind("TaiwanFuturesInstitutionalInvestors", 2004, did="TX", name="tx_inst_old", y1=2018)
finmind("TaiwanFuturesInstitutionalInvestors", 2004, did="MTX", name="mtx_inst_old", y1=2018)
finmind("TaiwanOptionInstitutionalInvestors", 2004, did="TXO", name="txo_inst_old", y1=2018)

# ---------- 5. 期交所（2004～2018/6 的外資期貨／選擇權未平倉、P/C ratio），每月一次 ----------
TF = "https://www.taifex.com.tw/cht/3/"


def months(a, b):
    y, m = a
    while (y, m) <= b:
        e = date(y + (m == 12), m % 12 + 1, 1)
        yield date(y, m, 1), date.fromordinal(e.toordinal() - 1)
        y, m = (y + (m == 12), m % 12 + 1)


def taifex(page, extra, name, a=(2004, 1), b=(2018, 6)):
    out, hdr, n = [], None, 0
    for s, e in months(a, b):
        try:
            raw = get(TF + page, data=dict(queryStartDate=s.strftime("%Y/%m/%d"), queryEndDate=e.strftime("%Y/%m/%d"), **extra),
                      headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": TF + page.replace("Down", "")})
            lines = [l for l in raw.decode("big5", "replace").splitlines() if l.strip()]
            if lines and ("日期" in lines[0]):
                if hdr is None:
                    hdr = lines[0]
                body = [l for l in lines[1:] if l[:4].isdigit()]
                out += body; n += 1
                print(name, s, len(body), flush=True)
            else:
                print(name, s, "沒有資料", (lines[0][:60] if lines else ""), flush=True)
        except Exception as e:  # noqa
            err(f"taifex {name} {s}", e)
        time.sleep(1.0)
    if hdr:
        with open(os.path.join(TMP, f"tf_{name}.csv"), "w", encoding="utf-8") as f:
            f.write("\n".join([hdr] + out))
        MAN["files"][f"tf_{name}.csv"] = {"rows": len(out), "months": n, "first": out[0][:10] if out else None, "last": out[-1][:10] if out else None}


taifex("futContractsDateDown", {"commodityId": "TXF"}, "fut_txf")
taifex("futContractsDateDown", {"commodityId": "MXF"}, "fut_mxf")
taifex("callsAndPutsDateDown", {"commodityId": "TXO"}, "opt_txo")
taifex("pcRatioDown", {"down_type": ""}, "pcr_old", b=(2016, 12))

# ---------- 打包 ----------
MAN["finished"] = datetime.now(timezone.utc).isoformat()
os.makedirs("data/research", exist_ok=True)
with tarfile.open("data/research/world.tar.gz", "w:gz") as t:
    for fn in sorted(os.listdir(TMP)):
        t.add(os.path.join(TMP, fn), arcname=fn)
json.dump(MAN, open("data/research/world_manifest.json", "w"), ensure_ascii=False, indent=1)
print("檔案", len(MAN["files"]), "錯誤", len(MAN["errors"]))
