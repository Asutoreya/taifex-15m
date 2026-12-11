"""
用最新的 15 分K 判斷交易日誌裡的均線型態。
每個型態寫成做多版；做空版把價格上下翻轉後套同一組條件。
回傳每個型態的各項條件是否成立：全部成立＝成立，只差一項＝形成中。
"""
from datetime import datetime, timedelta

MAS = [5, 20, 60, 120, 200, 240]
PAIRS = [  # (做多名稱, 做空名稱, 偵測函式名稱)
    ("量增紅K貫穿四線", "量增黑K跌破四線", "four"),
    ("多頭排列拉回不破", "空頭排列反彈受阻", "align_pull"),
    ("黃金交叉", "死亡交叉", "gold"),
    ("中期金叉", "中期死叉", "mid_gold"),
    ("假跌破拉回", "假突破拉回", "fake_break"),
    ("跳空突破", "跳空跌破", "gap"),
    ("糾結後噴出", "糾結後下殺", "squeeze"),
    ("前高帶量突破", "前低帶量跌破", "high_break"),
    ("急殺止穩", "急漲止漲", "capitulation"),
    ("站上240MA後回測不破", "跌破240MA後反彈不過", "ma240_retest"),
    ("突破前高後量縮回踩", "跌破前低後量縮反抽", "break_pullback"),
    ("多頭吞噬站回20MA", "空頭吞噬跌破20MA", "engulf"),
    ("低檔連三紅站上20MA", "高檔連三黑跌破20MA", "three"),
    ("緩升逐線站穩", "緩跌逐線破位", "slow_climb"),
]


def mirror(bars):
    out = []
    for b in bars:
        m = {"t": b["t"], "o": -b["o"], "c": -b["c"], "h": -b["l"], "l": -b["h"], "v": b["v"], "s": b["s"]}
        for p in MAS:
            x = b.get(f"ma{p}")
            m[f"ma{p}"] = -x if x is not None else None
        out.append(m)
    return out


class S:
    def __init__(self, bars):
        self.b = bars

    def ma(self, p, i):
        return self.b[i].get(f"ma{p}")

    def avgv(self, a, z):
        xs = [self.b[i]["v"] for i in range(max(0, a), z + 1)]
        return sum(xs) / len(xs) if xs else 0

    def maxh(self, a, z):
        return max(self.b[i]["h"] for i in range(max(0, a), z + 1))

    def minl(self, a, z):
        return min(self.b[i]["l"] for i in range(max(0, a), z + 1))


def det(name, s, K):
    b, ma = s.b, s.ma
    o, h, l, c, v = (b[K][k] for k in "ohlcv")
    red = c > o
    pc = abs(c)  # 價格尺度：做空版價格上下翻轉成負數，容許誤差要用絕對值
    av20 = s.avgv(K - 20, K - 1)
    if any(ma(p, K) is None for p in MAS):
        return None
    if name == "four":
        mas = [ma(p, K) for p in (60, 120, 200, 240)]
        return {"一根K收盤站上60/120/200/240MA": c > max(mas) and o < max(mas) and b[K - 1]["c"] < max(mas),
                "長紅K": red and (c - o) >= 0.6 * (h - l) and (h - l) > 0, "量≥1.5倍均量": v >= 1.5 * av20,
                "量為近10根最大": v >= max(x["v"] for x in b[K - 9:K + 1])}
    if name == "align_pull":
        return {"5>20>60>120>200>240MA": all(ma(MAS[i], K) > ma(MAS[i + 1], K) for i in range(5)),
                "拉回不破20MA": s.minl(K - 6, K - 1) >= ma(20, K) - 0.0008 * pc and s.minl(K - 6, K - 1) <= ma(20, K) + 0.003 * pc,
                "拉回量縮到均量8成以下": s.avgv(K - 6, K - 1) < 0.8 * s.avgv(K - 26, K - 7), "收紅站上5MA": red and c > ma(5, K),
                "進場K量回到均量以上": v >= s.avgv(K - 26, K - 7)}
    if name == "gold":
        cross = any(ma(5, i - 1) is not None and ma(5, i - 1) <= ma(20, i - 1) and ma(5, i) > ma(20, i) for i in (K - 1, K))
        return {"5MA上穿20MA": cross, "兩線都在60MA之上": ma(5, K) > ma(60, K) and ma(20, K) > ma(60, K), "收紅K": red, "量比前3根增3成以上": v >= 1.3 * s.avgv(K - 3, K - 1)}
    if name == "mid_gold":
        cross = any(ma(60, i - 1) <= ma(120, i - 1) and ma(60, i) > ma(120, i) for i in range(K - 3, K + 1))
        return {"60MA上穿120MA": cross, "股價站上兩線": c > max(ma(60, K), ma(120, K)), "量緩步增加": s.avgv(K - 5, K) > s.avgv(K - 25, K - 6),
                "中長紅K": red and (c - o) >= 0.5 * (h - l)}
    if name == "fake_break":
        body = abs(c - o)
        return {"盤中跌破20MA或60MA、收盤站回": (l < ma(20, K) and c > ma(20, K)) or (l < ma(60, K) and c > ma(60, K)),
                "長下影線≥實體2倍、收紅": (min(o, c) - l) >= 2 * max(body, 1) and red, "跌破時放量": v >= 1.5 * av20}
    if name == "gap":
        return {"開盤第一根跳空": b[K]["t"][-5:] in ("08:45", "15:00") and l > b[K - 1]["h"], "整根在200MA之上": l > ma(200, K),
                "開盤量≥2倍": v >= 2 * av20}
    if name == "squeeze":
        sp = []
        for i in range(K - 8, K):
            a = [ma(5, i), ma(20, i), ma(60, i)]
            sp.append((max(a) - min(a)) / abs(b[i]["c"]) * 100)
        # 指數 4 萬點時 0.5% 約 200 點太寬，改用 0.3%；只算剛突破的那一根
        first_bar = b[K]["t"][-5:] in ("08:45", "15:00")  # 開盤第一根歸「跳空」型態
        return {"5/20/60MA糾結（差距<0.5%）": max(sp) < 0.25, "長紅突破糾結區": red and (c - o) >= 0.6 * (h - l) and not first_bar and c > s.maxh(K - 12, K - 1) and b[K - 1]["c"] <= s.maxh(K - 13, K - 2),
                "量≥2倍": v >= 2 * s.avgv(K - 12, K - 1)}
    if name == "high_break":
        return {"收盤突破近20根最高點": c > s.maxh(K - 20, K - 1), "量≥1.5倍且創近期新高": v >= 1.5 * av20 and v >= max(x["v"] for x in b[K - 10:K]),
                "240MA翻揚": ma(240, K) > ma(240, K - 5)}
    if name == "capitulation":
        downs = sum(1 for i in range(K - 6, K - 1) if b[i]["c"] < b[i - 1]["c"])
        drop = (s.maxh(K - 12, K - 6) - s.minl(K - 6, K - 1)) / pc
        return {"連跌後5MA走平": downs >= 3 and drop >= 0.008 and s.minl(K - 6, K - 1) <= s.minl(K - 40, K - 7) and abs(ma(5, K) - ma(5, K - 2)) < 0.0008 * pc,
                "收紅站回5MA": red and c > ma(5, K) and b[K - 1]["c"] <= ma(5, K - 1),
                "地量後量回溫": b[K - 1]["v"] <= min(x["v"] for x in b[K - 6:K - 1]) * 1.2 and v > b[K - 1]["v"]}
    if name == "ma240_retest":
        m = ma(240, K)
        crossed = any(b[i - 1]["c"] < ma(240, i - 1) and b[i]["c"] > ma(240, i) and b[i]["v"] >= 1.5 * s.avgv(i - 20, i - 1) for i in range(K - 22, K - 3))
        lo = s.minl(K - 8, K - 1)
        return {"已帶量站上240MA": crossed, "回測時收盤守住240MA": lo <= m + 0.0015 * pc and min(x["c"] for x in b[K - 8:K + 1]) > m,
                "回測量縮到均量7成以下": s.avgv(K - 6, K - 1) < 0.7 * s.avgv(K - 26, K - 7),
                "轉強紅K收過前一根高點、量≥1.3倍": red and c > b[K - 1]["h"] and v >= 1.3 * av20}
    if name == "break_pullback":
        lvl = s.maxh(K - 40, K - 15)
        bk = [i for i in range(K - 14, K - 3) if b[i]["c"] > lvl and b[i - 1]["c"] <= lvl and b[i]["v"] >= 1.5 * s.avgv(i - 20, i - 1)]
        broke = bool(bk) and c > lvl
        bv = b[bk[0]]["v"] if bk else 1e18
        return {"已突破前高": broke, "回踩不破前高": s.minl(K - 4, K) >= lvl - 0.0005 * pc and s.minl(K - 4, K) <= lvl + 0.003 * pc,
                "回踩量<突破量一半": s.avgv(K - 4, K - 1) < 0.5 * bv,
                "在20/60MA之上、20MA上揚": c > ma(20, K) and c > ma(60, K) and ma(20, K) > ma(20, K - 5),
                "再上攻紅K量回升": red and v > s.avgv(K - 3, K - 1)}
    if name == "engulf":
        p = b[K - 1]
        return {"紅K實體包住前一根黑K": p["c"] < p["o"] and o <= p["c"] and c >= p["o"] and red, "收盤站上20MA": c > ma(20, K) and p["c"] < ma(20, K - 1),
                "量大於前一根": v > p["v"]}
    if name == "three":
        return {"連3根紅K逐根收高": all(b[i]["c"] > b[i]["o"] and b[i]["c"] > b[i - 1]["c"] for i in (K - 2, K - 1, K)),
                "第3根站上20MA": c > ma(20, K) and b[K - 1]["c"] <= ma(20, K - 1) + 0.0003 * abs(ma(20, K - 1)),
                "量逐根增加": b[K - 2]["v"] < b[K - 1]["v"] < v}
    if name == "slow_climb":
        def first_cross(p):
            for i in range(K - 60, K + 1):
                if ma(p, i - 1) is not None and b[i - 1]["c"] <= ma(p, i - 1) and b[i]["c"] > ma(p, i):
                    return i
            return -1
        xs = [first_cross(p) for p in (20, 60, 120, 200, 240)]
        bodies = max(abs(x["c"] - x["o"]) for x in b[K - 60:K - 6])
        avgbody = sum(abs(x["c"] - x["o"]) for x in b[K - 120:K - 60]) / 60
        return {"慢慢依序站上20→240MA（無大K）": all(x > 0 for x in xs) and xs == sorted(xs) and bodies < 3 * max(avgbody, 1),
                "回測不破20MA、5/20/60MA翻揚": all(c > ma(p, K) for p in MAS) and s.minl(K - 6, K - 1) >= ma(20, K) - 0.0008 * pc
                and ma(20, K) > ma(20, K - 5) and ma(60, K) > ma(60, K - 5) and ma(5, K) > ma(20, K),
                "爬升量小、回測量縮、進場K量回升": s.avgv(K - 6, K - 1) < s.avgv(K - 40, K - 7) and v > s.avgv(K - 6, K - 1) and red}
    return None


def done_at(name, s, K):
    """K 這根型態是否完全成立（例外當不成立）"""
    try:
        r = det(name, s, K)
    except (TypeError, ValueError, IndexError):
        return False
    return bool(r) and all(r.values())


def scan(bars, names_idx):
    s = S(bars)
    out = []
    n = len(bars)
    if n < 300:
        return out
    for long_n, short_n, key in PAIRS:
        name = (long_n, short_n)[names_idx]
        best = None
        for age, K in enumerate((n - 1, n - 2, n - 3)):
            try:
                r = det(key, s, K)
            except (TypeError, ValueError, IndexError):
                r = None
            if not r:
                continue
            miss = [k for k, ok in r.items() if not ok]
            if not miss:
                if done_at(key, s, K - 1):
                    continue  # 前一根也成立＝型態延續中，不是新的進場點
                best = {"name": name, "status": "成立", "barsAgo": age, "time": bars[K]["t"], "missing": []}
                break
            if age == 0 and len(miss) == 1 and len(r) >= 3:
                best = {"name": name, "status": "形成中", "barsAgo": 0, "time": bars[K]["t"], "missing": miss}
        if best:
            out.append(best)
    return out


def scan60(b60, last15_t):
    """1 小時K型態（和 15 分K同一套偵測）。只用已走完的 1 小時K：
    最後一根 1 小時K只有在「已走完的最後一根 15 分K」是它的第 4 根（整點起算 +45 分）時才算走完。
    日盤 08:45 起算、夜盤 15:00 起算，每小時剛好 4 根 15 分K（日盤最後一根 12:45 含 13:30 那根）。"""
    if not b60:
        return {"long60": [], "short60": []}
    done = b60
    last_end = (datetime.strptime(b60[-1]["t"], "%Y-%m-%d %H:%M") + timedelta(minutes=45)).strftime("%Y-%m-%d %H:%M")
    if last15_t != last_end:
        done = b60[:-1]
    return {"long60": scan(done, 0), "short60": scan(mirror(done), 1), "last60Done": done[-1]["t"] if done else None}


def r1(x):
    return None if x is None else round(x, 1)


def trend_1h(b60):
    """方向判斷（統一標準）：1小時K收盤 vs 1小時60MA，加 60MA 斜率（和 3 根前比）。
    多方＝收盤在 1小時60MA 之上且 60MA 上揚；空方＝收盤在 1小時60MA 之下且 60MA 下行；其餘＝盤整。"""
    if len(b60) < 64:
        return {"dir": "unknown", "text": "1小時K資料不足"}
    k = b60[-1]
    c, m60 = k["c"], k.get("ma60")
    m60p = b60[-4].get("ma60")
    if m60 is None or m60p is None:
        return {"dir": "unknown", "text": "1小時K資料不足"}
    slope = r1(m60 - m60p)
    base = {"ma60_1h": r1(m60), "ma60_1h_slope3": slope, "close_1h": c}
    if c > m60 and m60 > m60p:
        return {"dir": "up", "text": f"多方：1小時K收盤 {c:g} 在 1小時60MA（{m60:.0f}）之上，60MA 上揚", **base}
    if c < m60 and m60 < m60p:
        return {"dir": "down", "text": f"空方：1小時K收盤 {c:g} 在 1小時60MA（{m60:.0f}）之下，60MA 下行", **base}
    side = "之上" if c > m60 else "之下"
    tilt = "上揚" if m60 > m60p else ("下行" if m60 < m60p else "走平")
    return {"dir": "range", "text": f"盤整：收盤在 1小時60MA（{m60:.0f}）{side}，但 60MA {tilt}，方向不一致", **base}


def snapshot(b15, b60):
    snap = {"generated": datetime.utcnow().isoformat() + "Z", "source": "臺灣期貨交易所 前30個交易日期貨每筆成交資料（TX 近月）"}
    if len(b15) < 30:
        snap["error"] = "15分K資料不足"
        return snap
    k = b15[-1]
    n = len(b15)
    c = k["c"]
    pos = {f"ma{p}": {"value": r1(k.get(f"ma{p}")), "above": (c > k[f"ma{p}"]) if k.get(f"ma{p}") is not None else None,
                       "slope5": r1(k[f"ma{p}"] - b15[-6][f"ma{p}"]) if k.get(f"ma{p}") is not None and b15[-6].get(f"ma{p}") is not None else None}
           for p in MAS}
    vals = [(p, k.get(f"ma{p}")) for p in MAS if k.get(f"ma{p}") is not None]
    order = " > ".join(f"{p}" for p, _ in sorted(vals, key=lambda x: -x[1]))
    av20 = sum(x["v"] for x in b15[-21:-1]) / 20
    # 上一個盤別
    cur_ses_start = n - 1
    while cur_ses_start > 0 and b15[cur_ses_start - 1]["s"] == k["s"] and \
            (datetime.strptime(k["t"], "%Y-%m-%d %H:%M") - datetime.strptime(b15[cur_ses_start - 1]["t"], "%Y-%m-%d %H:%M")).total_seconds() < 16 * 3600:
        cur_ses_start -= 1
    prev = b15[max(0, cur_ses_start - 1)]
    pstart = cur_ses_start - 1
    while pstart > 0 and b15[pstart - 1]["s"] == prev["s"]:
        pstart -= 1
    cur = b15[cur_ses_start:]
    prv = b15[pstart:cur_ses_start]
    snap.update({
        "last": {"time": k["t"], "session": "日盤" if k["s"] == "day" else "夜盤", "contract": k["m"], "o": k["o"], "h": k["h"], "l": k["l"], "c": c, "v": k["v"],
                 "volRatio": round(k["v"] / av20, 2) if av20 else None},
        "ma": pos,
        "maOrder": order,
        "session": {"name": "日盤" if k["s"] == "day" else "夜盤", "open": cur[0]["o"], "high": max(x["h"] for x in cur), "low": min(x["l"] for x in cur),
                    "bars": len(cur)},
        "prevSession": {"name": "日盤" if prv and prv[0]["s"] == "day" else "夜盤", "high": max(x["h"] for x in prv) if prv else None,
                        "low": min(x["l"] for x in prv) if prv else None, "close": prv[-1]["c"] if prv else None},
        "levels": {"high20": max(x["h"] for x in b15[-21:-1]), "low20": min(x["l"] for x in b15[-21:-1]),
                   "high80": max(x["h"] for x in b15[-81:-1]), "low80": min(x["l"] for x in b15[-81:-1])},
        "trend1h": trend_1h(b60),
        "long": scan(b15, 0),
        "short": scan(mirror(b15), 1),
        **scan60(b60, b15[-1]["t"]),
        "bars15": [{k2: (r1(x[k2]) if k2.startswith("ma") else x[k2]) for k2 in ["t", "o", "h", "l", "c", "v", "s"] + [f"ma{p}" for p in MAS]} for x in b15[-80:]],
        "bars60": [{k2: (r1(x[k2]) if k2.startswith("ma") else x[k2]) for k2 in ["t", "o", "h", "l", "c", "v"] + ["ma20", "ma60", "ma240"]} for x in b60[-24:]],
        "count15": n,
    })
    return snap
