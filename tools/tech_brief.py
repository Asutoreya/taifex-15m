"""
技術面摘要（給「台指期技術面更新」「台指期市場環境更新」兩個排程任務用，省 token）。

把原本要 Claude 自己做的固定計算改由程式做：選較新的資料檔、ATR14、停損緩衝 BUF、
均線清單、asOf 格式、資料延遲檢查、成立型態的訊號K數值、未平倉部位的點數與 R 倍數。
Claude 只需要讀這份精簡輸出，再補上需要判斷的文字（comment、entry 停損、verdict）。

用法：
  python tools/tech_brief.py --latest L.json --intraday I.json --nq N.json [--positions P.json] [--now 2026-12-08T15:30] [--bars 24]
輸出：一份 JSON（stdout）。
  tech：可直接寫進 meta/tech 的固定欄位（comment、levels、long/short 的 entry、positions 由 Claude 補）
  helper：Claude 判讀用的資料（最近K線、型態訊號K、BUF、候選價位、部位數字）
"""
import argparse, json, sys
from datetime import datetime, timedelta, timezone

MAS = [5, 20, 60, 120, 200, 240]
WD = "一二三四五六日"
TPE = timezone(timedelta(hours=8))


def load(p):
    if not p:
        return None
    try:
        with open(p) as f:
            j = json.load(f)
        return j if j.get("last") else None
    except Exception:
        return None


def t2dt(t):
    return datetime.strptime(t, "%Y-%m-%d %H:%M")


def as_of(t):
    d = t2dt(t)
    return f"{d.month}/{d.day}（{WD[d.weekday()]}）{d:%H:%M}"


def num(x):
    if x is None:
        return None
    return int(x) if float(x).is_integer() else x


def atr14(bars, partial):
    """最近 14 根已走完K的 ATR（TR＝max(高−低, |高−前收|, |低−前收|)），四捨五入到整數"""
    b = bars[:-1] if partial else bars
    if len(b) < 15:
        return None
    trs = []
    for i in range(len(b) - 14, len(b)):
        h, l, pc = b[i]["h"], b[i]["l"], b[i - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return round(sum(trs) / 14)


def regime(bars, partial):
    """15分K盤勢狀態（回放研究 tools/signal_study.py 的同一套指標，只用已走完的K）：
    er16＝近16根淨移動÷每根移動總和（效率，越低越盤）；box20＝近20根高低差÷ATR14；x20＝近20根收盤穿越15分20MA次數；
    pos＝最後收盤在近20根箱子的位置（0＝箱底、1＝箱頂）。
    狀態：大段＝er16>0.4 或 box20>6（已走一大段，追價差）；盤整＝er16<0.25；其餘＝趨勢。"""
    b = bars[:-1] if partial else bars
    if len(b) < 21:
        return None
    i = len(b) - 1
    trs = [max(b[k]["h"] - b[k]["l"], abs(b[k]["h"] - b[k - 1]["c"]), abs(b[k]["l"] - b[k - 1]["c"])) for k in range(i - 13, i + 1)]
    atr = sum(trs) / 14
    moves = sum(abs(b[k]["c"] - b[k - 1]["c"]) for k in range(i - 15, i + 1))
    er = abs(b[i]["c"] - b[i - 16]["c"]) / moves if moves else 0
    w = b[i - 19:i + 1]
    hi, lo = max(x["h"] for x in w), min(x["l"] for x in w)
    box = (hi - lo) / atr if atr else None
    x20 = 0
    for k in range(i - 19, i + 1):
        m0, m1 = b[k - 1].get("ma20"), b[k].get("ma20")
        if m0 is not None and m1 is not None and (b[k - 1]["c"] - m0) * (b[k]["c"] - m1) < 0:
            x20 += 1
    pos = (b[i]["c"] - lo) / (hi - lo) if hi > lo else 0.5
    if er > 0.4 or (box is not None and box > 6):
        state, text = "大段", "近4小時已走一大段：不追，等拉回到15分20MA附近或箱子另一側再找型態"
    elif er < 0.25:
        state, text = "盤整", "15分K盤整：只在箱子邊緣、順1小時方向做（空在箱頂、多在箱底）；箱子中間和追到箱邊都不做"
    else:
        state, text = "趨勢", "15分K有走勢：照型態做，順1小時方向"
    return {"state": state, "text": text, "er16": round(er, 2), "box20": round(box, 1) if box is not None else None,
            "x20": x20, "hi20": num(hi), "lo20": num(lo), "pos": round(pos, 2), "bar": b[i]["t"]}


TP_MIN_R = 1.0   # 停利關鍵價位至少離進場幾 R（回放：台指 ≥1R 的最近關鍵價 +0.20R，固定 2R +0.10R）


def tp_levels(bars, partial):
    """停利候選關鍵價位：近20／40／80根前高前低（不含最後一根已走完的K）與 15分60／120／200／240MA。
    回傳 {"long": [{name, value}]（現價之上，近到遠）, "short": [...]（現價之下，近到遠）, "close": 現價}"""
    b = bars[:-1] if partial else bars
    if len(b) < 21:
        return None
    last, prev = b[-1], b[:-1]
    close = last["c"]
    cands = []
    for n in (20, 40, 80):
        w = prev[-n:]
        if len(w) >= n // 2:
            cands.append((f"近{n}根高", max(x["h"] for x in w)))
            cands.append((f"近{n}根低", min(x["l"] for x in w)))
    for m in ("ma60", "ma120", "ma200", "ma240"):
        if last.get(m) is not None:
            cands.append((f"15分{m[2:]}MA", round(last[m])))
    out = {"close": num(close), "long": [], "short": []}
    seen = set()
    for name, v in sorted(cands, key=lambda c: abs(c[1] - close)):
        side = "long" if v > close else "short" if v < close else None
        if not side or (side, v) in seen:
            continue
        seen.add((side, v))
        out[side].append({"name": name, "value": num(v)})
    return out


def pick_target(levels, side, ent, stop, min_r=TP_MIN_R):
    """離進場至少 min_r 個 R、方向正確的最近關鍵價；沒有就用 2R。回傳 {price, name, R}"""
    risk = abs(ent - stop)
    if risk <= 0:
        return None
    sg = 1 if side == "long" else -1
    for lv in (levels or {}).get(side, []):
        r = (lv["value"] - ent) * sg / risk
        if r >= min_r:
            return {"price": lv["value"], "name": lv["name"], "R": round(r, 1)}
    return {"price": num(round(ent + sg * 2 * risk)), "name": "2R（前方沒有夠遠的關鍵價）", "R": 2.0}


def mas_list(snap):
    out = []
    for p in MAS:
        m = (snap.get("ma") or {}).get(f"ma{p}") or {}
        if m.get("value") is not None:
            out.append({"name": f"{p}MA", "value": num(m["value"]), "above": m.get("above"), "slope5": m.get("slope5")})
    return out


def compact_bars(bars, n):
    keys = ["t", "o", "h", "l", "c", "v"] + [f"ma{p}" for p in MAS]
    rows = [[(x.get(k)[5:] if k == "t" else num(x.get(k))) for k in keys] for x in bars[-n:]]
    return {"cols": keys, "rows": rows}


def trading_now(now):
    """台指交易時段：週一到週五日盤 08:45–13:45、夜盤 15:00–翌日 05:00（週六清晨也算）"""
    wd, hm = now.weekday(), now.hour * 60 + now.minute
    day = wd < 5 and 8 * 60 + 45 <= hm <= 13 * 60 + 45
    night = (wd < 5 and hm >= 15 * 60) or (1 <= wd <= 5 and hm <= 5 * 60)
    return day or night


def weekday_hours_between(a, b):
    """a→b 之間不含週六日的小時數（粗略，用來判斷 30 小時沒更新）"""
    h, t = 0.0, a
    while t < b:
        nxt = min(b, t + timedelta(hours=1))
        if t.weekday() < 5:
            h += (nxt - t).total_seconds() / 3600
        t = nxt
    return h


def pick_tx(l, i):
    """比較 last.time，用較新的那份；一樣新就用 latest.json"""
    if l and i:
        return (i, "intraday") if i["last"]["time"] > l["last"]["time"] else (l, "latest")
    if i:
        return i, "intraday"
    if l:
        return l, "latest"
    return None, None


def signal_bars(snap):
    """成立且 barsAgo≤1 的型態：附上訊號K（型態判定的那根）與當下各條15分均線，給 Claude 算停損"""
    by_t = {x["t"]: x for x in snap.get("bars15", [])}
    out = []
    for side in ("long", "short"):
        for p in snap.get(side) or []:
            if p.get("status") == "成立" and p.get("barsAgo", 9) <= 1:
                k = by_t.get(p.get("time"))
                out.append({"side": side, "name": p["name"], "barsAgo": p["barsAgo"], "signalBar": {
                    kk: (k[kk][5:] if kk == "t" else num(k.get(kk))) for kk in ["t", "o", "h", "l", "c", "v"] + [f"ma{q}" for q in MAS]} if k else None})
    return out


def pattern_list(snap):
    return {side: [{"name": p["name"], "status": p["status"], "barsAgo": p["barsAgo"], "missing": p.get("missing", [])}
                   for p in (snap.get(side) or [])] for side in ("long", "short")}


def positions_helper(pos, close, snap, dir1h):
    out = []
    ma20 = ((snap.get("ma") or {}).get("ma20") or {}).get("value")
    for p in pos or []:
        try:
            e, sp = float(p["entryPrice"]), float(p.get("stopPrice") or p.get("initStop"))
            init = float(p.get("initStop") or sp)
            sgn = 1 if p.get("dir") in ("做多", "long", "多") else -1
        except (KeyError, TypeError, ValueError):
            out.append({"id": p.get("id"), "error": "部位欄位不完整"})
            continue
        R = abs(e - init) or None
        pts = round((close - e) * sgn, 1)
        to_stop = round((close - sp) * sgn, 1)
        out.append({
            "id": p.get("id"), "dir": p.get("dir"), "size": p.get("size"),
            "pts": num(pts), "R": round(pts / R, 2) if R else None, "riskPts": num(R),
            "toStopPts": num(to_stop), "toStopR": round(to_stop / R, 2) if R else None,
            "stopAtOrBeyondEntry": (sp - e) * sgn >= 0,
            "vs15m20MA": None if ma20 is None else ("之上" if close > ma20 else "之下"),
            "against1h": (sgn == 1 and dir1h == "down") or (sgn == -1 and dir1h == "up"),
            "tradingMinutesHeld": p.get("tradingMinutesHeld"),
        })
    return out


def build(l, i, n, pos, now, nbars=24):
    out = {"now": now.strftime("%Y-%m-%d %H:%M"), "tradingNow": trading_now(now)}
    snap, which = pick_tx(l, i)
    notes = []
    if not snap:
        out["tech"] = {"note": "台指 latest.json、intraday.json 都讀不到，資料沒更新"}
        out["stale"] = True
    else:
        last = snap["last"]
        intra = snap.get("intraday") or {}
        partial = bool(which == "intraday" and intra.get("lastBarPartial"))
        atr = atr14(snap.get("bars15", []), partial)
        lag_min = round((now - t2dt(last["time"])).total_seconds() / 60)
        stale30 = weekday_hours_between(t2dt(last["time"]), now) > 30
        out["stale"] = stale30
        if stale30:
            notes.append(f"資料沒更新：最後一根K {last['time']}")
        elif out["tradingNow"] and lag_min > 45 + 15:  # last.time 是K的開始時間，多 15 分鐘
            notes.append(f"盤中資料延遲約 {lag_min - 15} 分鐘（最後一根K {last['time']}）")
        if partial:
            notes.append("最後一根K還沒走完（盤中暫時）")
        t1 = snap.get("trend1h") or {}
        tech = {
            "asOf": as_of(last["time"]),
            "source": "盤中" if which == "intraday" and (intra.get("barsAdded") or 0) > 0 else "收盤後",
            "partial": partial,
            "session": last.get("session"),
            "close": num(last["c"]),
            "atr": atr,
            "maOrder": snap.get("maOrder"),
            "dir1h": t1.get("dir"),
            "ma60_1h": t1.get("ma60_1h"),
            "trend1h": t1.get("text"),
            "foreign": (snap.get("foreign") or {}).get("text"),
            "foreignSignal": (snap.get("foreign") or {}).get("signal"),
            "foreignZ": (snap.get("foreign") or {}).get("z"),
            "foreignDate": (snap.get("foreign") or {}).get("date"),
            "mas": [{k: m[k] for k in ("name", "value", "above")} for m in mas_list(snap)],
            **pattern_list(snap),
            "regime": regime(snap.get("bars15", []), partial),
            "tpLevels": tp_levels(snap.get("bars15", []), partial),
        }
        if which == "intraday":
            tech["fetchedAt"] = intra.get("asOf")
        out["tech"] = tech
        buf = max(10, round(0.3 * atr)) if atr else 10
        lv = snap.get("levels") or {}
        ses, prv = snap.get("session") or {}, snap.get("prevSession") or {}
        out["helper"] = {
            "file": which, "lagMin": lag_min, "lastBar": last, "BUF": buf,
            "ma15": mas_list(snap),
            "trend1hRaw": t1,
            "levelCandidates": {
                f"本盤({ses.get('name')})高": ses.get("high"), f"本盤({ses.get('name')})低": ses.get("low"),
                f"前一盤({prv.get('name')})高": prv.get("high"), f"前一盤({prv.get('name')})低": prv.get("low"),
                f"前一盤({prv.get('name')})收": prv.get("close"),
                "近20根高": lv.get("high20"), "近20根低": lv.get("low20"), "近80根高": lv.get("high80"), "近80根低": lv.get("low80"),
                "1小時60MA": t1.get("ma60_1h")},
            "entryCandidates": signal_bars(snap),
            "bars15": compact_bars(snap.get("bars15", []), nbars),
            "positions": positions_helper(pos, last["c"], snap, t1.get("dir")),
        }
    out["notes"] = notes

    # 小那
    if not n or n.get("error"):
        out["nq"] = {"note": "小那資料讀不到" + (f"：{n.get('error')}" if n and n.get("error") else "")}
    else:
        nl, nn, t1 = n["last"], n.get("nq") or {}, n.get("trend1h") or {}
        nlag_h = (now - t2dt(nl["time"])).total_seconds() / 3600
        # 週末與 CME 每日休市 06:00–07:00 不算延遲
        weekend = now.weekday() == 5 and now.hour >= 6 or now.weekday() == 6 or (now.weekday() == 0 and now.hour < 7)
        nnotes = []
        if nlag_h > 2 and not weekend and not (6 <= now.hour < 9):
            nnotes.append(f"小那資料停在 {nl['time']}，比現在早 {nlag_h:.1f} 小時")
        if nn.get("lastBarPartial"):
            nnotes.append("最後一根盤中暫時")
        out["nq"] = {
            "asOf": as_of(nl["time"]), "session": nl.get("session"), "close": num(nl["c"]),
            "delayMin": nn.get("delayMin"), "dir": t1.get("dir"), "trend1h": t1.get("text"),
            "maOrder": n.get("maOrder"),
            "mas": [{k: m[k] for k in ("name", "value", "above")} for m in mas_list(n)],
            **pattern_list(n),
            "noteFacts": nnotes,
        }
        out["nqBars15"] = compact_bars(n.get("bars15", []), 12)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--latest"); ap.add_argument("--intraday"); ap.add_argument("--nq")
    ap.add_argument("--positions"); ap.add_argument("--now"); ap.add_argument("--bars", type=int, default=24)
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(TPE)
    now = now.astimezone(TPE).replace(tzinfo=None) if now.tzinfo else now
    pos = None
    if a.positions:
        try:
            pj = json.load(open(a.positions))
            pos = pj.get("openPositions", pj) if isinstance(pj, dict) else pj
        except Exception as e:  # noqa
            print(f"positions 檔讀不到：{e}", file=sys.stderr)
    out = build(load(a.latest), load(a.intraday), load(a.nq), pos, now, a.bars)
    print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
