"""夜盤單「要不要留到日盤收盤」的自動記錄（2026/12/31 使用者同意記錄；只記錄，不推播、不影響下單、口數和規則）。

想回答的事：夜盤單 08:45 一開盤就平倉，有時候少賺很多。研究（2015～2026，專案檔案 hold-longer/README.md）唯一像樣的線索：
台指從美股開盤到 05:00，照單子的方向比小那「少走」→ 留到日盤收盤比較好（空手 26 筆 +0.25 ATR；「多走」68 筆 −0.09）。
但筆數少、沒有全過事先寫的標準、大多只在季線下有用，所以先記錄，累積夠了再決定。

算法：
  rel＝方向 ×（台指 美股開盤→05:00 的漲跌% − β × 那斯達克 100 同一天 開盤→收盤 的漲跌%）× 前一天收盤 ÷ ATR20；rel < 0＝少走，否則＝多走。
  β＝前 60 個晚上「台指對那斯達克 100」的迴歸倍數（data/night_move.csv，每天晚上一列；不含這一晚）。
  清晨的更新（05:20～06:00）就先記「少走／多走」和記下的時間 seen，08:45 以後的結果收盤後才補；記過的判斷不回頭改。
每一列（data/night_hold.csv）：
  d＝晚上那天；real＝1 規則真的完全空手、有做的夜盤單，0＝那晚規則有部位、沒做，只當參考（一年約 10 筆太少，參考的有約 60 筆）；
  below＝1 前一天收盤在季線下；o845＝隔天開盤價；m10／more＝08:45 不賣、停損（0.75 ATR）照舊，留到 10:00／日盤收盤多賺幾 ATR（負的＝倒賠）；
  how＝收盤、停損（留著以後碰到）、夜裡停損（08:45 前就出場了，沒有要不要留的問題）、合約不同（結算日前一晚，不算）；gap10＝1 那天 10:00 有早盤單訊號（研究的做法是換成早盤單，看 m10）。

用法：python tools/night_hold.py [--data DIR] [--offline]   更新記錄（update.yml 在 signals.py 後面跑）
      python tools/night_hold.py show                       印出目前累積的結果
測試：python tests/test_night_hold.py
"""
import csv
import json
import os
import statistics
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gap10  # noqa: E402
import night  # noqa: E402
import swing  # noqa: E402
import usmkt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, N = night.START, 60            # 從 2026/12/28 晚上起記；β 用前 60 個晚上
COLS = ["d", "real", "dir", "atr", "below", "entry", "p0", "c5", "tx", "ndx", "beta", "rel", "side", "seen", "o845", "m10", "more", "how", "gap10"]


def read_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.exists(p) else []


def write_csv(p, cols, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def moves(nts, ndx, old):
    """{晚上那天: (台指 美股開盤→05:00 %, 那斯達克 100 開盤→收盤 %)}；old＝以前存的，tx_15m.csv 還有的晚上只補沒有的。"""
    out = dict(old)
    for e, v in nts.items():
        k = {x[0]: x for x in v["K"]}
        a, z = k.get(night.mins(night.times(e)[0])), k.get(night.mins("04:45"))
        if e not in out and a and z and e in ndx:
            o, _, _, c = ndx[e]
            out[e] = (round((z[4] / a[1] - 1) * 100, 4), round((c / o - 1) * 100, 4))
    return out


def beta(mv, e):
    """e 那晚以前 N 個晚上的迴歸倍數（有截距）；不夠 N 個＝None。"""
    p = [mv[d] for d in sorted(mv) if d < e][-N:]
    if len(p) < N:
        return None
    return statistics.linear_regression([x for _, x in p], [y for y, _ in p]).slope


def hold(day, d, entry, stop_pts, until):
    """08:45 不賣、停損照舊，留到 until（'10:00'＝那根開盤前；'99:99'＝日盤收盤）。day＝[(HH:MM, 開, 高, 低, 收)]。回傳 (出場價, 是不是停損)。"""
    st = entry - d * stop_pts
    K = [k for k in day if k[0] < until]
    for k in K:
        if (k[1] - st) * d <= 0:                         # 一開盤就跳過停損：開盤價出
            return k[1], True
        if ((k[3] if d > 0 else k[2]) - st) * d <= 0:
            return st, True
    return K[-1][4], False


def day_bars(rows):
    out = {}
    for r in rows:
        if r.get("session") == "day":
            out.setdefault(r["time"][:10], []).append((r["time"][11:16], *(float(r[k]) for k in ("open", "high", "low", "close"))))
    return {d: sorted(v) for d, v in out.items()}


def update(rows, tx, ndx, sig, old_log, old_mv, now):
    """回傳 (記錄, 每晚漲跌)。rows＝tx_15m.csv；tx＝日K（有 atr、ma）；sig＝signals.json；now＝'YYYY-MM-DD HH:MM'（台北）。"""
    nts, days = night.nights(rows), day_bars(rows)
    mv = moves(nts, ndx, old_mv)
    log = {r["d"]: dict(r) for r in old_log}
    T = {b["d"]: b for b in tx}
    s, g = sig.get("night") or {}, sig.get("gap10") or {}
    real = {t["d"] for t in (s.get("trades") or []) + [s.get("last") or {}] if t.get("dir")}
    g10 = {t["d"] for t in (g.get("trades") or []) + [g.get("last") or {}] if t.get("dir")}
    hist = {h["d"]: h for h in night.history(rows, tx, lambda e, d: True) if h["d"] >= START and h["dir"]}
    for e, h in hist.items():
        r = log.setdefault(e, {"d": e})
        a = T[e]["atr"]
        if not r.get("side") and e in mv:                # 判斷只記一次；小那還沒到就等下一輪
            b = beta(mv, e)
            if b is None:
                continue
            x = h["dir"] * (mv[e][0] - b * mv[e][1]) / 100 * T[e]["c"] / a
            r.update(dir=h["dir"], atr=round(a, 1), below=int(T[e]["c"] < T[e]["ma"]) if T[e].get("ma") else "", entry=h["entry"], p0=h["p0"], c5=nts[e]["K"][-1][4],
                     tx=mv[e][0], ndx=mv[e][1], beta=round(b, 3), rel=round(x, 3), side="少走" if x < 0 else "多走", seen=now)
        if e in real or r.get("real") in (None, ""):
            r["real"] = int(e in real)
        nx = nts[e]["next"]
        if not r.get("side") or r.get("how") or not nx:
            continue
        D = days[nx[0]]
        if D[-1][0] < "13:30":                           # 日盤還沒走完
            continue
        r.update(o845=nx[1], gap10=int(nx[0] in g10))
        if h["how"] != "08:45":                          # 08:45 以前就出場了
            r["how"] = "夜裡" + h["how"]
            continue
        px, hit = hold(D, h["dir"], h["entry"], night.SL_K * a, "99:99")
        r["more"], r["how"] = round((px - nx[1]) * h["dir"] / a, 3), "停損" if hit else "收盤"
        r["m10"] = round((hold(D, h["dir"], h["entry"], night.SL_K * a, "10:00")[0] - nx[1]) * h["dir"] / a, 3)
    for e, r in log.items():                             # 結算日前一晚：隔天日盤換了合約，價格不能比
        nx = (nts.get(e) or {}).get("next")
        if not r.get("how") and nx and nx[2] != nts[e]["c"]:
            r["how"] = "合約不同"
    return [log[k] for k in sorted(log) if log[k].get("side")], mv


def summary(log):
    """幾行文字：真的做的、全部（含參考）、季線下，各自少走和多走。"""
    L = [r for r in log if r.get("more") not in (None, "")]
    out = [f"記了 {len(log)} 晚，有「要不要留」結果的 {len(L)} 晚（真的做的 {sum(str(r['real']) == '1' for r in L)} 晚）"]
    for nm, f in (("真的做的", lambda r: str(r["real"]) == "1"), ("全部（含沒做、只當參考）", lambda r: True), ("季線下（含參考）", lambda r: str(r["below"]) == "1")):
        t = []
        for s in ("少走", "多走"):
            v = [float(r["more"]) for r in L if f(r) and r["side"] == s]
            t.append(f"{s} {len(v)} 筆" + (f" 平均 {sum(v) / len(v):+.2f} ATR、{100 * sum(x > 0 for x in v) / len(v):.0f}% 多賺" if v else ""))
        out.append(f"{nm}：" + "｜".join(t))
    return out


def run(data_dir, offline=False, now=None):
    p = lambda n: os.path.join(data_dir, n)
    lg = {}
    ndx = usmkt.update(data_dir, "^NDX", "ndx_1d.csv", offline=offline, log=lg)
    if not offline and lg.get("ndx") != "ok":
        print("那斯達克 100 抓不到，下一輪再補", lg)
    tx = [{"d": r["time"], **{k[0]: float(r[k]) for k in ("open", "high", "low", "close")}} for r in read_csv(p("tx_1d.csv"))]
    swing.add_atr(tx)
    for i, b in enumerate(tx):
        b["ma"] = sum(x["c"] for x in tx[i - 59:i + 1]) / 60 if i >= 59 else None
    old = {r["d"]: (float(r["tx"]), float(r["ndx"])) for r in read_csv(p("night_move.csv"))}
    log, mv = update(read_csv(p("tx_15m.csv")), tx, ndx, gap10.read_json(p("signals.json"), {}) or {}, read_csv(p("night_hold.csv")), old,
                     now or datetime.now(night.TPE).strftime("%Y-%m-%d %H:%M"))
    write_csv(p("night_move.csv"), ["d", "tx", "ndx"], [{"d": d, "tx": mv[d][0], "ndx": mv[d][1]} for d in sorted(mv)])
    write_csv(p("night_hold.csv"), COLS, log)
    return log


if __name__ == "__main__":
    d = sys.argv[sys.argv.index("--data") + 1] if "--data" in sys.argv else os.path.join(ROOT, "data")
    L = read_csv(os.path.join(d, "night_hold.csv")) if "show" in sys.argv else run(d, offline="--offline" in sys.argv)
    print("\n".join(summary(L)))
    if L:
        print("最後一筆", json.dumps(L[-1], ensure_ascii=False))
