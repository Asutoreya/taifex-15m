"""讀 data/research/signals_*.csv，輸出 data/research/report.md：型態、時段、盤勢的勝率表。
筆數 < MIN_N 的格子不下結論；每格同時列前半／後半，兩半方向一致才標 ✓（避免把運氣當規律）。
用法：python tools/study_report.py"""
import csv, os
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "research")
MIN_N = 20


def load(m):
    p = os.path.join(D, f"signals_{m}.csv")
    if not os.path.exists(p):
        return []
    rows = list(csv.DictReader(open(p)))
    for k, r in enumerate(rows):
        r["r"] = float(r["r"]); r["hit1R"] = r["hit1R"] == "True"; r["with1h"] = r["with1h"] == "True"
        r["half"] = 0 if k < len(rows) // 2 else 1
        er, box = float(r["er16"]), float(r["box20"] or 0)
        r["regime"] = "已走一大段" if box > 6 or er > 0.4 else ("盤整（效率<0.2）" if er < 0.2 else "一般")
    return rows


def stat(rs):
    n = len(rs)
    return (n, sum(r["hit1R"] for r in rs) / n, sum(r["r"] for r in rs) / n) if n else (0, 0, 0)


def table(rows, key, title):
    g = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    out = [f"\n### {title}\n", "| 分組 | 筆數 | 先到1R | 平均R | 前半R | 後半R | 判讀 |", "|---|---|---|---|---|---|---|"]
    for k, rs in sorted(g.items(), key=lambda kv: -len(kv[1])):
        n, w, ar = stat(rs)
        a = stat([r for r in rs if r["half"] == 0]); b = stat([r for r in rs if r["half"] == 1])
        if n < MIN_N:
            tag = "樣本太少"
        elif a[0] >= 8 and b[0] >= 8 and (a[2] > 0) == (b[2] > 0):
            tag = "✓ 兩半一致" + ("偏好" if ar > 0 else "偏差")
        else:
            tag = "不穩定"
        out.append(f"| {k} | {n} | {w:.0%} | {ar:+.2f} | {a[2]:+.2f} | {b[2]:+.2f} | {tag} |")
    return out


def main():
    md = ["# 型態訊號回放統計", "",
          "進場＝訊號K收盤；停損＝訊號K極值±BUF；先碰停損 −1R、先碰 +2R 出場，否則 4 小時後收盤出場。沒扣手續費與滑價。",
          f"筆數 < {MIN_N} 不下結論；「兩半一致」＝前後兩半平均R同號。這是歷史回放，不保證未來。"]
    for m, name in (("nq", "小那"), ("tx", "台指")):
        rows = load(m)
        if not rows:
            continue
        w = [r for r in rows if r["with1h"]]
        md.append(f"\n## {name}（{rows[0]['t']} ~ {rows[-1]['t']}，訊號 {len(rows)} 筆，順1小時 {len(w)} 筆）")
        md += table(rows, lambda r: "順1小時" if r["with1h"] else "逆或盤整", "方向")
        md += table(w, lambda r: r["slot"], "時段（只算順1小時）")
        md += table(w, lambda r: r["regime"], "盤勢（只算順1小時）")
        md += table(w, lambda r: ("多 " if r["side"] == "long" else "空 ") + r["pattern"], "型態（只算順1小時）")
        md += table(w, lambda r: r["slot"] + "｜" + r["regime"], "時段×盤勢（只算順1小時）")
    open(os.path.join(D, "report.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
