"""K線型態期望值排行（60分K、日K；做多、做空各前10名）。純本機計算，不連網，需要 TA-Lib（pip install TA-Lib）。

型態來源（三組）：
  1. 交易日誌 28 個型態（analyze.det 同一套條件），但所有「價格百分比」門檻改成「ATR 倍數」：
     原門檻 X% 是照台指 15 分K 調的，換算成 X ÷（台指 15 分K ATR14/收盤 的中位數）倍 ATR14，週期、價位都通用。
  2. TA-Lib 的 61 種標準 K 線型態（Steve Nison／Bulkowski 一系的定義，影線、實體用「近期K棒平均大小」比較，沒有價格百分比）。
     去掉沒有方向的十字線類（Doji、長腳十字、黃包車伕）；錘子類只做多、吊人／流星／墓碑只做空。
  3. 價格行為型態：內包線突破、NR7突破、唐奇安20突破、2B假突破、關鍵反轉、外包線、Pin bar（影線 ≥ 2/3 全長且 ≥1 ATR）。

交易規則（每個型態都一樣）：訊號K收盤進場；停損＝含訊號K的最近 3 根最低點（做空取最高點）外加 0.3×ATR14；
先碰停損 −1R、先碰 +2R 出場，最多抱 16 根K，到期收盤出場；同一根兩邊都碰算停損。勝＝R>0。沒扣手續費、滑價。
同一型態連續幾根都成立時只算第一根。

用法：python tools/pattern_rank.py → data/research/pr_signals.csv、pr_summary.csv、pr_report.md
"""
import csv, inspect, os, re, sys
from collections import defaultdict

import numpy as np
import talib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import analyze, fetch  # noqa: E402
import tf_study as T  # noqa: E402

OUTD = os.path.join(ROOT, "data", "research")
FWD, TARGET, MIN_N = 16, 2.0, 30
WARM = 250

CN = {
    "CDL2CROWS": "雙烏鴉", "CDL3BLACKCROWS": "三隻烏鴉", "CDL3INSIDE": "三內部上漲／下跌", "CDL3LINESTRIKE": "三線打擊",
    "CDL3OUTSIDE": "三外部上漲／下跌", "CDL3STARSINSOUTH": "南方三星", "CDL3WHITESOLDIERS": "紅三兵", "CDLABANDONEDBABY": "棄嬰",
    "CDLADVANCEBLOCK": "大敵當前", "CDLBELTHOLD": "捉腰帶線", "CDLBREAKAWAY": "脫離", "CDLCLOSINGMARUBOZU": "收盤光頭光腳",
    "CDLCONCEALBABYSWALL": "藏嬰吞沒", "CDLCOUNTERATTACK": "反擊線", "CDLDARKCLOUDCOVER": "烏雲罩頂", "CDLDOJISTAR": "十字星",
    "CDLDRAGONFLYDOJI": "蜻蜓十字", "CDLENGULFING": "吞噬", "CDLEVENINGDOJISTAR": "十字夜星", "CDLEVENINGSTAR": "夜星",
    "CDLGAPSIDESIDEWHITE": "向上／下跳空並列陽線", "CDLGRAVESTONEDOJI": "墓碑十字", "CDLHAMMER": "錘子", "CDLHANGINGMAN": "吊人",
    "CDLHARAMI": "母子線", "CDLHARAMICROSS": "十字母子線", "CDLHIGHWAVE": "風高浪大線", "CDLHIKKAKE": "陷阱（Hikkake）",
    "CDLHIKKAKEMOD": "修正陷阱", "CDLHOMINGPIGEON": "家鴿", "CDLIDENTICAL3CROWS": "三胞胎烏鴉", "CDLINNECK": "頸內線",
    "CDLINVERTEDHAMMER": "倒錘子", "CDLKICKING": "反沖", "CDLKICKINGBYLENGTH": "反沖（看長K）", "CDLLADDERBOTTOM": "梯底",
    "CDLLONGLINE": "長K線", "CDLMARUBOZU": "光頭光腳", "CDLMATCHINGLOW": "相同低價", "CDLMATHOLD": "鋪墊",
    "CDLMORNINGDOJISTAR": "十字晨星", "CDLMORNINGSTAR": "晨星", "CDLONNECK": "頸上線", "CDLPIERCING": "貫穿線",
    "CDLRISEFALL3METHODS": "上升／下降三法", "CDLSEPARATINGLINES": "分離線", "CDLSHOOTINGSTAR": "流星", "CDLSHORTLINE": "短K線",
    "CDLSPINNINGTOP": "紡錘線", "CDLSTALLEDPATTERN": "停頓", "CDLSTICKSANDWICH": "條形三明治", "CDLTAKURI": "探水竿",
    "CDLTASUKIGAP": "跳空並列（Tasuki）", "CDLTHRUSTING": "插入線", "CDLTRISTAR": "三星", "CDLUNIQUE3RIVER": "奇特三河床",
    "CDLUPSIDEGAP2CROWS": "向上跳空雙烏鴉", "CDLXSIDEGAP3METHODS": "跳空三法",
}
SKIP = {"CDLDOJI", "CDLLONGLEGGEDDOJI", "CDLRICKSHAWMAN"}          # 沒方向
ONLY_LONG = {"CDLHAMMER", "CDLINVERTEDHAMMER", "CDLTAKURI", "CDLDRAGONFLYDOJI"}
ONLY_SHORT = {"CDLHANGINGMAN", "CDLSHOOTINGSTAR", "CDLGRAVESTONEDOJI"}


# ---------- 1. 交易日誌型態：百分比門檻 → ATR 倍數 ----------
def make_atr_det(base):
    src = inspect.getsource(analyze.det)
    n0 = src.count(" * pc")
    src = src.replace("    pc = abs(c)", "    pc = abs(c)\n    _A = b[K][\"atr\"]", 1)
    src, n1 = re.subn(r"(0\.\d+) \* pc", r"(\1 / _BASE) * _A", src)
    src, n2 = re.subn(r"0\.0003 \* abs\(ma\(20, K - 1\)\)", "(0.0003 / _BASE) * _A", src)
    src, n3 = re.subn(r"drop >= 0\.008", "drop * pc / _A >= 0.008 / _BASE", src)
    src, n4 = re.subn(r"sp\.append\(\(max\(a\) - min\(a\)\) / abs\(b\[i\]\[\"c\"\]\) \* 100\)", "sp.append((max(a) - min(a)) / b[i][\"atr\"])", src)
    src, n5 = re.subn(r"max\(sp\) < 0\.25", "max(sp) < 0.0025 / _BASE", src)
    assert n1 == n0 and n1 >= 6 and n2 == 1 and n3 == 1 and n4 == 1 and n5 == 1, (n0, n1, n2, n3, n4, n5)
    assert not re.search(r"0\.00\d", re.sub(r"0\.\d+ / _BASE", "", src)), "還有沒換掉的百分比門檻"
    ns = dict(vars(analyze)); ns["_BASE"] = base
    exec(src.replace("def det(", "def det_atr(", 1), ns)
    return ns["det_atr"]


def journal_signals(bars, first, det):
    """回傳 {(side, name): [K, ...]}"""
    gtag, otag = T.with_tags(bars, first)
    out = defaultdict(list)
    for sg in (1, -1):
        g, o = (gtag, otag) if sg == 1 else (analyze.mirror(gtag), analyze.mirror(otag))
        for lst in (g, o):
            for x, b in zip(lst, bars):
                x["atr"] = b["atr"]
        for long_n, short_n, key in analyze.PAIRS:
            s = analyze.S(g if key == "gap" else o)
            prev = False
            for K in range(WARM, len(bars)):
                try:
                    r = det(key, s, K); ok = bool(r) and all(r.values())
                except (TypeError, ValueError, IndexError, ZeroDivisionError):
                    ok = False
                if ok and not prev:
                    out[(sg, "日誌｜" + (long_n if sg == 1 else short_n))].append(K)
                prev = ok
    return out


# ---------- 2. TA-Lib ----------
def talib_signals(bars):
    o, h, l, c = (np.array([b[k] for b in bars], dtype=float) for k in "ohlc")
    out = defaultdict(list)
    for fn in talib.get_function_groups()["Pattern Recognition"]:
        if fn in SKIP:
            continue
        v = getattr(talib, fn)(o, h, l, c)
        nm = "K線｜" + CN.get(fn, fn)
        for K in range(WARM, len(bars)):
            x = v[K]
            if not x:
                continue
            sg = 1 if fn in ONLY_LONG else -1 if fn in ONLY_SHORT else (1 if x > 0 else -1)
            pv = v[K - 1]
            psg = 0 if not pv else (1 if fn in ONLY_LONG else -1 if fn in ONLY_SHORT else (1 if pv > 0 else -1))
            if psg != sg:
                out[(sg, nm)].append(K)
    return out


# ---------- 3. 價格行為 ----------
def pa_signals(bars):
    out = defaultdict(list)
    b = bars
    rng = [x["h"] - x["l"] for x in b]

    def add(cond_long, cond_short, name):
        pl = ps = False
        for K in range(WARM, len(b)):
            L, S = cond_long(K), cond_short(K)
            if L and not pl:
                out[(1, name)].append(K)
            if S and not ps:
                out[(-1, name)].append(K)
            pl, ps = L, S

    # 內包線突破：前一根是內包線（高低都在母線內），這根收盤突破母線高點／跌破母線低點
    inside = lambda k: b[k]["h"] <= b[k - 1]["h"] and b[k]["l"] >= b[k - 1]["l"]
    add(lambda K: inside(K - 1) and b[K]["c"] > b[K - 2]["h"], lambda K: inside(K - 1) and b[K]["c"] < b[K - 2]["l"], "價格行為｜內包線突破")
    # NR7：前一根是近 7 根振幅最小，這根收盤突破它的高／低
    nr7 = lambda k: rng[k] == min(rng[k - 6:k + 1])
    add(lambda K: nr7(K - 1) and b[K]["c"] > b[K - 1]["h"], lambda K: nr7(K - 1) and b[K]["c"] < b[K - 1]["l"], "價格行為｜NR7突破")
    # 唐奇安 20：收盤突破前 20 根最高／跌破最低
    add(lambda K: b[K]["c"] > max(x["h"] for x in b[K - 20:K]), lambda K: b[K]["c"] < min(x["l"] for x in b[K - 20:K]), "價格行為｜唐奇安20突破")
    # 2B：盤中跌破前 20 根最低點、收盤收回其上且收紅（做空反之）
    add(lambda K: b[K]["l"] < min(x["l"] for x in b[K - 20:K]) and b[K]["c"] > min(x["l"] for x in b[K - 20:K]) and b[K]["c"] > b[K]["o"],
        lambda K: b[K]["h"] > max(x["h"] for x in b[K - 20:K]) and b[K]["c"] < max(x["h"] for x in b[K - 20:K]) and b[K]["c"] < b[K]["o"],
        "價格行為｜2B假突破")
    # 關鍵反轉：創 10 根新低（高）後收盤高於（低於）前一根收盤，且是外包線
    outside = lambda k: b[k]["h"] > b[k - 1]["h"] and b[k]["l"] < b[k - 1]["l"]
    add(lambda K: b[K]["l"] < min(x["l"] for x in b[K - 10:K]) and b[K]["c"] > b[K - 1]["h"],
        lambda K: b[K]["h"] > max(x["h"] for x in b[K - 10:K]) and b[K]["c"] < b[K - 1]["l"], "價格行為｜關鍵反轉")
    # 外包線收在同方向
    add(lambda K: outside(K) and b[K]["c"] > b[K - 1]["h"] - 0.0 * rng[K] and b[K]["c"] > b[K]["o"] and (b[K]["c"] - b[K]["l"]) >= 0.75 * rng[K],
        lambda K: outside(K) and b[K]["c"] < b[K]["o"] and (b[K]["h"] - b[K]["c"]) >= 0.75 * rng[K], "價格行為｜外包線強勢收盤")
    # Pin bar：影線 ≥ 全長 2/3，全長 ≥ 1 ATR，出現在近 10 根低點（高點）
    add(lambda K: rng[K] >= b[K]["atr"] and (min(b[K]["o"], b[K]["c"]) - b[K]["l"]) >= rng[K] * 2 / 3 and b[K]["l"] <= min(x["l"] for x in b[K - 10:K]),
        lambda K: rng[K] >= b[K]["atr"] and (b[K]["h"] - max(b[K]["o"], b[K]["c"])) >= rng[K] * 2 / 3 and b[K]["h"] >= max(x["h"] for x in b[K - 10:K]),
        "價格行為｜Pin bar")
    return out


def simulate(b, K, sg):
    atr = b[K]["atr"]
    stop = (min(x["l"] for x in b[K - 2:K + 1]) - 0.3 * atr) if sg == 1 else (max(x["h"] for x in b[K - 2:K + 1]) + 0.3 * atr)
    return T.simulate(b, K, sg, stop)


def run(market, tf, bars, daily, base):
    bars = fetch.add_ma([dict(x) for x in bars])
    for i in range(len(bars)):
        bars[i]["atr"] = T.atr14(bars, i) if i >= 15 else None
    first = T.first_flags(bars, market, daily, 60 if tf == "60分" else 1440)
    sigs = {}
    sigs.update(journal_signals(bars, first, make_atr_det(base)))
    sigs.update(talib_signals(bars))
    sigs.update(pa_signals(bars))
    # 基準：每一根K都用同一套規則進場（＝不挑型態、隨便進場）的平均R。型態要比這個好才算有用。
    base_r = {}
    for sg in (1, -1):
        rs = [simulate(bars, K, sg) for K in range(WARM, len(bars))]
        rs = [x[0] for x in rs if x]
        base_r[sg] = sum(rs) / len(rs)
    rows = []
    for (sg, name), ks in sigs.items():
        for K in ks:
            res = simulate(bars, K, sg)
            if not res:
                continue
            m60, m60p = bars[K]["ma60"], bars[K - 3]["ma60"]
            trend = 1 if bars[K]["c"] > m60 and m60 > m60p else -1 if bars[K]["c"] < m60 and m60 < m60p else 0
            rows.append({"market": market, "tf": tf, "t": bars[K]["t"], "side": "多" if sg == 1 else "空", "pattern": name,
                         "r": res[0], "base": round(base_r[sg], 4), "bars": res[1], "riskPts": round(res[2], 2), "with60": trend == sg})
    return rows, (bars[WARM]["t"], bars[-1]["t"], len(bars), round(base_r[1], 3), round(base_r[-1], 3))


def main():
    base = T.atr_pct_median(fetch.load_all_15m())
    print("台指15分 ATR% 中位數", round(base * 100, 4), "%")
    all_rows, spans = [], {}
    for m, tf, bars, daily in T.load_sets():
        if tf not in ("60分", "日K"):
            continue
        rows, sp = run(m, tf, bars, daily, base)
        all_rows += rows; spans[(m, tf)] = sp
        print(m, tf, sp, len(rows), "筆", flush=True)
    os.makedirs(OUTD, exist_ok=True)
    with open(os.path.join(OUTD, "pr_signals.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys())); w.writeheader(); w.writerows(all_rows)
    summarize(all_rows, spans, base)


def verdict(st):
    """以「超額R」（減掉隨便進場的基準）判讀：樣本少／★顯著（區間整段在0同一邊）／✓穩定（前後兩半同號）／前後不一"""
    if st["n"] < MIN_N:
        return "樣本少"
    if st["ex"] - st["ci"] > 0:
        return "★顯著勝過基準"
    if st["ex"] + st["ci"] < 0:
        return "★顯著輸給基準"
    if (st["exa"] > 0) == (st["exb"] > 0):
        return "✓前後都" + ("勝過" if st["ex"] > 0 else "輸給") + "基準"
    return "前後不一"


def summarize(all_rows, spans, base):
    MK = {"tx": "台指", "nq": "小那"}
    groups = defaultdict(list)
    for r in all_rows:
        groups[(MK[r["market"]], r["tf"], r["side"], r["pattern"])].append(r)
        groups[("全部", "合計", r["side"], r["pattern"])].append(r)
    out = []
    for (m, tf, sd, pt), lst in groups.items():
        lst = sorted(lst, key=lambda r: r["t"])
        st = T.stats(lst); ws = T.stats([r for r in lst if r["with60"]])
        ex = [r["r"] - r["base"] for r in lst]
        h = len(ex) // 2
        st["ex"] = sum(ex) / len(ex)
        st["exa"] = sum(ex[:h]) / h if h else 0
        st["exb"] = sum(ex[h:]) / (len(ex) - h)
        st["base"] = sum(r["base"] for r in lst) / len(lst)
        out.append({"key": f"{m}|{tf}|{sd}|{pt}", "market": m, "tf": tf, "side": sd, "group": pt.split("｜")[0], "pattern": pt.split("｜")[1],
                    "n": st["n"], "win": round(st["win"] * 100), "ev": round(st["ev"], 2), "ci": round(min(st["ci"], 9), 2),
                    "base": round(st["base"], 2), "excess": round(st["ex"], 2),
                    "ex_first": round(st["exa"], 2), "ex_second": round(st["exb"], 2),
                    "z": round(st["ex"] / (st["ci"] / 1.96), 2) if 0 < st["ci"] < 9 else "",
                    "ev_first": round(st["a"], 2), "ev_second": round(st["b"], 2), "verdict": verdict(st),
                    "with_n": ws["n"] if ws else 0, "with_win": round(ws["win"] * 100) if ws else "", "with_ev": round(ws["ev"], 2) if ws else ""})
    out.sort(key=lambda x: x["key"])
    with open(os.path.join(OUTD, "pr_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    cov = []
    for (m, tf), sp in spans.items():
        rs = [r for r in all_rows if r["market"] == m and r["tf"] == tf]
        cov.append({"key": f"{MK[m]}|{tf}", "market": MK[m], "tf": tf, "from": sp[0][:10], "to": sp[1][:10], "bars": sp[2],
                    "signals": len(rs), "patterns": len({(r['side'], r['pattern']) for r in rs}),
                    "base_long": sp[3], "base_short": sp[4]})
    with open(os.path.join(OUTD, "pr_coverage.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0].keys())); w.writeheader(); w.writerows(cov)

    # 樣本外檢查：用前半段排名的前10，看後半段的平均R
    oos = []
    for key in sorted({(r["market"], r["tf"]) for r in out}):
        for sd in ("多", "空"):
            cand = [r for r in out if (r["market"], r["tf"]) == key and r["side"] == sd and r["n"] >= MIN_N]
            top = sorted(cand, key=lambda r: -r["ex_first"])[:10]
            if len(top) >= 5:
                oos.append({"key": f"{key[0]}|{key[1]}|{sd}", "market": key[0], "tf": key[1], "side": sd, "k": len(top),
                            "first": round(sum(r["ex_first"] for r in top) / len(top), 2),
                            "second": round(sum(r["ex_second"] for r in top) / len(top), 2),
                            "all_second": round(sum(r["ex_second"] for r in cand) / len(cand), 2)})
    with open(os.path.join(OUTD, "pr_oos.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(oos[0].keys())); w.writeheader(); w.writerows(oos)

    md = ["# K線型態期望值排行（60分K、日K）", "", f"型態門檻：交易日誌的百分比門檻已改成 ATR 倍數（換算基準：台指15分K ATR14/收盤 中位數 {base * 100:.3f}%）。",
          "規則：訊號K收盤進場；停損＝最近3根極值外加0.3×ATR14；−1R 停損／+2R 停利／最多16根到期。沒扣成本。", ""]
    for key in [("全部", "合計"), ("小那", "日K"), ("台指", "日K"), ("小那", "60分"), ("台指", "60分")]:
        for sd in ("多", "空"):
            rs = sorted([r for r in out if (r["market"], r["tf"]) == key and r["side"] == sd and r["n"] >= MIN_N], key=lambda r: -r["excess"])[:10]
            md.append(f"\n## {key[0]} {key[1]}｜做{sd}前10（筆數≥{MIN_N}，依超額R）\n")
            md.append("| # | 型態 | 筆數 | 勝率 | 期望值R | 隨便進場R | 超額R | ± | 前半超額 | 後半超額 | 判讀 |\n|---|---|---|---|---|---|---|---|---|---|---|")
            for i, r in enumerate(rs, 1):
                md.append(f"| {i} | {r['group']}｜{r['pattern']} | {r['n']} | {r['win']}% | {r['ev']:+.2f} | {r['base']:+.2f} | {r['excess']:+.2f} | {r['ci']:.2f} | {r['ex_first']:+.2f} | {r['ex_second']:+.2f} | {r['verdict']} |")
    md.append("\n## 樣本外檢查（用前半段排出的前10名，看後半段還贏不贏）\n")
    md.append("| 市場 | 週期 | 方向 | 前10名 前半段超額R | 同一批 後半段超額R | 全部型態 後半段超額R |\n|---|---|---|---|---|---|")
    for o in oos:
        md.append(f"| {o['market']} | {o['tf']} | {o['side']} | {o['first']:+.2f} | {o['second']:+.2f} | {o['all_second']:+.2f} |")
    open(os.path.join(OUTD, "pr_report.md"), "w").write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
