"""各週期（15分／30分／60分／日K）型態勝率與期望值排行。純本機計算，不連網。

資料（越長越好，能併就併）：
  台指 15m：data/bars（期交所每筆成交合成，repo 開始累積起）
  台指 30m／60m：由 15m 合成（日盤 08:45、夜盤 15:00 起算）
  台指 日K：data/hist/tx_1d.csv（期交所每日行情，一般交易時段、成交量最大月份）
  小那 15m：data/nq_bars ＋ data/hist/nq_15m.csv
  小那 30m：data/hist/nq_30m.csv ＋ 15m 合成
  小那 60m：data/nq_1h_hist.csv ＋ data/hist/nq_60m.csv ＋ 15m 合成
  小那 日K：data/hist/nq_1d.csv（NQ=F）

型態：analyze.det 同一套條件（做空版價格翻轉），「這根成立、前一根沒成立」才算一筆訊號（和 analyze.scan 相同）。
「跳空」只認每個盤別的第一根（日K 每根都是）；「糾結後噴出」排除盤別第一根（日K 不排除）。
交易規則：訊號K收盤進場；停損＝訊號K最低（做空最高）再多 0.3×ATR14；先碰停損 −1R，先碰 +2R 出場，
最多持有 16 根K，到期以收盤價出場（同一根同時碰兩邊算停損）。勝＝R>0。沒扣手續費與滑價。

用法：python tools/tf_study.py   → data/research/tf_signals.csv、data/research/tf_report.md
"""
import csv, os, sys
from collections import defaultdict
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import analyze, fetch  # noqa: E402

HIST = os.path.join(ROOT, "data", "hist")
OUTD = os.path.join(ROOT, "data", "research")
FWD = 16
TARGET = 2.0
MIN_N = 30


def rd(path, daily=False, sym=""):
    out = []
    if not os.path.exists(path):
        return out
    for r in csv.DictReader(open(path, newline="")):
        t = r["time"]
        out.append({"t": t, "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"]),
                    "v": int(float(r["volume"] or 0)), "m": r.get("symbol") or r.get("contract") or sym, "s": r.get("session") or "day"})
    return out


def merge(*lists):
    """同一時間以後面清單的為準。"""
    d = {}
    for lst in lists:
        for b in lst:
            d[b["t"]] = dict(b)
    return [d[k] for k in sorted(d)]


def agg(bars, key):
    out = {}
    for b in bars:
        k = key(b)
        o = out.get(k)
        if o is None:
            out[k] = {"t": k, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "m": b["m"], "s": b["s"]}
        else:
            o["h"] = max(o["h"], b["h"]); o["l"] = min(o["l"], b["l"]); o["c"] = b["c"]; o["v"] += b["v"]
    return [out[k] for k in sorted(out)]


def tx_key(minutes):
    def f(b):
        dt = datetime.strptime(b["t"], "%Y-%m-%d %H:%M")
        if b["s"] == "day":
            base = dt.replace(hour=8, minute=45)
        else:
            base = dt.replace(hour=15, minute=0) if dt.hour >= 15 else (dt - timedelta(days=1)).replace(hour=15, minute=0)
        k = base + timedelta(minutes=minutes * int((dt - base).total_seconds() // (minutes * 60)))
        return k.strftime("%Y-%m-%d %H:%M")
    return f


def clock_key(minutes):
    def f(b):
        dt = datetime.strptime(b["t"], "%Y-%m-%d %H:%M")
        return dt.replace(minute=dt.minute // minutes * minutes if minutes < 60 else 0).strftime("%Y-%m-%d %H:%M")
    return f


def drop_zero(bars):
    """Yahoo 偶爾有量為 0 的零星點（如整點即時點），會讓量的條件失真，去掉。"""
    return [b for b in bars if b["v"] > 0]


def first_flags(bars, market, daily, minutes):
    """每根是否為盤別第一根。"""
    if daily:
        return [True] * len(bars)
    fl = []
    for i, b in enumerate(bars):
        if market == "tx":
            fl.append(b["t"][-5:] in ("08:45", "15:00"))
        else:  # CME：和前一根相隔超過 45 分鐘（每日休市／週末）就是新盤別第一根
            if i == 0:
                fl.append(True)
            else:
                gap = (datetime.strptime(b["t"], "%Y-%m-%d %H:%M") - datetime.strptime(bars[i - 1]["t"], "%Y-%m-%d %H:%M")).total_seconds()
                fl.append(gap > (minutes + 30) * 60)  # CME 每日休市 1 小時，週末更久
    return fl


def with_tags(bars, first):
    """analyze.det 用 t 的末五碼判斷盤別第一根。給「跳空」用的版本：第一根結尾改成 08:45，其餘改成 00:01。
    給其他型態用的版本：日K 一律不是第一根（讓糾結後噴出可以成立）。"""
    g, o = [], []
    for b, f in zip(bars, first):
        x = dict(b); x["t"] = "x 08:45" if f else "x 00:01"; g.append(x)
        y = dict(b); y["t"] = "x 00:01" if f else "x 00:02"; o.append(y)
    return g, o


SCALE_LITS = ["0.0003", "0.0005", "0.0008", "0.0015", "0.003", "0.008", "0.25"]


def make_scaled_det(sc):
    """analyze.det 裡用「價格百分比」寫死的門檻（拉回不破 0.08%、糾結 <0.25%、急殺 0.8% …）是照 15 分K 調的。
    這裡產生一個把這些門檻乘上 sc 的版本（sc＝該週期 ATR% ÷ 同市場 15 分K ATR% 的中位數），其他條件不動。"""
    import inspect, re
    src = inspect.getsource(analyze.det)
    pat = r"(?<![\w.])(" + "|".join(re.escape(x) for x in SCALE_LITS) + r")(?![\d])"
    src = re.sub(pat, r"(\1 * _SC)", src).replace("def det(", "def det_scaled(", 1)
    ns = dict(vars(analyze)); ns["_SC"] = sc
    exec(src, ns)
    return ns["det_scaled"]


def atr_pct_median(bars):
    xs = sorted(atr14(bars, i) / bars[i]["c"] for i in range(20, len(bars)) if bars[i]["c"])
    return xs[len(xs) // 2] if xs else None


def atr14(b, i):
    if i < 15:
        return None
    return sum(max(b[k]["h"] - b[k]["l"], abs(b[k]["h"] - b[k - 1]["c"]), abs(b[k]["l"] - b[k - 1]["c"])) for k in range(i - 13, i + 1)) / 14


def simulate(b, i, sg, stop):
    ent = b[i]["c"]
    risk = abs(ent - stop)
    if risk <= 0:
        return None
    for k in range(i + 1, min(len(b), i + 1 + FWD)):
        x = b[k]
        adv = (x["h"] - ent) if sg == 1 else (ent - x["l"])
        bad = (x["l"] <= stop) if sg == 1 else (x["h"] >= stop)
        if bad:
            return -1.0, k - i, risk
        if adv >= TARGET * risk:
            return TARGET, k - i, risk
    if i + FWD >= len(b):
        return None
    return round((b[i + FWD]["c"] - ent) * sg / risk, 3), FWD, risk


def run(market, tf, bars, daily=False, det=None, variant="原始門檻"):
    det = det or analyze.det
    bars = fetch.add_ma([dict(x) for x in bars])
    first = first_flags(bars, market, daily, {"15分": 15, "30分": 30, "60分": 60}.get(tf, 1440))
    gtag, otag = with_tags(bars, first)
    sides = {1: (gtag, otag), -1: (analyze.mirror(gtag), analyze.mirror(otag))}
    rows = []
    for li, (long_n, short_n, key) in enumerate(analyze.PAIRS):
        for sg in (1, -1):
            g, o = sides[sg]
            s = analyze.S(g if key == "gap" else o)
            prev = False
            for K in range(250, len(bars)):
                try:
                    r = det(key, s, K)
                    ok = bool(r) and all(r.values())
                except (TypeError, ValueError, IndexError, ZeroDivisionError):
                    ok = False
                if ok and not prev:
                    atr = atr14(bars, K)
                    buf = 0.3 * atr if atr else 0
                    stop = bars[K]["l"] - buf if sg == 1 else bars[K]["h"] + buf
                    res = simulate(bars, K, sg, stop)
                    if res:
                        m60, m60p = bars[K]["ma60"], bars[K - 3]["ma60"]
                        trend = (1 if bars[K]["c"] > m60 and m60 > m60p else -1 if bars[K]["c"] < m60 and m60 < m60p else 0)
                        rows.append({"variant": variant, "market": market, "tf": tf, "t": bars[K]["t"], "side": "多" if sg == 1 else "空",
                                     "pattern": long_n if sg == 1 else short_n, "r": res[0], "bars": res[1],
                                     "riskPts": round(res[2], 2), "with60": trend == sg})
                prev = ok
    span = (bars[250]["t"] if len(bars) > 250 else "", bars[-1]["t"], len(bars))
    return rows, span


def load_sets():
    sets = []
    # 台指
    tx15 = fetch.load_all_15m()
    sets.append(("tx", "15分", tx15, False))
    sets.append(("tx", "30分", agg(tx15, tx_key(30)), False))
    sets.append(("tx", "60分", agg(tx15, tx_key(60)), False))
    sets.append(("tx", "日K", rd(os.path.join(HIST, "tx_1d.csv"), sym="TX"), True))
    # 小那
    import nq
    arch = nq.load_archive()
    y15 = drop_zero(rd(os.path.join(HIST, "nq_15m.csv"), sym="MNQ=F"))
    n15 = merge(y15, arch)
    y30 = drop_zero(rd(os.path.join(HIST, "nq_30m.csv"), sym="MNQ=F"))
    n30 = merge(y30, agg(arch, clock_key(30)))
    h1 = drop_zero(rd(os.path.join(ROOT, "data", "nq_1h_hist.csv")))
    h1 = [b for b in h1 if b["t"][-2:] == "00"]
    y60 = drop_zero(rd(os.path.join(HIST, "nq_60m.csv"), sym="MNQ=F"))
    n60 = merge(h1, y60, agg(arch, clock_key(60)))
    sets.append(("nq", "15分", n15, False))
    sets.append(("nq", "30分", n30, False))
    sets.append(("nq", "60分", n60, False))
    sets.append(("nq", "日K", drop_zero(rd(os.path.join(HIST, "nq_1d.csv"), sym="NQ=F")), True))
    return sets


def stats(rs):
    n = len(rs)
    if not n:
        return None
    w = sum(1 for r in rs if r["r"] > 0)
    ev = sum(r["r"] for r in rs) / n
    h = n // 2
    a = sum(r["r"] for r in rs[:h]) / h if h else 0
    b = sum(r["r"] for r in rs[h:]) / (n - h)
    pts = sum(r["r"] * r["riskPts"] for r in rs) / n
    sd = (sum((r["r"] - ev) ** 2 for r in rs) / (n - 1)) ** 0.5 if n > 1 else 0
    return {"n": n, "win": w / n, "ev": ev, "a": a, "b": b, "pts": pts, "ci": 1.96 * sd / n ** 0.5 if n > 1 else 9}


def tag(st):
    if st["n"] < MIN_N:
        return "樣本少"
    if st["ev"] - st["ci"] > 0:
        return "★顯著賺"
    if st["ev"] + st["ci"] < 0:
        return "★顯著賠"
    if (st["a"] > 0) == (st["b"] > 0):
        return "✓穩定" + ("賺" if st["ev"] > 0 else "賠")
    return "前後不一"


def report(all_rows, spans, scaled=None):
    NAME = {"tx": "台指期（TX 近月）", "nq": "微型那斯達克（MNQ／NQ）"}
    if scaled:
        md = ["\n---\n", "# 附錄：門檻依波動放大的版本（30分／60分／日K）", "",
              "交易日誌的型態裡有幾個用「價格百分比」寫死的門檻（拉回不破20MA 容許 0.08%／0.3%、均線糾結 <0.25%、急殺跌幅 ≥0.8%、回測 240MA 0.15% 等），"
              "這些是照 15 分K 的波動調的。大週期一根K的波動大很多，原門檻會讓這些型態很少成立。"
              "這個版本把這些門檻乘上「該週期 ATR% ÷ 同市場 15 分K ATR%」（中位數），其他條件（量、K棒形狀、均線順序）不動。",
              "放大倍數：" + "、".join(f"{'台指' if m == 'tx' else '小那'}{tf} ×{v}" for (m, tf), v in scaled.items()), ""]
        return _tables(md, all_rows, spans, NAME)
    md = ["# 各週期型態勝率與期望值排行", "",
          "規則：訊號K收盤進場；停損＝訊號K最低（空單最高）外加 0.3×ATR14；先碰停損 −1R、先碰 +2R 出場，最多抱 16 根K、到期收盤出場；同一根兩邊都碰算停損。",
          "勝率＝R>0 的比例；期望值＝每筆平均 R（1R＝進場到停損的距離）；點數＝平均每筆賺賠點數。沒扣手續費、滑價。",
          f"排序：筆數 ≥ {MIN_N} 的先列、再按期望值。筆數 < {MIN_N} 標「樣本少」；「★顯著」＝期望值的 95% 信賴區間整段在 0 的同一邊；"
          "「✓穩定」＝不顯著但資料前半段、後半段的平均R同號；「±」＝期望值的 95% 信賴區間半寬；「順60MA」＝只算收盤和 60MA 斜率都順著做單方向的訊號。",
          "盈虧兩平勝率：2R 停利、1R 停損時約 33%（有時間出場會略有不同），看期望值比看勝率準。", ""]
    return _tables(md, all_rows, spans, NAME)


def _pooled(md, all_rows, NAME):
    md.append("\n## 四個週期合計（同一型態把 15分／30分／60分／日K 的訊號加在一起，樣本較多）\n")
    for m in ("tx", "nq"):
        g = defaultdict(list)
        for r in sorted((r for r in all_rows if r["market"] == m), key=lambda r: r["t"]):
            g[r["side"] + "｜" + r["pattern"]].append(r)
        tbl = sorted(((k, stats(v)) for k, v in g.items()), key=lambda x: (x[1]["n"] >= MIN_N, x[1]["ev"]), reverse=True)
        md.append(f"\n### {NAME[m]}\n")
        md.append("| # | 型態 | 筆數 | 勝率 | 期望值R | ± | 各週期筆數（15／30／60／日） | 判讀 |")
        md.append("|---|---|---|---|---|---|---|---|")
        for i, (k, st) in enumerate(tbl, 1):
            per = "／".join(str(sum(1 for r in g[k] if r["tf"] == tf)) for tf in ("15分", "30分", "60分", "日K"))
            md.append(f"| {i} | {k} | {st['n']} | {st['win']:.0%} | {st['ev']:+.2f} | {st['ci']:.2f} | {per} | {tag(st)} |")


def _tables(md, all_rows, spans, NAME):
    if not any(l.startswith("# 附錄") for l in md):
        _pooled(md, all_rows, NAME)
    for m in ("tx", "nq"):
        md.append(f"\n## {NAME[m]}\n")
        for tf in ("15分", "30分", "60分", "日K"):
            rs = [r for r in all_rows if r["market"] == m and r["tf"] == tf]
            sp = spans.get((m, tf))
            if not sp:
                continue
            tot = stats(rs)
            md.append(f"\n### {tf}（{sp[0]} ~ {sp[1]}，{sp[2]} 根K，訊號 {len(rs)} 筆" +
                      (f"，整體勝率 {tot['win']:.0%}、期望值 {tot['ev']:+.2f}R" if tot else "") + "）\n")
            if not rs:
                md.append("沒有訊號。")
                continue
            g = defaultdict(list)
            for r in rs:
                g[r["side"] + "｜" + r["pattern"]].append(r)
            tbl = []
            for k, lst in g.items():
                st = stats(lst)
                ws = stats([r for r in lst if r["with60"]])
                tbl.append((k, st, ws))
            tbl.sort(key=lambda x: (x[1]["n"] >= MIN_N, x[1]["ev"]), reverse=True)
            md.append("| # | 型態 | 筆數 | 勝率 | 期望值R | ± | 平均點數 | 前半R | 後半R | 判讀 | 順60MA 筆數／勝率／R |")
            md.append("|---|---|---|---|---|---|---|---|---|---|---|")
            for i, (k, st, ws) in enumerate(tbl, 1):
                wtxt = f"{ws['n']}／{ws['win']:.0%}／{ws['ev']:+.2f}" if ws else "—"
                md.append(f"| {i} | {k} | {st['n']} | {st['win']:.0%} | {st['ev']:+.2f} | {st['ci']:.2f} | {st['pts']:+.0f} | {st['a']:+.2f} | {st['b']:+.2f} | {tag(st)} | {wtxt} |")
            missing = [(("多｜" + a), ("空｜" + b)) for a, b, _ in analyze.PAIRS]
            none = [x for pair in missing for x in pair if x not in g]
            if none:
                md.append(f"\n期間內沒出現：{'、'.join(none)}")
    return "\n".join(md) + "\n"


def write_summary(all_rows, spans):
    """給儀表板用的摘要：每個（市場、週期、門檻版本、型態）一列；週期「合計」＝四個週期加總（只用原始門檻）。"""
    MK = {"tx": "台指", "nq": "小那"}
    out = []
    groups = defaultdict(list)
    for r in all_rows:
        v = "原始" if r["variant"] == "原始門檻" else "放大"
        groups[(r["market"], r["tf"], v, r["side"], r["pattern"])].append(r)
        if v == "原始":
            groups[(r["market"], "合計", v, r["side"], r["pattern"])].append(r)
    for (m, tf, v, sd, pt), lst in groups.items():
        lst = sorted(lst, key=lambda r: r["t"])
        st = stats(lst); ws = stats([r for r in lst if r["with60"]])
        out.append({"key": f"{m}|{tf}|{v}|{sd}|{pt}", "market": MK[m], "tf": tf, "variant": v, "side": sd, "pattern": pt,
                    "n": st["n"], "win": round(st["win"] * 100), "ev": round(st["ev"], 2), "ci": round(min(st["ci"], 9), 2),
                    "pts": round(st["pts"]), "ev_first": round(st["a"], 2), "ev_second": round(st["b"], 2), "verdict": tag(st),
                    "with_n": ws["n"] if ws else 0, "with_win": round(ws["win"] * 100) if ws else "", "with_ev": round(ws["ev"], 2) if ws else ""})
    out.sort(key=lambda x: x["key"])
    with open(os.path.join(OUTD, "tf_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    cov = []
    for (m, tf), sp in spans.items():
        rs = [r for r in all_rows if r["market"] == m and r["tf"] == tf and r["variant"] == "原始門檻"]
        st = stats(rs)
        cov.append({"key": f"{MK[m]}|{tf}", "market": MK[m], "tf": tf, "from": sp[0][:10], "to": sp[1][:10], "bars": sp[2],
                    "signals": len(rs), "win": round(st["win"] * 100), "ev": round(st["ev"], 2)})
    with open(os.path.join(OUTD, "tf_coverage.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0].keys())); w.writeheader(); w.writerows(cov)


def main():
    all_rows, spans, scales = [], {}, {}
    base = {}
    for m, tf, bars, daily in load_sets():
        if len(bars) < 300:
            print(m, tf, "資料不足", len(bars))
            continue
        ap = atr_pct_median(bars)
        if tf == "15分":
            base[m] = ap
        rows, sp = run(m, tf, bars, daily)
        all_rows += rows
        spans[(m, tf)] = sp
        print(m, tf, sp, len(rows), "筆", flush=True)
        if tf != "15分" and base.get(m):
            sc = round(ap / base[m], 2)
            scales[(m, tf)] = sc
            rows, _ = run(m, tf, bars, daily, make_scaled_det(sc), f"門檻×{sc}")
            all_rows += rows
            print(m, tf, f"門檻×{sc}", len(rows), "筆", flush=True)
    os.makedirs(OUTD, exist_ok=True)
    with open(os.path.join(OUTD, "tf_signals.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys())); w.writeheader(); w.writerows(all_rows)
    md = report([r for r in all_rows if r["variant"] == "原始門檻"], spans)
    md += report([r for r in all_rows if r["variant"] != "原始門檻"], {k: v for k, v in spans.items() if k in scales},
                 scaled=scales)
    open(os.path.join(OUTD, "tf_report.md"), "w").write(md)
    write_summary(all_rows, spans)


if __name__ == "__main__":
    main()
