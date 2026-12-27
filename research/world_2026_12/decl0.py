"""規則（停損、口數、濾網、補倉、放空、抱 ETF 都不變）＋沒用的假外資訊號，放到日經、恆生、上證、韓國 2001～2026 的完整日K。存 SP/decl.pkl：每個市場 {d, c, ma200, F（24 份每天報酬）}。"""
import sys, os, time, pickle
SP = os.environ.get("SP", "/tmp/claude-0/s/928989875439/scratchpad"); RS = SP + "/rs/research/swing_2026_12"
sys.path.insert(0, RS + "/regime"); os.chdir(RS + "/regime")
import base as B
from base import *
RAW = SP + "/raw/idx/"; MK = {"日本": "N225", "香港": "HSI", "中國": "000001_SS", "韓國": "KS11"}


def bars(f):
    out = []
    for r in csv.DictReader(open(RAW + f + ".csv")):
        try: o, h, l, c = [float(r[k]) for k in ("open", "high", "low", "close")]
        except ValueError: continue
        if r["date"] < "2000-01-01" or c <= 0: continue
        o = o if o > 0 else c; out.append({"d": r["date"], "o": o, "h": max(h, o, c), "l": min(x for x in (l, o, c) if x > 0), "c": c})
    return S.add_ma(S.add_ma(swing.add_atr(out)), 200, "ma200")


def one(a):
    nm, seed = a; tx = [b for b in bars(MK[nm]) if b.get("atr")]; es = S.etf_state([{"d": b["d"], "c": b["c"], "a": b["c"]} for b in tx]); fl = HL.filters(tx, SPX, SOXA, VIX)["all"]
    rng = np.random.default_rng(seed); pick = []
    while len(pick) < len(tx): s = rng.integers(0, len(CAL) - 40); pick += CAL[s:s + 40]
    m = dict(zip([b["d"] for b in tx], pick)); g = lambda Z: {d: Z[q] for d, q in m.items() if q in Z}; x = two(tx, es, g(ZT), g(ZO), fl, g(DAY1), "2001-07-02", ks=(1.,)); return nm, x["d"], x["r10"]


if __name__ == "__main__":
    t = time.time(); O = {}
    with Pool(4) as P:
        for nm, d, r in P.imap_unordered(one, [(k, s) for k in MK for s in range(24)], chunksize=2): O.setdefault(nm, {"d": d, "F": []})["F"].append(r)
    for nm in O:
        b = {x["d"]: x for x in bars(MK[nm])}; O[nm]["c"] = [b[d]["c"] for d in O[nm]["d"]]; O[nm]["ma200"] = [b[d].get("ma200") for d in O[nm]["d"]]; O[nm]["F"] = np.array(O[nm]["F"])
    pickle.dump(O, open(SP + "/decl.pkl", "wb")); print("done", round(time.time() - t), {k: (len(v["d"]), v["d"][0], v["d"][-1]) for k, v in O.items()})
