"""
進場訊號推播（ntfy）。由 intraday-loop 每 3 分鐘在抓完資料後呼叫，純程式、不花 token。

條件（全部成立才通知，第一版）：
  1. 台指15分K 有「成立」且 barsAgo==0 的型態（最後一根已走完的K；barsAgo≥1 代表已錯過進場點，不通知）
  1小時K：已走完那根有成立型態就通知（不看評分），見 evaluate60。
  2. 型態評分 ≥ MIN_SCORE（預設 6，分數取自 tools/patterns.txt）
  3. 方向順 1 小時60MA：做多要 trend1h.dir=="up"、做空要 "down"（盤整、不明＝不通知）
  4. 不在開盤前兩根（08:45–09:15、15:00–15:30）與美股開盤 30 分鐘（頁面 hardBlocks 同一套）
  5. 資料不能太舊（最後一根K開始時間距現在 ≤ 40 分鐘），且訊號K收盤後超過 9 分鐘不再通知（不追）
  6. 冷卻：同一根訊號K只通知一次；全部通知間隔 ≥ 15 分鐘；同方向間隔 ≥ 30 分鐘；每個交易日最多 8 則

輔助資訊（有就附上，沒有也不吃掉訊號）：
  - data/setups.json 的 macro.setups（when=="now"）價位區、型態名稱有對到就附在通知裡
  - 小那同名型態是否成立、夜盤小那方向是否逆向
  - 參考停損（訊號K極值 ± BUF）、停損距離與每口虧損金額

環境變數：NTFY_TOPIC（沒設＝只印出不發）、NOTIFY_LIVE=1（沒設＝試跑，只寫紀錄不發）、NTFY_TOKEN（選用）、
          NTFY_SERVER（預設 https://ntfy.sh）、NOTIFY_CLICK（點通知開啟的網址）、NOTIFY_MIN_SCORE、NOTIFY_STATE_EXTRA（repo 外的狀態備份路徑）。
輸出：data/notify_state.json（冷卻狀態）、data/notify_log.jsonl（每次「會通知」的紀錄，保留最近 300 筆）。
"""
import json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPE = timezone(timedelta(hours=8))
MIN_SCORE = int(os.environ.get("NOTIFY_MIN_SCORE", "6"))
TWD_PER_PT = 10
GLOBAL_CD, SIDE_CD, DAY_CAP, MAX_LAG_MIN, MAX_AGE_MIN = 15, 30, 8, 40, 9
LOG_KEEP = 300


# ---------- 讀檔 ----------
def read_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def load_scores(path=None):
    """從 patterns.txt 取型態評分：{(side, name): score}"""
    path = path or os.path.join(ROOT, "tools", "patterns.txt")
    out = {}
    with open(path, encoding="utf-8") as f:
        for ln in f:
            m = re.match(r"^(做多|做空)｜(.+?)（(\d+)分）", ln)
            if m:
                out[("long" if m.group(1) == "做多" else "short", m.group(2))] = int(m.group(3))
    return out


# ---------- 時間 ----------
def t2dt(t):
    return datetime.strptime(t, "%Y-%m-%d %H:%M")


def trading_day_key(now):
    """夜盤屬下一個交易日：15:00 之後算隔天（週五夜盤算下週一）"""
    d = now.date()
    if now.hour * 60 + now.minute >= 14 * 60 + 59:
        d += timedelta(days=1)
        if d.weekday() == 5:
            d += timedelta(days=2)
    return d.isoformat()


def us_open_min(now):
    """美股開盤（美東 09:30）換成台北時間的分鐘數（自動處理夏令），回傳 (起, 迄)，迄＝起＋30"""
    try:
        from zoneinfo import ZoneInfo
        ny = datetime(now.year, now.month, now.day, 9, 30, tzinfo=ZoneInfo("America/New_York"))
        t = ny.astimezone(TPE)
        s = t.hour * 60 + t.minute
    except Exception:
        s = 22 * 60 + 30
    return s, s + 30


def blocked_window(now):
    """開盤前兩根與美股開盤 30 分鐘。回傳原因或 None。以「現在」判斷（進場動作發生的時間）。"""
    m = now.hour * 60 + now.minute
    if 8 * 60 + 45 <= m < 9 * 60 + 15:
        return "日盤開盤前兩根"
    if 15 * 60 <= m < 15 * 60 + 30:
        return "夜盤開盤前兩根"
    s, e = us_open_min(now)
    if s <= m < e:
        return "美股開盤 30 分鐘"
    # 美股開盤落在隔日清晨的情況不會發生（夏令 21:30、冬令 22:30），不處理跨日
    return None


# ---------- 資料選擇 ----------
def pick(l, i):
    if l and i:
        return i if i["last"]["time"] > l["last"]["time"] else l
    return i or l


def atr14(snap):
    bars = snap.get("bars15") or []
    if bars and bars[-1].get("partial"):
        bars = bars[:-1]
    if len(bars) < 15:
        return None
    trs = []
    for k in range(len(bars) - 14, len(bars)):
        h, l, pc = bars[k]["h"], bars[k]["l"], bars[k - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return round(sum(trs) / 14)


# ---------- 判斷 ----------
def ref_stop(snap, c, by_t):
    """參考停損：訊號K極值 ± BUF（BUF＝max(10, 0.3×ATR)）。找不到訊號K回傳 None。"""
    k = by_t.get(c["time"])
    if not k:
        return None
    atr = atr14(snap)
    buf = max(10, round(0.3 * atr)) if atr else 10
    return (k["l"] - buf) if c["side"] == "long" else (k["h"] + buf)


def evaluate(snap, nq, setups, now, scores, state=None, min_score=MIN_SCORE):
    """回傳 dict：{"fire": 通知內容或 None, "why": 沒通知的原因, "candidates": [...]}。state 只讀，不修改。"""
    state = state or {}
    res = {"fire": None, "why": None, "candidates": []}
    if not snap or not snap.get("last"):
        res["why"] = "沒資料"
        return res
    last = snap["last"]
    lag = (now - t2dt(last["time"])).total_seconds() / 60
    if lag > MAX_LAG_MIN:
        res["why"] = f"資料太舊（{lag:.0f} 分鐘）"
        return res
    dir1h = (snap.get("trend1h") or {}).get("dir")
    by_t = {x["t"]: x for x in snap.get("bars15", [])}
    cands = []
    for side in ("long", "short"):
        for p in snap.get(side) or []:
            if p.get("status") != "成立" or p.get("barsAgo") != 0:
                continue
            sc = scores.get((side, p["name"]))
            cands.append({"side": side, "name": p["name"], "score": sc, "time": p["time"]})
    res["candidates"] = cands
    if not cands:
        res["why"] = "沒有 barsAgo=0 的成立型態"
        return res
    ok = []
    reasons = []
    for c in cands:
        if c["score"] is None or c["score"] < min_score:
            reasons.append(f"{c['name']} 評分 {c['score']} < {min_score}")
        elif dir1h != ("up" if c["side"] == "long" else "down"):
            reasons.append(f"{c['name']} 逆 1 小時方向或盤整（{dir1h}）")
        elif (now - t2dt(c["time"])).total_seconds() / 60 - 15 > MAX_AGE_MIN:
            reasons.append(f"{c['name']} 訊號K已收超過 {MAX_AGE_MIN} 分鐘，不追")
        else:
            ok.append(c)
    if not ok:
        res["why"] = "；".join(reasons)
        return res
    bw = blocked_window(now)
    if bw:
        res["why"] = f"禁止時段：{bw}"
        return res
    # 冷卻
    day = trading_day_key(now)
    sent = [x for x in state.get("sent", []) if x.get("day") == day and x.get("tf") != "60"]
    key = lambda c: f"{c['side']}|{c['time']}"
    keys = {x["key"] for x in state.get("sent", [])}
    ok = [c for c in ok if key(c) not in keys]
    if not ok:
        res["why"] = "同一根訊號K已通知過"
        return res
    if len(sent) >= DAY_CAP:
        res["why"] = f"今日已達 {DAY_CAP} 則上限"
        return res
    for x in reversed(state.get("sent", [])):
        if x.get("tf") == "60":
            continue
        age = (now - t2dt(x["at"])).total_seconds() / 60
        if 0 <= age < GLOBAL_CD:
            res["why"] = f"冷卻中（距上一則 {age:.0f} 分鐘）"
            return res
    side = max(ok, key=lambda c: c["score"])["side"]
    for x in reversed(state.get("sent", [])):
        if x.get("tf") == "60":
            continue
        age = (now - t2dt(x["at"])).total_seconds() / 60
        if x["side"] == side and 0 <= age < SIDE_CD:
            res["why"] = f"同方向冷卻中（距上一則 {age:.0f} 分鐘）"
            return res
    ok = sorted([c for c in ok if c["side"] == side], key=lambda c: -c["score"])
    res["fire"] = build_message(snap, nq, setups, ok, side, by_t, dir1h, now)
    return res


def context_flags(snap, sig_time):
    """回放研究（tools/signal_study.py，2026-12-08）在台指、小那、前後半都一致的兩件事，只加警示不擋訊號：
    1. 近4小時已走一大段（近20根箱寬 > 6×ATR 或 近16根效率比 > 0.4）→ 先到1R的比例明顯較低（追價）
    2. 台指夜盤前段（15:00 到美股開盤前）→ 平均R為負；美股開盤後較好"""
    out = {"warn": [], "data": {}}
    try:
        import signal_study as ss
        b = [x for x in snap.get("bars15", []) if not x.get("partial")]
        i = next(k for k in range(len(b) - 1, -1, -1) if b[k]["t"] == sig_time)
        atr = ss.atr14(b, i)
        er, box, x20 = ss.regime(b, i, atr)
        sl = ss.slot("tx", sig_time)
        out["data"] = {"er16": er, "box20": box, "x20": x20, "slot": sl}
        if (box is not None and box > 6) or er > 0.4:
            out["warn"].append(f"⚠ 近4小時已走一大段（箱寬 {box} ATR、效率 {er}）：回放中這種位置追進，先到1R的比例較低")
        if sl == "夜盤前段":
            out["warn"].append("⚠ 夜盤前段（美股開盤前）：回放中這個時段平均是虧的")
    except Exception as e:  # noqa  研究指標失敗不影響通知
        out["data"] = {"error": repr(e)[:120]}
    return out


def build_message(snap, nq, setups, ok, side, by_t, dir1h, now):
    last = snap["last"]
    close = last["c"]
    atr = atr14(snap)
    buf = max(10, round(0.3 * atr)) if atr else 10
    k = by_t.get(ok[0]["time"]) or {}
    lines = []
    names = "、".join(f"{c['name']}（{c['score']}分）" for c in ok)
    lines.append(f"型態：{names}")
    lines.append(f"訊號K {ok[0]['time'][5:]}，現價 {close:g}，1小時方向：{'多' if dir1h == 'up' else '空'}")
    fg = snap.get("foreign") or {}
    if fg.get("text"):
        sigf = fg.get("signal", "")
        against = (side == "long" and sigf.startswith("short")) or (side == "short" and sigf.startswith("long"))
        lines.append(("⚠ 外資方向相反｜" if against else "外資｜") + fg["text"] + f"（{fg.get('date', '')[5:]}）")
    ctx = context_flags(snap, ok[0]["time"])
    lines += ctx["warn"]
    stop = None
    if k:
        stop = (k["l"] - buf) if side == "long" else (k["h"] + buf)
        dist = abs(close - stop)
        lines.append(f"參考停損 {stop:g}（訊號K{'低' if side == 'long' else '高'}{'−' if side == 'long' else '＋'}BUF {buf}，距 {dist:.0f} 點，每口約 {dist * TWD_PER_PT:,.0f} 元）")
        if dist > 0:
            sg = 1 if side == "long" else -1
            r1 = close + sg * dist
            try:
                import tech_brief as tb
                tg = tb.pick_target(tb.tp_levels([x for x in snap.get("bars15", []) if not x.get("partial")], False), side, close, stop)
            except Exception:
                tg = {"price": close + sg * 2 * dist, "name": "2R", "R": 2.0}
            lines.append(f"停利 {tg['price']:g}（{tg['name']}，{tg['R']}R）｜1R {r1:g} 停損移到成本")
            try:  # 盤整時附箱子另一側當參考
                import tech_brief as tb
                rg = tb.regime([x for x in snap.get("bars15", []) if not x.get("partial")], False)
                if rg and rg["state"] == "盤整":
                    edge = rg["hi20"] if side == "long" else rg["lo20"]
                    if (edge - close) * sg > 0:
                        lines.append(f"盤整中：箱子另一側 {edge:g}（{abs(edge - close) / dist:.1f}R），到不了 2R 時可先在這裡減碼")
            except Exception:
                pass
        lines.append("實際停損以頁面型態定義為準")
    # macro.setups 對照（有對到才附，沒對到也不吃訊號）
    sdir = "long" if side == "long" else "short"
    hit = []
    for s in (setups or {}).get("setups", []) or []:
        if s.get("when") != "now":
            continue
        d = s.get("dir")
        if not ((d in ("做多", "long") and sdir == "long") or (d in ("做空", "short") and sdir == "short")):
            continue
        pats = s.get("patterns") or []
        match = [c["name"] for c in ok if c["name"] in pats]
        hit.append((s, match))
    if setups:
        if hit:
            for s, match in hit:
                tag = "型態有對到" if match else "方向同、型態未列"
                lines.append(f"劇本（{setups.get('asOf', '?')}）{tag}：{s.get('zone', '')}｜確認 {s.get('confirm', '-')}｜作廢 {s.get('cancel', '-')}")
        else:
            lines.append(f"劇本（{setups.get('asOf', '?')}）：沒有同方向的 now 劇本，請自行判斷")
    else:
        lines.append("劇本：未同步（data/setups.json 不存在）")
    # 小那
    if nq and nq.get("last"):
        npat = [p["name"] for p in (nq.get(side) or []) if p.get("status") == "成立" and p.get("barsAgo", 9) <= 1]
        same = [c["name"] for c in ok if c["name"] in npat]
        nd = (nq.get("trend1h") or {}).get("dir")
        bits = []
        if same:
            bits.append("小那也成立：" + "、".join(same))
        if last.get("session") == "夜盤" and nd in ("up", "down"):
            if (side == "long") != (nd == "up"):
                bits.append(f"⚠ 小那 1 小時方向是{'多' if nd == 'up' else '空'}，和這次訊號相反")
            else:
                bits.append(f"小那 1 小時方向同向（{'多' if nd == 'up' else '空'}）")
        if bits:
            lines.append("｜".join(bits))
    emoji = "🔴" if side == "long" else "🟢"   # 台股紅漲綠跌
    title = f"{emoji} 台指{'做多' if side == 'long' else '做空'} 訊號 {close:g}"
    return {"title": title, "message": "\n".join(lines), "side": side, "ctx": ctx["data"], "key": f"{side}|{ok[0]['time']}",
            "signalTime": ok[0]["time"], "patterns": [c["name"] for c in ok], "scores": [c["score"] for c in ok],
            "stop": stop, "price": close, "priority": 4 if max(c["score"] for c in ok) >= 9 else 3}


# ---------- 1 小時K型態（12/11 加，使用者要求：1 小時K的力量遠大於 15 分K，不看分數都推） ----------
def evaluate60(snap, nq, now, scores, state=None):
    """1 小時K已走完那根（barsAgo=0）有成立型態就通知，不看評分。
    仍保留：順 1 小時60MA 方向、資料不超過 40 分鐘舊、1 小時K收盤後超過 9 分鐘不追、禁止時段、同一根只通知一次。
    不受 15 分K通知的冷卻與每日上限影響（兩邊各自獨立）。回傳 {"fire", "why", "candidates"}"""
    state = state or {}
    res = {"fire": None, "why": None, "candidates": []}
    if not snap or not snap.get("last"):
        res["why"] = "沒資料"
        return res
    lag = (now - t2dt(snap["last"]["time"])).total_seconds() / 60
    if lag > MAX_LAG_MIN:
        res["why"] = f"資料太舊（{lag:.0f} 分鐘）"
        return res
    dir1h = (snap.get("trend1h") or {}).get("dir")
    cands = []
    for side in ("long", "short"):
        for p in snap.get(side + "60") or []:
            if p.get("status") == "成立" and p.get("barsAgo") == 0:
                cands.append({"side": side, "name": p["name"], "score": scores.get((side, p["name"])), "time": p["time"]})
    res["candidates"] = cands
    if not cands:
        res["why"] = "沒有 barsAgo=0 的 1 小時K成立型態"
        return res
    ok, reasons = [], []
    for c in cands:
        if dir1h != ("up" if c["side"] == "long" else "down"):
            reasons.append(f"1小時K {c['name']} 逆 1 小時方向或盤整（{dir1h}）")
        elif (now - t2dt(c["time"])).total_seconds() / 60 - 60 > MAX_AGE_MIN:
            reasons.append(f"1小時K {c['name']} 收盤已超過 {MAX_AGE_MIN} 分鐘，不追")
        else:
            ok.append(c)
    if not ok:
        res["why"] = "；".join(reasons)
        return res
    bw = blocked_window(now)
    if bw:
        res["why"] = f"禁止時段：{bw}"
        return res
    keys = {x["key"] for x in state.get("sent", [])}
    ok = [c for c in ok if f"60|{c['side']}|{c['time']}" not in keys]
    if not ok:
        res["why"] = "同一根 1 小時K已通知過"
        return res
    side = max(ok, key=lambda c: c["score"] or 0)["side"]
    ok = sorted([c for c in ok if c["side"] == side], key=lambda c: -(c["score"] or 0))
    res["fire"] = build_message60(snap, nq, ok, side, dir1h)
    return res


def build_message60(snap, nq, ok, side, dir1h):
    close = snap["last"]["c"]
    b60 = snap.get("bars60") or []
    i = next((k for k in range(len(b60) - 1, -1, -1) if b60[k]["t"] == ok[0]["time"]), None)
    lines = ["型態：" + "、".join(f"{c['name']}（{c['score'] if c['score'] is not None else '?'}分）" for c in ok)]
    end = (t2dt(ok[0]["time"]) + timedelta(hours=1)).strftime("%H:%M")
    lines.append(f"1小時K {ok[0]['time'][5:]}–{end}，現價 {close:g}，1小時方向：{'多' if dir1h == 'up' else '空'}")
    stop = None
    if i is not None:
        k = b60[i]
        trs = [max(b60[j]["h"] - b60[j]["l"], abs(b60[j]["h"] - b60[j - 1]["c"]), abs(b60[j]["l"] - b60[j - 1]["c"]))
               for j in range(max(1, i - 13), i + 1)]
        atr = sum(trs) / len(trs) if trs else 0
        buf = max(10, round(0.3 * atr))
        stop = (k["l"] - buf) if side == "long" else (k["h"] + buf)
        dist = abs(close - stop)
        sg = 1 if side == "long" else -1
        lines.append(f"參考停損 {stop:g}（1小時K{'低' if side == 'long' else '高'}{'−' if side == 'long' else '＋'}BUF {buf}，"
                     f"距 {dist:.0f} 點，每口約 {dist * TWD_PER_PT:,.0f} 元）")
        if dist > 0:
            lines.append(f"1R {close + sg * dist:g}｜2R {close + sg * 2 * dist:g}")
        lines.append("1小時K停損較寬，可等 15 分K回測再找進場點；實際停損以頁面型態定義為準")
    if nq and nq.get("last") and snap["last"].get("session") == "夜盤":
        nd = (nq.get("trend1h") or {}).get("dir")
        if nd in ("up", "down"):
            same = (side == "long") == (nd == "up")
            lines.append(f"{'' if same else '⚠ '}小那 1 小時方向{'同向' if same else '相反'}（{'多' if nd == 'up' else '空'}）")
    emoji = "🔴" if side == "long" else "🟢"
    title = f"{emoji}⏰ 台指{'做多' if side == 'long' else '做空'} 1小時K訊號 {close:g}"
    return {"title": title, "message": "\n".join(lines), "side": side, "tf": "60", "key": f"60|{side}|{ok[0]['time']}",
            "signalTime": ok[0]["time"], "patterns": [c["name"] for c in ok], "scores": [c["score"] for c in ok],
            "stop": stop, "price": close, "priority": 5}


# ---------- 狀態、發送 ----------
def apply_state(state, fire, now, live):
    day = trading_day_key(now)
    sent = [x for x in state.get("sent", []) if x.get("day") == day or (now - t2dt(x["at"])).total_seconds() < 6 * 3600]
    row = {"key": fire["key"], "side": fire["side"], "at": now.strftime("%Y-%m-%d %H:%M"), "day": day, "live": live}
    if fire.get("tf"):
        row["tf"] = fire["tf"]
    sent.append(row)
    return {"sent": sent[-40:]}


def send_ntfy(fire):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        return False, "沒設 NTFY_TOPIC"
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    body = {"topic": topic, "title": fire["title"], "message": fire["message"], "priority": fire["priority"],
            "tags": ["chart_with_upwards_trend" if fire["side"] == "long" else "chart_with_downwards_trend"]}
    if os.environ.get("NOTIFY_CLICK"):
        body["click"] = os.environ["NOTIFY_CLICK"]
    hdr = {"Content-Type": "application/json"}
    if os.environ.get("NTFY_TOKEN"):
        hdr["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"]
    req = urllib.request.Request(server, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=hdr, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300, f"HTTP {r.status}"
    except Exception as e:  # noqa
        return False, f"{type(e).__name__}: {e}"


def append_log(path, row):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            rows = [ln for ln in f.read().splitlines() if ln.strip()]
    except FileNotFoundError:
        pass
    rows.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(rows[-LOG_KEEP:]) + "\n")


def main():
    d = os.path.join(ROOT, "data")
    now = datetime.now(TPE).replace(tzinfo=None)
    if len(sys.argv) > 1:
        now = datetime.fromisoformat(sys.argv[1])
    l, i, n = (read_json(os.path.join(d, x)) for x in ("latest.json", "intraday.json", "nq.json"))
    setups = read_json(os.path.join(d, "setups.json"))
    state = read_json(os.path.join(d, "notify_state.json"), {})
    extra = os.environ.get("NOTIFY_STATE_EXTRA")   # repo 外的備份（push 失敗被 reset 時，避免重複通知）
    if extra:
        seen = {x["key"] for x in state.get("sent", [])}
        state = {"sent": state.get("sent", []) + [x for x in (read_json(extra, {}) or {}).get("sent", []) if x["key"] not in seen]}
    snap = pick(l, i)
    nqd = n if n and not n.get("error") else None
    scores = load_scores()
    live = os.environ.get("NOTIFY_LIVE") == "1"
    for tf, res in (("60", lambda st: evaluate60(snap, nqd, now, scores, st)),
                    ("15", lambda st: evaluate(snap, nqd, setups, now, scores, st))):
        try:
            r = res(state)
        except Exception as e:  # noqa  一邊出錯不影響另一邊
            print(f"[{tf}] 判斷失敗：", repr(e)[:200])
            continue
        fire = r["fire"]
        if not fire:
            print(f"[{tf}] 不通知：", r["why"])
            continue
        status = "試跑（不發送）"
        if live:
            ok, msg = send_ntfy(fire)
            status = f"已發送 {msg}" if ok else f"發送失敗 {msg}"
            if not ok:
                print(f"[{tf}]", status)
                continue  # 沒送成功就不記冷卻，下一輪（3 分鐘後）重試
        print(f"[{tf}]", fire["title"], "\n" + fire["message"], "\n→", status)
        append_log(os.path.join(d, "notify_log.jsonl"), {"at": now.strftime("%Y-%m-%d %H:%M"), "live": live, "status": status, **fire})
        state = apply_state(state, fire, now, live)
        for path in (os.path.join(d, "notify_state.json"), extra):
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(state, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
