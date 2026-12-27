"""一次性研究：各國股市強弱（2026-12-27）。抓長期歷史資料到暫存資料夾（OUTDIR，預設 out/），不放進 repo。
需要的網站（使用者 2026-12-27 允許）：query1.finance.yahoo.com、data.bis.org、sdmx.oecd.org、www.policyuncertainty.com、app2.msci.com。
用法：OUTDIR=… python research/world_2026_12/fetch.py GROUP
"""
import csv, io, json, os, re, signal, sys, time, urllib.parse, urllib.request, zipfile
from datetime import date, datetime, timezone

G = sys.argv[1]
OUT = os.path.join(os.environ.get("OUTDIR", "out"), G)
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
      "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9"}
MAN = {"group": G, "files": {}, "errors": {}, "started": datetime.now(timezone.utc).isoformat()}
T0 = time.time()


def dump():
    MAN["min"] = round((time.time() - T0) / 60, 1)
    json.dump(MAN, open(os.path.join(OUT, "_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def err(k, e):
    MAN["errors"][k] = repr(e)[:300]; print("ERR", k, repr(e)[:200], flush=True); dump()


def _al(s, f):
    raise TimeoutError("hard timeout")


signal.signal(signal.SIGALRM, _al)


def get(url, headers=None, timeout=40, tries=3, hard=120, data=None):
    h = dict(UA); h.update(headers or {})
    for k in range(tries):
        signal.alarm(hard)
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout).read()
            signal.alarm(0); return r
        except Exception:  # noqa
            signal.alarm(0)
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


def raw(name, b):
    open(os.path.join(OUT, name), "wb").write(b)
    MAN["files"][name] = {"bytes": len(b)}; print(name, len(b), flush=True); dump()


def save(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    MAN["files"][name] = {"rows": len(rows), "first": rows[0][0] if rows else None, "last": rows[-1][0] if rows else None}
    print(name, MAN["files"][name], flush=True); dump()


ETF = """EWJ EWT EWY EWH EWS EWM EWA EWC EWG EWU EWQ EWL EWI EWP EWN EWD EWO EWK EWW EWZ EZA FXI MCHI ASHR KWEB INDA EPI INDY
TUR EIDO THD VNM EPOL ECH EIS KSA UAE QAT ARGT GREK EPHE ENZL NORW EDEN EFNL EIRL EPU GXG
SPY QQQ DIA IWM SMH SOXX XLK EFA EEM VGK EZU ACWI VT VEA VWO VXUS ACWX AAXJ ILF DXJ HEWJ HEDJ HEWG
GLD SLV TLT IEF SHY BIL TIP LQD HYG EMB UUP DBC USO CPER VNQ SHV AGG
SSO QLD EZJ KORU YINN INDL USD EURL""".split()
IDX = """^GSPC ^IXIC ^NDX ^DJI ^RUT ^SOX ^N225 1306.T ^KS11 ^KS200 ^KQ11 ^HSI ^HSCE 000001.SS 399001.SZ 000300.SS ^TWII ^TWOII ^STI ^KLSE ^JKSE
^SET.BK PSEI.PS ^BSESN ^NSEI ^AXJO ^AORD ^NZ50 ^GDAXI ^FTSE ^FCHI ^STOXX50E ^STOXX ^SSMI ^AEX ^IBEX FTSEMIB.MI ^OMX ^OMXC25 ^OMXH25 ^BFX ^ATX
WIG20.WA XU100.IS TA35.TA ^TASI.SR ^BVSP ^MXX ^MERV ^GSPTSE ^IPSA ^J203.JO ^VIX ^TNX ^IRX""".split()
FX = """TWD=X JPY=X KRW=X CNY=X HKD=X SGD=X INR=X MYR=X THB=X IDR=X PHP=X VND=X AUDUSD=X NZDUSD=X EURUSD=X GBPUSD=X CHF=X SEK=X NOK=X DKK=X
CAD=X MXN=X BRL=X ZAR=X TRY=X ILS=X PLN=X CLP=X DX-Y.NYB GC=F CL=F HG=F ES=F NQ=F NKD=F""".split()
TW = """0050 006208 00631L 00632R 00646 00647L 00662 00670L 00668 00852L 00830 00757 00762 00770 00858 00924 00645 00640L 00657 00658L 00661 00949 00951 00954 00955 00956
00660 00709 00652 00653L 0061 006205 006206 006207 00636 00637L 00633L 00639 00643 00650L 00655L 00665L 00700 00703 00739 00743 00752 00753L 00783 00877 00887
00885 00735 00911 00635U 00708L 00738U 00642U 00682U 00683L 00706L 00712 00728""".split()
TWO = "00679B 00687B 00697B 00719B 00864B 00865B 00795B 00680L 00688L 00886".split()


def yahoo(sym, meta=False):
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
    return [rows[d] for d in sorted(rows)], divs, r.get("meta") or {}


def run_y(syms, suf=""):
    metas = {}
    for s in syms:
        try:
            rows, divs, m = yahoo(s + suf)
            n = re.sub(r"[^A-Za-z0-9]", "_", s).strip("_")
            fmt = lambda x: "" if x is None else f"{x:.8g}"
            save(f"{n}.csv", ["date", "open", "high", "low", "close", "adj", "vol"], [[r[0]] + [fmt(x) for x in r[1:]] for r in rows])
            if divs:
                save(f"{n}_div.csv", ["date", "div"], divs)
            metas[s] = {k: m.get(k) for k in ("longName", "shortName", "currency", "instrumentType", "firstTradeDate", "regularMarketPrice")}
        except Exception as e:  # noqa
            err(s, e)
        time.sleep(0.4)
    json.dump(metas, open(os.path.join(OUT, "_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def many(tab, **kw):
    for name, urls in tab.items():
        for u in ([urls] if isinstance(urls, str) else urls):
            try:
                b = get(u, **kw)
                raw(name, b); break
            except Exception as e:  # noqa
                err(f"{name} {u[-90:]}", e)
            time.sleep(1)


def bis():
    many({f"{k}.zip": f"https://data.bis.org/static/bulk/{k}_csv_col.zip" for k in ("WS_CBPOL", "WS_EER", "WS_XRU", "WS_LONG_CPI")}, hard=300, timeout=90)


def oecd():
    b = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,"
    many({
        "cli.csv": [b + "DSD_STES@DF_CLI,/.M.LI+BCICP+CCICP...AA...H?startPeriod=1960-01&dimensionAtObservation=AllDimensions&format=csvfile",
                    b + "DSD_STES@DF_CLI,4.1/.M.LI...AA...H?startPeriod=1960-01&dimensionAtObservation=AllDimensions&format=csvfile",
                    b + "DSD_STES@DF_CLI/.M.LI.......?startPeriod=1960-01&format=csvfile"],
        "finmark.csv": [b + "DSD_STES@DF_FINMARK,/.M.IRLT+IR3TIB+IRSTCI......?startPeriod=1960-01&dimensionAtObservation=AllDimensions&format=csvfile",
                        b + "DSD_STES@DF_FINMARK,4.0/.M.IRLT+IR3TIB+IRSTCI.PA.....?startPeriod=1960-01&dimensionAtObservation=AllDimensions&format=csvfile"],
    }, hard=300, timeout=120)


def epu():
    p = "https://www.policyuncertainty.com/media/"
    many({"epu_all.xlsx": p + "All_Country_Data.xlsx"})


MS = dict(USA="984000", Canada="912400", Australia="903600", Austria="904000", Belgium="905600", Denmark="920800", Finland="924600", France="925000",
          Germany="928000", HongKong="934400", Ireland="937200", Italy="938000", Japan="939200", Netherlands="952800", NewZealand="955400", Norway="957800",
          Portugal="962000", Singapore="970200", Spain="972400", Sweden="975200", Switzerland="975600", UK="982600", Israel="937600", Argentina="903200",
          Brazil="907600", Chile="915200", China="302400", Colombia="917000", Czech="920300", Egypt="981800", Greece="930000", Hungary="934800", India="935600",
          Indonesia="936000", Korea="941000", Malaysia="945800", Mexico="948400", Peru="960400", Philippines="960800", Poland="961600", SouthAfrica="971000",
          Taiwan="915800", Thailand="976400", Turkey="979200", Vietnam="970400", World="990100", EAFE="990300", EM="891800", ACWI="892400")


def msci():
    for nm, code in MS.items():
        for v in ("STRD", "GRTR"):
            u = ("https://app2.msci.com/products/service/index/indexmaster/getLevelDataForGraph?currency_symbol=USD"
                 f"&index_variant={v}&start_date=19970101&end_date={date.today():%Y%m%d}&data_frequency=END_OF_MONTH&index_codes={code}")
            try:
                j = json.loads(get(u))
                L = j["indexes"]["INDEX_LEVELS"]
                save(f"{nm}_{v}.csv", ["date", "level"], [[str(x["calc_date"]), x["level_eod"]] for x in L])
            except Exception as e:  # noqa
                err(f"{nm} {v}", e)
            time.sleep(0.5)


GROUPS = {"etf": lambda: run_y(ETF), "idx": lambda: run_y(IDX), "fx": lambda: run_y(FX), "tw": lambda: run_y(TW, ".TW"), "two": lambda: run_y(TWO, ".TWO"),
          "bis": bis, "oecd": oecd, "epu": epu, "msci": msci}
if __name__ == "__main__":
    dump()
    try:
        GROUPS[G]()
    except Exception as e:  # noqa
        err("group", e)
    MAN["finished"] = datetime.now(timezone.utc).isoformat(); dump()
    print("檔案", len(MAN["files"]), "錯誤", len(MAN["errors"]))
