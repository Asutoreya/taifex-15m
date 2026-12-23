"""台股加權指數每日公道價：data/fair.json（signals.py 帶進 signals.json 的 fair，給「日線波段規則」頁面）。

做法（2026/12 研究）：公道價＝合理本益比 × 未來 12 個月 EPS。
- 未來 12 個月 EPS：按今天日期把「今年」和「明年」市場預估加權（12/16 → 2026 佔 4%、2027 佔 96%）；
  市場預估在 data/fair_inputs.json（low／mid／high），每週排程上網更新（頁面優先用 artifact 資料庫 live/eps）。
- 合理本益比：本益比 ≈ 1 ÷（要求報酬 − 成長）。2016～2025 平均 17.06 倍、10 年債平均 2.69%，
  代表差距 5.86%。美國 10 年債（Yahoo ^TNX，每天）比平均高多少，看「反映到股市要求報酬」的比例 p：
  p=1 完全反映、p=0.5 反映一半（中間情境）、p=0 不反映。本益比＝100 ÷（5.86 + p×(殖利率 − 2.69)）。
- 公道價中間＝p 0.5 × EPS mid；區間＝p 1 × EPS mid ～ p 0 × EPS mid；另給 3×3 表（EPS low/mid/high）。
- 市場隱含：今天指數 ÷ EPS mid ＝ 市場給的本益比，反推市場等於假設利率反映了多少（impliedP）。
- 利率敏感度：殖利率 +1 個百分點，中間情境公道價變多少 %。
資料：data/twii_1d.csv（^TWII）、data/tnx_1d.csv（^TNX）。用法：python tools/fair.py [--data DIR] [--offline]
"""
import json, os, sys
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usmkt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS = (1.0, 0.5, 0.0)


def fwd_eps(eps, today, k="mid"):
    """未來 12 個月 EPS：今年剩下的比例 × 今年 + 其餘 × 明年。"""
    y = today.year
    a, b = eps.get(str(y)), eps.get(str(y + 1))
    if not b:
        return a and a[k]
    left = (date(y, 12, 31) - today).days / 365.0
    return round((a[k] if a else b[k]) * left + b[k] * (1 - left), 1)


def pe(y, p, base_pe=17.06, base_y=2.69):
    return 100.0 / (100.0 / base_pe + p * (y - base_y))


def compute(inp, index, idx_date, y, y_date, y_prev=None, today=None):
    today = today or date.fromisoformat(idx_date)
    bp, by = inp.get("basePE", 17.06), inp.get("baseY", 2.69)
    F = {k: fwd_eps(inp["eps"], today, k) for k in ("low", "mid", "high")}
    P = {p: pe(y, p, bp, by) for p in PASS}
    mid = P[0.5] * F["mid"]
    lo, hi = P[1.0] * F["mid"], P[0.0] * F["mid"]
    imp_pe = index / F["mid"]
    imp_p = (100.0 / imp_pe - 100.0 / bp) / (y - by) if abs(y - by) > 0.05 else None
    sens = pe(y + 1, 0.5, bp, by) / P[0.5] - 1
    out = {"date": idx_date, "index": round(index, 2), "y10": round(y, 3), "y10Date": y_date,
           "y10Chg20": round(y - y_prev, 3) if y_prev is not None else None,
           "fwdEps": F, "pe": {str(p): round(v, 2) for p, v in P.items()},
           "mid": round(mid), "low": round(lo), "high": round(hi), "vsMid": round((index / mid - 1) * 100, 1),
           "table": [[round(P[p] * F[k]) for k in ("low", "mid", "high")] for p in PASS],
           "impliedPE": round(imp_pe, 2), "impliedP": round(imp_p, 2) if imp_p is not None else None,
           "sens1pt": round(sens * 100, 1), "inputsUpdated": inp.get("updated"), "basePE": bp, "baseY": by}
    zone = "偏貴（高於不反映利率的上緣）" if index > hi else "偏便宜（低於完全反映利率的下緣）" if index < lo else \
        ("高於中間值" if index > mid else "低於中間值") + "，在合理區間內"
    imp = ""
    if imp_p is not None:
        imp = f"；市場給 {imp_pe:.1f} 倍，等於假設利率{'完全沒反映' if imp_p <= 0 else '反映 %d%%' % round(imp_p * 100) if imp_p < 1.5 else '反映超過 150%（很悲觀）'}"
    out["text"] = f"公道價約 {mid:,.0f}（{lo:,.0f}～{hi:,.0f}），指數 {index:,.0f} {out['vsMid']:+.1f}%，{zone}{imp}"
    return out


def run(data_dir, offline=False):
    log = {}
    tw = usmkt.update(data_dir, "^TWII", "twii_1d.csv", offline, log, mk="TW")
    tn = usmkt.update(data_dir, "^TNX", "tnx_1d.csv", offline, log)
    inp = json.load(open(os.path.join(data_dir, "fair_inputs.json"), encoding="utf-8"))
    if not tw or not tn:
        out = {"error": "缺加權指數或 10 年債資料", "log": log}
    else:
        td, nd = max(tw), sorted(tn)
        out = compute(inp, tw[td][3], td, tn[nd[-1]][3], nd[-1], tn[nd[-21]][3] if len(nd) > 21 else None)
        out["hist"] = [[d, round(tw[d][3])] for d in sorted(tw)[-60:]]
        out["y10Hist"] = [[d, round(tn[d][3], 3)] for d in nd[-60:]]
        out["eps"] = inp["eps"]; out["sources"] = inp.get("sources", [])
    out["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out["log"] = log
    json.dump(out, open(os.path.join(data_dir, "fair.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    d = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    o = run(d, offline="--offline" in sys.argv)
    print(o.get("text") or o)
