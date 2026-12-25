"""
外資期貨淨未平倉方向濾網（台指）。

研究（tools/trend_flow.py、tools/flow_robust.py，2018/6～2026/12 台指日K）：
外資「5 日淨部位變化」超過近 60 日標準差 1.5 倍以上時，順著方向做（大增做多、大減做空），
之後幾天到幾週的報酬明顯好過隨便進場，門檻越極端越強、多空對稱。
但只有約 8.5 年資料，只算訊號第一天時效果變弱，所以這裡只當「方向濾網」，不當自動進場訊號。

定義：
  淨部位（大台口數）＝外資 台指期(TX) 多單未平倉 − 空單未平倉 ＋ 小台(MTX) 的 1/4
  z ＝（今天淨部位 − 5 個交易日前）÷ 前 60 個交易日「5 日變化」的標準差（不含今天）
  z ≥ +1.5 → 偏多（大增）；z ≤ −1.5 → 偏空（大減）；1.0～1.5 → 偏多／偏空（弱）；其他 → 中性
  資料是收盤後（約 15:00）才公布，對應「下一個日盤」。

資料：data/foreign.csv（每天一列，累積保存）。第一次從 data/hist/inst_fm.csv（FinMind 歷史）建立。
每次執行：FinMind 免費 API 抓最近一段補上；FinMind 還沒有的最新一天用期交所開放資料 API（openapi.taifex.com.tw，數字完全一樣，只有最新一天）；
兩個都抓不到才抓期交所網頁「三大法人-區分各期貨契約」（2026/12/25 起網頁擋自動抓取）。
輸出：data/foreign.json，fetch.py／intraday.py 會把它放進 latest.json／intraday.json 的 "foreign" 欄位。
測試：python tests/test_foreign.py
"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
CSV_P = os.path.join(DATA, "foreign.csv")
JSON_P = os.path.join(DATA, "foreign.json")
SEED = os.path.join(DATA, "hist", "inst_fm.csv")
COLS = ["date", "tx_long", "tx_short", "mtx_long", "mtx_short", "net"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
STRONG, WEAK, LOOK, WIN = 1.5, 1.0, 5, 60
THRESH = f"≥+{STRONG} 偏多、≤−{STRONG} 偏空、±{WEAK}～{STRONG} 弱"


def net_of(r):
    return (r["tx_long"] - r["tx_short"]) + (r["mtx_long"] - r["mtx_short"]) / 4


def load(p=CSV_P):
    rows = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p, newline="")):
            rows[r["date"]] = {k: (r[k] if k == "date" else float(r[k])) for k in COLS}
    return rows


def save(rows, p=CSV_P):
    tmp = p + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLS)
        for d in sorted(rows):
            r = rows[d]
            w.writerow([d] + [int(r[k]) if float(r[k]).is_integer() else r[k] for k in COLS[1:]])
    os.replace(tmp, p)


def from_finmind_rows(items):
    """FinMind TaiwanFuturesInstitutionalInvestors 的列 → {date: row}（只取外資）"""
    out = {}
    for it in items:
        if it.get("institutional_investors") not in ("外資", "外資及陸資"):
            continue
        fid = it.get("futures_id")
        if fid not in ("TX", "MTX"):
            continue
        d = it["date"]
        r = out.setdefault(d, {"date": d, "tx_long": 0.0, "tx_short": 0.0, "mtx_long": 0.0, "mtx_short": 0.0})
        pre = "tx" if fid == "TX" else "mtx"
        r[pre + "_long"] = float(it["long_open_interest_balance_volume"])
        r[pre + "_short"] = float(it["short_open_interest_balance_volume"])
    for r in out.values():
        r["net"] = net_of(r)
    return out


def seed():
    if not os.path.exists(SEED):
        return {}
    return from_finmind_rows(csv.DictReader(open(SEED, newline="")))


def get(url, data=None, headers=None, timeout=40):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_finmind(start):
    got = {}
    for fid in ("TX", "MTX"):
        url = ("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesInstitutionalInvestors"
               f"&data_id={fid}&start_date={start.isoformat()}&end_date={date.today().isoformat()}")
        j = json.loads(get(url))
        if j.get("status") != 200:
            raise RuntimeError(f"FinMind {fid}: {j.get('msg')}")
        for d, r in from_finmind_rows(j.get("data", [])).items():
            g = got.setdefault(d, {"date": d, "tx_long": 0.0, "tx_short": 0.0, "mtx_long": 0.0, "mtx_short": 0.0})
            for k in ("tx_long", "tx_short", "mtx_long", "mtx_short"):
                if r[k]:
                    g[k] = r[k]
        time.sleep(1)
    # 兩個契約都要有，否則那天先不要
    out = {}
    for d, r in got.items():
        if (r["tx_long"] or r["tx_short"]) and (r["mtx_long"] or r["mtx_short"]):
            r["net"] = net_of(r); out[d] = r
    return out


def parse_taifex(txt, cid):
    """期交所 futContractsDateDown 的 CSV（big5 已解碼）→ {date: (多單未平倉, 空單未平倉)}，只取外資。"""
    rd = [r for r in csv.reader(io.StringIO(txt)) if r]
    if not rd:
        return {}
    hdr = [h.strip() for h in rd[0]]
    try:
        i_who = next(i for i, h in enumerate(hdr) if "身份" in h or "身分" in h)
        i_l = next(i for i, h in enumerate(hdr) if "未平倉" in h and "多方" in h and "口數" in h)
        i_s = next(i for i, h in enumerate(hdr) if "未平倉" in h and "空方" in h and "口數" in h)
    except StopIteration:
        raise RuntimeError(f"期交所欄位對不上：{hdr}")
    out = {}
    for r in rd[1:]:
        if len(r) <= max(i_l, i_s) or "外資" not in r[i_who] or not re.match(r"\d{4}/\d{1,2}/\d{1,2}", r[0].strip()):
            continue
        d = datetime.strptime(r[0].strip(), "%Y/%m/%d").strftime("%Y-%m-%d")
        out[d] = (float(r[i_l].replace(",", "")), float(r[i_s].replace(",", "")))
    return out


def fetch_taifex(start):
    parts = {}
    for cid in ("TXF", "MXF"):
        body = urllib.parse.urlencode({"queryStartDate": start.strftime("%Y/%m/%d"), "queryEndDate": date.today().strftime("%Y/%m/%d"),
                                       "commodityId": cid}).encode()
        raw = get("https://www.taifex.com.tw/cht/3/futContractsDateDown", data=body,
                  headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": "https://www.taifex.com.tw/cht/3/futContractsDate"})
        parts[cid] = parse_taifex(raw.decode("big5", "replace"), cid)
    out = {}
    for d in set(parts["TXF"]) & set(parts["MXF"]):
        r = {"date": d, "tx_long": parts["TXF"][d][0], "tx_short": parts["TXF"][d][1],
             "mtx_long": parts["MXF"][d][0], "mtx_short": parts["MXF"][d][1]}
        r["net"] = net_of(r); out[d] = r
    return out


OPENAPI = "https://openapi.taifex.com.tw/v1/MarketDataOfMajorInstitutionalTradersDetailsOfFuturesContractsBytheDate"


def from_openapi_rows(items):
    """期交所開放資料（只有最新一天）→ {date: row}；臺股期貨、小型臺指期貨都要有。"""
    got = {}
    for it in items:
        pre = {"臺股期貨": "tx", "小型臺指期貨": "mtx"}.get(it.get("ContractCode"))
        if not pre or not str(it.get("Item", "")).startswith("外資"):
            continue
        d = f"{it['Date'][:4]}-{it['Date'][4:6]}-{it['Date'][6:8]}"
        r = got.setdefault(d, {"date": d})
        r[pre + "_long"], r[pre + "_short"] = float(it["OpenInterest(Long)"].replace(",", "")), float(it["OpenInterest(Short)"].replace(",", ""))
    out = {d: r for d, r in got.items() if len(r) == 5}
    for r in out.values():
        r["net"] = net_of(r)
    return out


def fetch_openapi(start=None):
    return from_openapi_rows(json.loads(get(OPENAPI)))


def latest_only(rows, extra):
    """開放資料只有最新一天：剛好接在已有資料的下一個交易日才收，中間缺了別天就不收（z 是數第幾列，缺一天會算錯）。"""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import mktdays
    last = max(rows) if rows else ""
    return {d: r for d, r in extra.items() if last and d == mktdays.next_day(last)}


def label(z):
    if z is None:
        return "資料不足", "neutral"
    if z >= STRONG:
        return "偏多（外資大增）", "long"
    if z <= -STRONG:
        return "偏空（外資大減）", "short"
    if z >= WEAK:
        return "偏多（弱）", "long_weak"
    if z <= -WEAK:
        return "偏空（弱）", "short_weak"
    return "中性", "neutral"


def z_hist(rows):
    """每天的淨部位、5 日變化、z。z 用前 60 個交易日的 5 日變化算標準差（不含今天）。"""
    ds = sorted(rows)
    nv = [rows[d]["net"] for d in ds]
    hist = []
    for i in range(len(ds)):
        z = chg = sd = None
        if i >= LOOK:
            chg = nv[i] - nv[i - LOOK]
            ch = [nv[k] - nv[k - LOOK] for k in range(max(LOOK, i - WIN), i)]
            if len(ch) >= 40:
                m = sum(ch) / len(ch)
                sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** 0.5
                z = round(chg / sd, 2) if sd else None
        hist.append({"date": ds[i], "net": round(nv[i]), "chg5": None if chg is None else round(chg), "sd60": None if sd is None else round(sd), "z": z})
    return hist


def z_all(p=CSV_P):
    """全部日期的 z（signals.py 從 LIVE_START 重跑規則要用；foreign.json 的 history 只有 20 天）。"""
    return {h["date"]: h["z"] for h in z_hist(load(p)) if h["z"] is not None}


def _sd(w):
    """樣本標準差；不到 40 筆回 None。"""
    if len(w) < 40:
        return None
    m = sum(w) / len(w)
    return (sum((x - m) ** 2 for x in w) / (len(w) - 1)) ** 0.5 or None


def day_changes(rows):
    """外資淨部位的單日變化：{日期: {"chg": 比前一個交易日的變化（口，正＝回補／加多）, "sd": 前 60 個單日變化的樣本標準差（不含當天）, "k": chg ÷ sd}}。
    signals.py 的外資轉空後放空用：進場那天 k > 0.5（外資大量回補）→ 只放空 1 天（2026/12/23 起）。"""
    ds = sorted(rows)
    nv = [rows[d]["net"] for d in ds]
    ch = [b - a for a, b in zip(nv, nv[1:])]          # ch[i]＝ds[i+1] 那天的變化
    out = {}
    for i, c in enumerate(ch):
        sd = _sd(ch[max(0, i - WIN):i])
        if sd:
            out[ds[i + 1]] = {"chg": c, "sd": sd, "k": c / sd}
    return out


def next_sd(rows):
    """下一個交易日要用的標準差（最近 60 個單日變化，含最新一天）；資料不夠回 None。"""
    nv = [rows[d]["net"] for d in sorted(rows)]
    return _sd([b - a for a, b in zip(nv, nv[1:])][-WIN:])


def compute(rows):
    """回傳 foreign.json 內容。"""
    hist = z_hist(rows)
    if not hist:
        return {"error": "沒有外資資料"}
    last = hist[-1]
    text, sig = label(last["z"])
    # 連續幾天同方向（|z|≥1.5）
    run = 0
    for h in reversed(hist):
        if h["z"] is not None and ((sig == "long" and h["z"] >= STRONG) or (sig == "short" and h["z"] <= -STRONG)):
            run += 1
        else:
            break
    net = last["net"]
    pos = f"外資淨{'多' if net >= 0 else '空'} {abs(net):,} 口"
    detail = (f"{pos}，5 日{'增加' if (last['chg5'] or 0) >= 0 else '減少'} {abs(last['chg5'] or 0):,} 口" if last["z"] is not None else pos)
    zs = f"z {last['z']:+.2f}（{THRESH}）｜" if last["z"] is not None else ""
    return {
        "date": last["date"],
        "appliesTo": "下一個日盤（資料約 15:00 公布）",
        "net": net, "chg5": last["chg5"], "sd60": last["sd60"], "z": last["z"],
        "signal": sig, "text": f"{text}｜{zs}{detail}" + (f"，已連續 {run} 天" if run > 1 else ""),
        "thresholds": {"long": STRONG, "short": -STRONG, "weak": WEAK},
        "runDays": run,
        "rule": "z＝5 日淨部位變化 ÷ 前 60 個交易日 5 日變化的標準差；z ≥ +1.5 偏多（只做多）、z ≤ −1.5 偏空（只做空）、±1.0～1.5 弱、其他中性；淨部位＝外資台指期＋小台/4 的多空未平倉淨額",
        "evidence": "2018/6～2026/12 回測：|z|≥1.5 順向進場比隨便進場多約 +0.26～0.32R，持有 5～20 天效果更大；只有約 8.5 年資料，只算訊號第一天時效果變弱，當方向濾網用",
        "history": hist[-20:],
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def attach(snap, p=JSON_P):
    """把 foreign.json 放進 snapshot（latest.json／intraday.json）。沒有檔案就不動。"""
    try:
        j = json.load(open(p))
    except Exception:
        return snap
    j = dict(j); j.pop("history", None)
    snap["foreign"] = j
    return snap


def main():
    os.makedirs(DATA, exist_ok=True)
    rows = load()
    if not rows:
        rows = seed()
        print("從歷史建立", len(rows), "天")
    last = max(rows) if rows else "2018-06-01"
    start = datetime.strptime(last, "%Y-%m-%d").date() - timedelta(days=10)
    new, errs = {}, []
    for name, fn in (("FinMind", fetch_finmind), ("期交所開放資料", lambda s: latest_only({**rows, **new}, fetch_openapi())), ("期交所", fetch_taifex)):
        if name == "期交所" and (new or not errs):
            continue
        try:
            got = fn(start)
            if got:
                print(name, "取得", len(got), "天，最新", max(got))
            new = {**got, **new}
        except Exception as e:  # noqa
            errs.append(f"{name}: {e!r}"[:300])
    rows.update(new)
    if not rows:
        print("沒有資料", errs); sys.exit(1)
    save(rows)
    out = compute(rows)
    if errs:
        out["errors"] = errs
    json.dump(out, open(JSON_P, "w"), ensure_ascii=False, indent=1)
    print(out.get("text"), errs or "")


if __name__ == "__main__":
    main()
