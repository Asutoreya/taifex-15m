"""外資 5 日淨部位大增／大減訊號的穩健性檢查（台指日K）。
- 門檻：5 日淨部位變化 ÷ 近 60 日標準差 超過 0.5／1／1.5／2
- 只算訊號第一天（前一天沒成立）vs 每天都算
- 出場：固定出場（同 trend_flow：最近3根極值 0.3ATR 停損、2R、16 根）；另看隔天開盤買、持有 5／10／20 天的報酬（以 ATR 計）
- 信賴區間：以 20 個交易日為一塊的區塊重抽（bootstrap 2000 次），處理重疊交易
用法：python tools/flow_robust.py → data/research/flow_robust.csv
"""
import csv, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import trend_flow as F  # noqa: E402
import tf_study as T  # noqa: E402


def block_ci(idx_r, n_bars, base, block=20, it=2000, seed=1):
    """idx_r: [(bar index, r)]。按 20 根一塊重抽，回傳超額R 的 95% 區間。"""
    blocks = {}
    for i, r in idx_r:
        blocks.setdefault(i // block, []).append(r)
    keys = list(range(n_bars // block + 1))
    rnd = random.Random(seed)
    res = []
    for _ in range(it):
        tot = cnt = 0
        for _ in keys:
            v = blocks.get(rnd.choice(keys))
            if v:
                tot += sum(v); cnt += len(v)
        if cnt:
            res.append(tot / cnt - base)
    res.sort()
    return res[int(0.025 * len(res))], res[int(0.975 * len(res))]


def main():
    net = F.load_inst()
    b = F.prep(T.rd(os.path.join(F.HIST, "tx_1d.csv"), sym="TX"))
    nv = [net.get(x["t"]) for x in b]
    z = [None] * len(b)
    for i in range(70, len(b)):
        if nv[i] is None or nv[i - 5] is None:
            continue
        ch = [nv[k] - nv[k - 5] for k in range(i - 60, i) if nv[k] is not None and nv[k - 5] is not None]
        if len(ch) < 40:
            continue
        m = sum(ch) / len(ch); sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** 0.5
        z[i] = (nv[i] - nv[i - 5]) / sd if sd else None
    valid = [i for i in range(len(b)) if z[i] is not None and i + 21 < len(b)]
    out = []
    for sg in (1, -1):
        fx = {i: F.fixed_exit(b, i, sg, "open") for i in valid}
        hold = {L: {i: (b[i + L]["o"] - b[i + 1]["o"]) * sg / b[i]["atr"] for i in valid} for L in (5, 10, 20)}
        bases = {"固定出場": sum(v for v in fx.values() if v is not None) / sum(1 for v in fx.values() if v is not None)}
        for L in hold:
            bases[f"抱{L}天"] = sum(hold[L].values()) / len(hold[L])
        for th in (0.5, 1.0, 1.5, 2.0):
            on = {i: z[i] * sg > th for i in valid}
            for first in (False, True):
                idx = [i for i in valid if on[i] and (not first or not on.get(i - 1, False))]
                for kind in ["固定出場"] + [f"抱{L}天" for L in hold]:
                    src = fx if kind == "固定出場" else hold[int(kind[1:-1])]
                    ir = [(i, src[i]) for i in idx if src[i] is not None]
                    if len(ir) < 10:
                        continue
                    rs = [r for _, r in ir]; ev = sum(rs) / len(rs); base = bases[kind]
                    lo, hi = block_ci(ir, len(b), base)
                    yrs = {}
                    for i, r in ir:
                        yrs.setdefault(b[i]["t"][:4], []).append(r)
                    good = sum(1 for v in yrs.values() if len(v) >= 3 and sum(v) / len(v) > base)
                    tot = sum(1 for v in yrs.values() if len(v) >= 3)
                    out.append({"side": "多（外資大增）" if sg == 1 else "空（外資大減）", "threshold": th, "only_first_day": first,
                                "exit": kind, "n": len(rs), "ev": round(ev, 3), "base": round(base, 3), "excess": round(ev - base, 3),
                                "ci_lo": round(lo, 3), "ci_hi": round(hi, 3), "years_good": good, "years": tot})
    with open(os.path.join(F.OUTD, "flow_robust.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    for r in out:
        print(r["side"], r["threshold"], "首日" if r["only_first_day"] else "每天", r["exit"], r["n"], r["excess"], (r["ci_lo"], r["ci_hi"]), f'{r["years_good"]}/{r["years"]}')


if __name__ == "__main__":
    main()
