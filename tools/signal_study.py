"""
型態訊號研究（盤整判斷＋型態×時段×盤勢勝率）。純本機計算，不連網。

做法：逐根重放15分K，每根用「到這根為止」的資料判斷型態（和 analyze.snapshot 相同邏輯），
對每個「成立且 barsAgo=0」的型態，假設在該根收盤進場、停損＝訊號K極值 ± BUF（BUF=max(10, 0.3×ATR14)），
往後最多 16 根（4 小時）模擬：先碰停損＝−1R；先碰 +2R＝+2R；都沒碰＝第 16 根收盤的 R（同一根同時碰到兩邊算停損，保守）。
另記「是否先到 1R」。

每筆訊號同時記錄當下的盤勢指標：
  er16   ：效率比＝|近16根淨移動| ÷ 16根逐根移動總和（1＝一路走，0＝原地來回）
  box20  ：近20根最高−最低 ÷ ATR14（箱子有幾個 ATR 寬）
  x20    ：近20根收盤穿越15分20MA的次數
  dir1h  ：1小時60MA方向（analyze.trend_1h，和正式版相同）
  slot   ：時段（台指：日盤開盤／日盤／夜盤前段／美股開盤／夜盤後段；小那：亞洲／歐洲／美股開盤／美股盤中／盤後）

用法：
  python tools/signal_study.py tx  > 輸出 data/research/signals_tx.csv
  python tools/signal_study.py nq  > 輸出 data/research/signals_nq.csv（讀 data/nq_bars/ 長期保存的K）
"""
import csv, os, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import analyze, fetch  # noqa: E402

NY = ZoneInfo("America/New_York")
TPE = ZoneInfo("Asia/Taipei")
WIN = 300          # analyze.scan 需要 ≥300 根；型態最多往回看約 120 根，均線已事先算好
FWD = 16           # 往後模擬幾根
OUTDIR = os.path.join(ROOT, "data", "research")


def load(market):
    if market == "tx":
        b15 = fetch.add_ma(fetch.load_all_15m())
        to60 = fetch.to_60m
    else:
        import nq
        b15 = fetch.add_ma(nq.load_archive())
        to60 = nq.to_60m
    return b15, to60


def atr14(b, i):
    if i < 15:
        return None
    return sum(max(b[k]["h"] - b[k]["l"], abs(b[k]["h"] - b[k - 1]["c"]), abs(b[k]["l"] - b[k - 1]["c"])) for k in range(i - 13, i + 1)) / 14


def regime(b, i, atr):
    moves = sum(abs(b[k]["c"] - b[k - 1]["c"]) for k in range(i - 15, i + 1))
    er = abs(b[i]["c"] - b[i - 16]["c"]) / moves if moves else 0
    hi = max(x["h"] for x in b[i - 19:i + 1]); lo = min(x["l"] for x in b[i - 19:i + 1])
    box = (hi - lo) / atr if atr else None
    x = 0
    for k in range(i - 19, i + 1):
        m0, m1 = b[k - 1].get("ma20"), b[k].get("ma20")
        if m0 is not None and m1 is not None and (b[k - 1]["c"] - m0) * (b[k]["c"] - m1) < 0:
            x += 1
    return round(er, 3), round(box, 2) if box is not None else None, x


def slot(market, t):
    dt = datetime.strptime(t, "%Y-%m-%d %H:%M")
    if market == "tx":
        m = dt.hour * 60 + dt.minute
        ny = dt.replace(tzinfo=TPE).astimezone(NY)
        nym = ny.hour * 60 + ny.minute
        if 8 * 60 + 45 <= m < 9 * 60 + 45:
            return "日盤開盤1小時"
        if 9 * 60 + 45 <= m <= 13 * 60 + 45:
            return "日盤"
        if 9 * 60 + 30 <= nym < 10 * 60 + 30 and ny.weekday() < 5:
            return "美股開盤1小時"
        if m >= 15 * 60 and nym < 9 * 60 + 30:
            return "夜盤前段"
        return "夜盤後段"
    ny = dt.replace(tzinfo=TPE).astimezone(NY)
    nym = ny.hour * 60 + ny.minute
    if 9 * 60 + 30 <= nym < 10 * 60 + 30:
        return "美股開盤1小時"
    if 10 * 60 + 30 <= nym < 16 * 60:
        return "美股盤中"
    if 3 * 60 <= nym < 9 * 60 + 30:
        return "歐洲"
    if 16 * 60 <= nym < 18 * 60:
        return "盤後"
    return "亞洲"


def simulate(b, i, side, stop):
    ent = b[i]["c"]
    risk = abs(ent - stop)
    if risk <= 0:
        return None
    sg = 1 if side == "long" else -1
    hit1 = False
    for k in range(i + 1, min(len(b), i + 1 + FWD)):
        x = b[k]
        adv = (x["h"] - ent) if sg == 1 else (ent - x["l"])
        bad = (x["l"] <= stop) if sg == 1 else (x["h"] >= stop)
        if bad:
            return {"r": -1.0, "hit1R": hit1, "bars": k - i, "exit": "停損"}
        if adv >= risk:
            hit1 = True
        if adv >= 2 * risk:
            return {"r": 2.0, "hit1R": True, "bars": k - i, "exit": "2R"}
    k = min(len(b) - 1, i + FWD)
    if k - i < FWD:
        return None            # 資料尾端，結果未定，不列入
    return {"r": round((b[k]["c"] - ent) * sg / risk, 2), "hit1R": hit1, "bars": FWD, "exit": "時間"}


def fwd_er(b, i):
    """往後16根的效率比（驗證盤整指標有沒有預測力用）"""
    if i + 16 >= len(b):
        return None
    moves = sum(abs(b[k]["c"] - b[k - 1]["c"]) for k in range(i + 1, i + 17))
    return round(abs(b[i + 16]["c"] - b[i]["c"]) / moves, 3) if moves else 0


def run(market):
    b, to60 = load(market)
    scores = {}
    for ln in open(os.path.join(ROOT, "tools", "patterns.txt"), encoding="utf-8"):
        if ln.startswith("做"):
            side = "long" if ln.startswith("做多") else "short"
            nm = ln.split("｜")[1].split("（")[0]
            scores[(side, nm)] = int(ln.split("（")[1].split("分")[0])
    sig, bars_rows = [], []
    for i in range(WIN, len(b)):
        sub = b[i - WIN + 1:i + 1]
        h60 = fetch.add_ma(to60([dict(x) for x in b[max(0, i - 1200):i + 1]]))
        dir1h = analyze.trend_1h(h60).get("dir")
        atr = atr14(b, i)
        er, box, x20 = regime(b, i, atr)
        fe = fwd_er(b, i)
        bars_rows.append({"t": b[i]["t"], "er16": er, "box20": box, "x20": x20, "dir1h": dir1h, "fwd_er16": fe,
                          "fwd_move_atr": round(abs(b[i + 16]["c"] - b[i]["c"]) / atr, 2) if fe is not None and atr else None})
        found = [(p, "long") for p in analyze.scan(sub, 0)] + [(p, "short") for p in analyze.scan(analyze.mirror(sub), 1)]
        for p, side in found:
            if p["status"] != "成立" or p["barsAgo"] != 0:
                continue
            buf = max(10, round(0.3 * atr)) if atr else 10
            stop = b[i]["l"] - buf if side == "long" else b[i]["h"] + buf
            res = simulate(b, i, side, stop)
            if not res:
                continue
            sig.append({"t": b[i]["t"], "side": side, "pattern": p["name"], "score": scores.get((side, p["name"])),
                        "slot": slot(market, b[i]["t"]), "dir1h": dir1h,
                        "with1h": (side == "long" and dir1h == "up") or (side == "short" and dir1h == "down"),
                        "er16": er, "box20": box, "x20": x20, "stopPts": round(abs(b[i]["c"] - stop), 1),
                        "stopAtr": round(abs(b[i]["c"] - stop) / atr, 2) if atr else None, **res})
    os.makedirs(OUTDIR, exist_ok=True)
    for name, rows in ((f"signals_{market}.csv", sig), (f"regime_{market}.csv", bars_rows)):
        if rows:
            with open(os.path.join(OUTDIR, name), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{market}: {len(b)} 根K（{b[0]['t']} ~ {b[-1]['t']}），模擬 {len(bars_rows)} 根，訊號 {len(sig)} 筆")


if __name__ == "__main__":
    for m in (sys.argv[1:] or ["tx", "nq"]):
        run(m)
