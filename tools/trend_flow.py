"""趨勢濾網、外資期貨部位：和「隨便進場」比，有沒有超額報酬。純本機計算，不連網。

A. 趨勢濾網（台指日K、小那日K、小那60分；台指60分太短不算）
   條件（做多版；做空版全部反過來）：
     60MA順勢   收盤 > 60MA 且 60MA 比 3 根前高（repo 判斷1小時方向用的同一個定義）
     站上200MA  收盤 > 200MA
     20MA>60MA  20MA 在 60MA 之上
     20根動能   收盤 > 20 根前收盤
     60根動能   收盤 > 60 根前收盤
     均線多排   5MA > 20MA > 60MA
   三種看法：
     濾網：條件成立的每一根K都進場（固定出場），平均R 減掉「每一根K都進場」的平均R ＝ 濾網的超額R。
     轉折進場：條件「剛變成成立」那一根進場（固定出場），同樣減基準。
     順勢抱單：條件剛成立進場，停損 2 ATR，條件不成立就收盤出場（最多 250 根）；
               基準＝每一根K隨便進場、抱一樣多根、一樣 2 ATR 當 1R 的平均。
   固定出場＝pattern_rank 同一套：停損在最近3根極值外 0.3 ATR，+2R 停利，最多 16 根。
   一致性：日K 以「年」、60分K 以「季」分段，看有幾段的超額R > 0。
   另外：把 pattern_rank 的型態訊號分成「順60MA」「不順」，各自扣掉同條件下隨便進場的基準。

B. 外資期貨淨未平倉（台指日K，需要 data/hist/inst_fut.csv）
   外資淨未平倉（口）＝台指期 + 小台/4。資料是收盤後才公布，所以一律「隔天開盤」進場。
   訊號：淨多單（>0）、淨部位 1 日增加、5 日增加、5 日增加超過近 60 日標準差（大增）。做空版反過來。

用法：python tools/trend_flow.py → data/research/trend_summary.csv、trend_report.md（有外資資料時另含 flow）
"""
import csv, os, sys
from collections import defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import fetch  # noqa: E402
import tf_study as T  # noqa: E402

OUTD = os.path.join(ROOT, "data", "research")
HIST = os.path.join(ROOT, "data", "hist")
WARM, FWD, TARGET = 250, 16, 2.0
MAXHOLD = 250


def prep(bars):
    b = fetch.add_ma([dict(x) for x in bars])
    for i in range(len(b)):
        b[i]["atr"] = T.atr14(b, i) if i >= 15 else None
    return b


def fixed_exit(b, K, sg, entry=None):
    """固定出場；entry 給 'open' 時改成下一根開盤進場（訊號K本身不算進持有）。"""
    if entry == "open":
        if K + 1 >= len(b):
            return None
        ent = b[K + 1]["o"]; start = K + 1
        atr = b[K]["atr"]
        stop = (min(x["l"] for x in b[K - 2:K + 1]) - 0.3 * atr) if sg == 1 else (max(x["h"] for x in b[K - 2:K + 1]) + 0.3 * atr)
        risk = (ent - stop) * sg
        if risk <= 0.2 * atr:          # 隔夜跳空已經跳過停損或太近：改用 1 ATR
            stop = ent - sg * atr; risk = atr
        for k in range(start, min(len(b), start + FWD)):
            x = b[k]
            bad = (x["l"] <= stop) if sg == 1 else (x["h"] >= stop)
            adv = (x["h"] - ent) if sg == 1 else (ent - x["l"])
            if bad:
                return -1.0
            if adv >= TARGET * risk:
                return TARGET
        if start + FWD - 1 >= len(b):
            return None
        return (b[start + FWD - 1]["c"] - ent) * sg / risk
    atr = b[K]["atr"]
    stop = (min(x["l"] for x in b[K - 2:K + 1]) - 0.3 * atr) if sg == 1 else (max(x["h"] for x in b[K - 2:K + 1]) + 0.3 * atr)
    r = T.simulate(b, K, sg, stop)
    return r[0] if r else None


CONDS = {
    "60MA順勢": lambda b, i: b[i]["c"] > b[i]["ma60"] and b[i]["ma60"] > b[i - 3]["ma60"],
    "站上200MA": lambda b, i: b[i]["c"] > b[i]["ma200"],
    "20MA>60MA": lambda b, i: b[i]["ma20"] > b[i]["ma60"],
    "20根動能": lambda b, i: b[i]["c"] > b[i - 20]["c"],
    "60根動能": lambda b, i: b[i]["c"] > b[i - 60]["c"],
    "均線多排": lambda b, i: b[i]["ma5"] > b[i]["ma20"] > b[i]["ma60"],
}


def cond(name, b, i, sg):
    if sg == 1:
        return CONDS[name](b, i)
    # 做空：條件整個反過來
    if name == "60MA順勢":
        return b[i]["c"] < b[i]["ma60"] and b[i]["ma60"] < b[i - 3]["ma60"]
    if name == "站上200MA":
        return b[i]["c"] < b[i]["ma200"]
    if name == "20MA>60MA":
        return b[i]["ma20"] < b[i]["ma60"]
    if name == "20根動能":
        return b[i]["c"] < b[i - 20]["c"]
    if name == "60根動能":
        return b[i]["c"] < b[i - 60]["c"]
    if name == "均線多排":
        return b[i]["ma5"] < b[i]["ma20"] < b[i]["ma60"]
    raise KeyError(name)


def period(t, daily):
    y = t[:4]
    return y if daily else f"{y}Q{(int(t[5:7]) - 1) // 3 + 1}"


def consistency(items, base_by_p, daily):
    """items: [(t, r)]；回傳（超額>0 的段數, 有效段數）。每段至少 5 筆才算。"""
    g = defaultdict(list)
    for t, r in items:
        g[period(t, daily)].append(r)
    good = tot = 0
    for p, rs in g.items():
        if len(rs) < 5 or p not in base_by_p:
            continue
        tot += 1
        good += (sum(rs) / len(rs) - base_by_p[p]) > 0
    return good, tot


def ci95(rs):
    n = len(rs)
    if n < 2:
        return 9
    m = sum(rs) / n
    return 1.96 * (sum((x - m) ** 2 for x in rs) / (n - 1)) ** 0.5 / n ** 0.5


def trend_exit(b, K, sg, name):
    ent = b[K]["c"]; risk = 2 * b[K]["atr"]; stop = ent - sg * risk
    for k in range(K + 1, min(len(b), K + 1 + MAXHOLD)):
        x = b[k]
        if (x["l"] <= stop) if sg == 1 else (x["h"] >= stop):
            return -1.0, k - K
        if not cond(name, b, k, sg):
            return (x["c"] - ent) * sg / risk, k - K
    if K + MAXHOLD >= len(b):
        return None
    k = K + MAXHOLD
    return (b[k]["c"] - ent) * sg / risk, MAXHOLD


def random_hold_base(b, sg, L, cache):
    """每一根K進場、抱 L 根、2 ATR 當 1R（不設停損）的平均R。"""
    if L in cache:
        return cache[L]
    rs = [(b[i + L]["c"] - b[i]["c"]) * sg / (2 * b[i]["atr"]) for i in range(WARM, len(b) - L)]
    cache[L] = sum(rs) / len(rs) if rs else 0
    return cache[L]


def trend_study(market, tf, bars, daily):
    b = prep(bars)
    out, extra = [], {}
    for sg in (1, -1):
        alli = [(i, fixed_exit(b, i, sg)) for i in range(WARM, len(b))]
        alli = [(i, r) for i, r in alli if r is not None]
        allr = [(b[i]["t"], r) for i, r in alli]
        base = sum(r for _, r in allr) / len(allr)
        bp = defaultdict(list)
        for t, r in allr:
            bp[period(t, daily)].append(r)
        base_by_p = {p: sum(v) / len(v) for p, v in bp.items()}
        hold_cache = {}
        for name in CONDS:
            on = [i >= WARM - 1 and cond(name, b, i, sg) for i in range(len(b))]
            # 濾網：條件成立的每一根
            f = [(b[i]["t"], r) for i, r in alli if on[i]]
            nf = [r for i, r in alli if not on[i]]
            extra[(market, tf, "多" if sg == 1 else "空", name, True)] = sum(r for _, r in f) / len(f) if f else None
            extra[(market, tf, "多" if sg == 1 else "空", name, False)] = sum(nf) / len(nf) if nf else None
            # 轉折進場
            ev_ = [(b[i]["t"], fixed_exit(b, i, sg)) for i in range(WARM, len(b)) if on[i] and not on[i - 1]]
            ev_ = [(t, r) for t, r in ev_ if r is not None]
            # 順勢抱單
            th, thb = [], []
            for i in range(WARM, len(b)):
                if on[i] and not on[i - 1]:
                    res = trend_exit(b, i, sg, name)
                    if res:
                        th.append((b[i]["t"], res[0])); thb.append(random_hold_base(b, sg, res[1], hold_cache))
            for kind, items, bl in (("濾網（每根都進）", f, None), ("轉折進場", ev_, None), ("順勢抱單", th, thb)):
                if not items:
                    continue
                rs = [r for _, r in items]
                n = len(rs); ev = sum(rs) / n
                bb = (sum(bl) / len(bl)) if bl else base
                h = n // 2
                exa = sum(rs[:h]) / h - bb if h else 0
                exb = sum(rs[h:]) / (n - h) - bb
                if bl:
                    good = tot = 0
                    g = defaultdict(list)
                    for (t, r), x in zip(items, bl):
                        g[period(t, daily)].append(r - x)
                    for v in g.values():
                        if len(v) >= 3:
                            tot += 1; good += sum(v) / len(v) > 0
                else:
                    good, tot = consistency(items, base_by_p, daily)
                out.append({"key": f"{market}|{tf}|{'多' if sg == 1 else '空'}|{name}|{kind}", "market": market, "tf": tf,
                            "side": "多" if sg == 1 else "空", "rule": name, "kind": kind, "n": n,
                            "win": round(100 * sum(1 for r in rs if r > 0) / n), "ev": round(ev, 2), "base": round(bb, 2),
                            "excess": round(ev - bb, 2), "ci": round(ci95(rs), 2) if kind != "濾網（每根都進）" else "",
                            "ex_first": round(exa, 2), "ex_second": round(exb, 2),
                            "periods_good": good, "periods": tot})
    return out, extra


def pattern_filter():
    """pattern_rank 的型態訊號：順60MA vs 不順，各自扣同條件、同方向「隨便進場」的基準（用 trend_study 的濾網基準）。"""
    p = os.path.join(OUTD, "pr_signals.csv")
    if not os.path.exists(p):
        return []
    rows = list(csv.DictReader(open(p)))
    g = defaultdict(list)
    for r in rows:
        g[(r["market"], r["tf"], r["side"], r["with60"] == "True")].append(float(r["r"]))
    return g


# ---------------- B. 外資 ----------------
def load_inst():
    p = os.path.join(HIST, "inst_fut.csv")
    if not os.path.exists(p):
        return None
    rd = list(csv.reader(open(p, newline="")))
    if len(rd) < 10:
        return None
    hdr = rd[0]
    # 欄位：日期、商品名稱、身份別、…、多空未平倉口數淨額
    try:
        i_date = 0
        i_name = next(i for i, h in enumerate(hdr) if "商品" in h)
        i_who = next(i for i, h in enumerate(hdr) if "身份" in h or "身分" in h)
        i_net = max(i for i, h in enumerate(hdr) if "未平倉" in h and "淨" in h and "口數" in h)
    except StopIteration:
        print("外資檔欄位對不上：", hdr)
        return None
    net = defaultdict(float)
    for r in rd[1:]:
        if len(r) <= i_net or "外資" not in r[i_who]:
            continue
        try:
            v = float(r[i_net].replace(",", ""))
        except ValueError:
            continue
        d = datetime.strptime(r[i_date], "%Y/%m/%d").strftime("%Y-%m-%d")
        net[d] += v / 4 if "小型" in r[i_name] else v
    return dict(net)


def _label(name, sg):
    a, b2 = name.split("／")
    if sg == 1:
        return a.split("（")[0] if "（" in b2 else a
    pre = a[:-2] if a.endswith(("增加", "大增")) else ""
    return (pre + b2) if pre else b2


def flow_study():
    net = load_inst()
    if not net:
        return []
    bars = [x for x in T.rd(os.path.join(HIST, "tx_1d.csv"), sym="TX")]
    b = prep(bars)
    days = [x["t"] for x in b]
    nv = [net.get(d) for d in days]
    sig = {}
    for i in range(len(b)):
        if i < 65 or nv[i] is None or nv[i - 1] is None or nv[i - 5] is None:
            continue
        d1 = nv[i] - nv[i - 1]; d5 = nv[i] - nv[i - 5]
        ch = [nv[k] - nv[k - 5] for k in range(i - 60, i) if nv[k] is not None and nv[k - 5] is not None]
        sd = (sum((x - sum(ch) / len(ch)) ** 2 for x in ch) / len(ch)) ** 0.5 if len(ch) > 20 else None
        z = d5 / sd if sd else 0
        sig[i] = {"淨多單／淨空單": nv[i], "1日增加／減少": d1, "5日增加／減少": d5,
                  "5日大增／大減（超過1倍標準差）": (z - 1) if z > 1 else (z + 1) if z < -1 else 0}
    out = []
    first = min(sig) if sig else None
    for sg in (1, -1):
        allr = [(b[i]["t"], fixed_exit(b, i, sg, "open")) for i in sig]
        allr = [(t, r) for t, r in allr if r is not None]
        base = sum(r for _, r in allr) / len(allr)
        bp = defaultdict(list)
        for t, r in allr:
            bp[t[:4]].append(r)
        base_by_p = {p: sum(v) / len(v) for p, v in bp.items()}
        for name in ("淨多單／淨空單", "1日增加／減少", "5日增加／減少", "5日大增／大減（超過1倍標準差）"):
            items = []
            for i, s in sig.items():
                v = s[name]
                if v is None or not (v * sg > 0):
                    continue
                r = fixed_exit(b, i, sg, "open")
                if r is not None:
                    items.append((b[i]["t"], r))
            if not items:
                continue
            rs = [r for _, r in items]; n = len(rs); ev = sum(rs) / n; h = n // 2
            good, tot = consistency(items, base_by_p, True)
            out.append({"key": f"台指|日K|{'多' if sg == 1 else '空'}|外資{name}", "market": "台指", "tf": "日K", "side": "多" if sg == 1 else "空",
                        "rule": "外資" + _label(name, sg), "kind": "隔天開盤進場",
                        "n": n, "win": round(100 * sum(1 for r in rs if r > 0) / n), "ev": round(ev, 2), "base": round(base, 2),
                        "excess": round(ev - base, 2), "ci": "", "ex_first": round(sum(rs[:h]) / h - base, 2),
                        "ex_second": round(sum(rs[h:]) / (n - h) - base, 2), "periods_good": good, "periods": tot})
    if out:
        out[0]["_span"] = (b[first]["t"], b[-1]["t"])
    return out


def equity(market, bars):
    """日K：收盤決定隔天部位。只做多＝條件成立抱多、否則空手；多空＝做多條件抱多、做空條件抱空、否則空手。
    和「一直抱多」比年化報酬、年化波動、夏普（無風險利率當 0）、最大回撤、在場時間。沒扣成本，連續月份換月價差沒調整。"""
    b = prep(bars)
    ret = [0.0] + [b[i]["c"] / b[i - 1]["c"] - 1 for i in range(1, len(b))]

    def st(pos, name, mode):
        rs = [pos[i - 1] * ret[i] for i in range(WARM + 1, len(b))]
        n = len(rs); m = sum(rs) / n
        sd = (sum((x - m) ** 2 for x in rs) / (n - 1)) ** 0.5
        eq = peak = 1.0; mdd = 0.0
        for x in rs:
            eq *= 1 + x; peak = max(peak, eq); mdd = min(mdd, eq / peak - 1)
        yrs = n / 252
        switches = sum(1 for i in range(WARM + 1, len(b)) if pos[i] != pos[i - 1])
        return {"key": f"{market}|{name}|{mode}", "market": market, "rule": name, "mode": mode,
                "cagr": round(100 * (eq ** (1 / yrs) - 1), 1), "vol": round(100 * sd * 252 ** 0.5, 1),
                "sharpe": round(m / sd * 252 ** 0.5, 2) if sd else 0, "mdd": round(100 * mdd, 1),
                "inmkt": round(100 * sum(1 for i in range(WARM, len(b) - 1) if pos[i]) / (len(b) - 1 - WARM)),
                "trades_per_year": round(switches / yrs, 1), "from": b[WARM]["t"], "to": b[-1]["t"]}
    out = [st([1] * len(b), "一直抱多", "基準")]
    for name in CONDS:
        lo = [1 if i >= WARM - 1 and cond(name, b, i, 1) else 0 for i in range(len(b))]
        ls = [1 if i >= WARM - 1 and cond(name, b, i, 1) else (-1 if i >= WARM - 1 and cond(name, b, i, -1) else 0) for i in range(len(b))]
        out.append(st(lo, name, "只做多"))
        out.append(st(ls, name, "多空都做"))
    return out


def main():
    rows, extras = [], {}
    for m, tf, bars, daily in T.load_sets():
        if tf not in ("60分", "日K") or (m == "tx" and tf == "60分"):
            continue
        r, ex = trend_study("台指" if m == "tx" else "小那", tf, bars, daily)
        rows += r; extras.update(ex)
        print(m, tf, len(r), flush=True)
    eqrows = []
    for m, tf, bars, daily in T.load_sets():
        if tf == "日K":
            eqrows += equity("台指" if m == "tx" else "小那", bars)
    with open(os.path.join(OUTD, "trend_equity.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(eqrows[0].keys())); w.writeheader(); w.writerows(eqrows)
    flow = flow_study()
    span = flow[0].pop("_span") if flow else None
    rows += flow
    with open(os.path.join(OUTD, "trend_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    # 型態 × 順勢
    pf = pattern_filter()
    prow = []
    MK = {"tx": "台指", "nq": "小那"}
    for (m, tf, sd, w), rs in sorted(pf.items()):
        bb = extras.get((MK[m], tf, sd, "60MA順勢", w))
        if bb is None:
            continue
        ev = sum(rs) / len(rs)
        prow.append({"key": f"{MK[m]}|{tf}|{sd}|{'順' if w else '不順'}", "market": MK[m], "tf": tf, "side": sd,
                     "with60": "順60MA" if w else "不順", "n": len(rs), "ev": round(ev, 2), "base": round(bb, 2), "excess": round(ev - bb, 2)})
    with open(os.path.join(OUTD, "trend_patterns.csv"), "w", newline="") as f:
        w_ = csv.DictWriter(f, fieldnames=list(prow[0].keys())); w_.writeheader(); w_.writerows(prow)
    md = ["# 趨勢濾網與外資部位：有沒有贏過隨便進場", ""]
    for (m, tf) in sorted({(r["market"], r["tf"]) for r in rows}):
        md.append(f"\n## {m} {tf}\n")
        md.append("| 方向 | 條件 | 做法 | 筆數 | 勝率 | 期望值R | 基準R | 超額R | ± | 前半超額 | 後半超額 | 贏的年／季 |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in sorted([r for r in rows if (r["market"], r["tf"]) == (m, tf)], key=lambda r: (r["side"], r["kind"], -r["excess"])):
            md.append(f"| {r['side']} | {r['rule']} | {r['kind']} | {r['n']} | {r['win']}% | {r['ev']:+.2f} | {r['base']:+.2f} | {r['excess']:+.2f} | {r['ci']} | {r['ex_first']:+.2f} | {r['ex_second']:+.2f} | {r['periods_good']}/{r['periods']} |")
    if span:
        md.append(f"\n外資資料期間：{span[0]} ~ {span[1]}")
    md.append("\n## 日K：條件成立才持有 vs 一直抱多（年化）\n")
    md.append("| 市場 | 條件 | 做法 | 年化報酬% | 年化波動% | 夏普 | 最大回撤% | 在場時間% | 每年換手次數 |\n|---|---|---|---|---|---|---|---|---|")
    for r in eqrows:
        md.append(f"| {r['market']} | {r['rule']} | {r['mode']} | {r['cagr']} | {r['vol']} | {r['sharpe']} | {r['mdd']} | {r['inmkt']} | {r['trades_per_year']} |")
    md.append("\n## 型態訊號（約100種合在一起）：順60MA vs 不順，各自扣掉同條件下隨便進場\n")
    md.append("| 市場 | 週期 | 方向 | 分組 | 筆數 | 型態平均R | 同條件隨便進場R | 型態超額R |\n|---|---|---|---|---|---|---|---|")
    for r in prow:
        md.append(f"| {r['market']} | {r['tf']} | {r['side']} | {r['with60']} | {r['n']} | {r['ev']:+.2f} | {r['base']:+.2f} | {r['excess']:+.2f} |")
    open(os.path.join(OUTD, "trend_report.md"), "w").write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
