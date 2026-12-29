"""空手時的夜盤單：美股開盤順勢（2026/12/28 起；使用者 12/25 同意加進規則）。

規則（研究：research 分支 research/swing_2026_12/flat_night/）：
1. 規則「完全空手」的晚上才做：手上沒有台指部位、明天開盤也不會有，而且明天不抱 0050；明天就是交易日、今晚美股有開（所以週五和連假前一晚不做）。
2. 美股開盤（台北夏令 21:30、冬令 22:30）那一分鐘的台指開盤價，和開盤 30 分鐘後的價格差超過 0.15 × ATR20 → 順著那個方向進場。
3. 停損 0.75 ATR、沒有停利。口數同早盤跳空單（gap10.risk_of()、size()，2026/12/29 起看波動）：今天收盤的 ATR20 ÷ 收盤價 ≥ 1.5% → 停損一次最多賠本金 3%，
   否則 1.5%；1 口都不夠就把停損縮到 0.5 ATR，還是不夠就不做。
4. 隔天 08:45 開盤平倉，不留到日盤。
5. 停用線：累計損益從高點回落 5 ATR（STOP_DD）→ 停止推播、重新檢查。另外和早盤跳空單合計從高點賠掉帳戶 15% → 兩招都停（gap10.both()，2026/12/25 起）。

回測 2017/5～2026/12：101 筆、勝率 60%、平均每筆 +0.14 ATR（已扣成本）、最多連虧 4 筆、最大回落 2.4 ATR；停損 0.5 ATR 版 56%、+0.12。

用法：
  python tools/night.py entry [--dry]     美股開盤 27 分鐘後由 clock.yml 觸發；等到 30 分再抓價，有訊號就推播，寫 data/night.json
  python tools/night.py morning [--dry]   隔天 08:33 觸發：昨晚有做的話，提醒 08:45 開盤平倉（或已經碰停損）
  python tools/night.py probe             只測行情抓不抓得到，不推播、不存檔
  history()／section()                    signals.py 用 tx_15m.csv 重算每一晚的結果，放進 signals.json 的 night
15 分K 剛好切在 21:30／22:00（冬令 22:30／23:00），所以用它重算的進場價、出場價和用 1 分K 一樣。
抓不到資料、時間太晚（超過 10 分鐘）、signals.json 不是今天收盤後的 → 不推播，原因寫進 data/night.json。
data/night.json 是公開的：不寫資金和口數。測試：python tests/test_night.py
"""
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gap10  # noqa: E402  口數、成績的算法和早盤跳空單共用
import mktdays  # noqa: E402
import swing  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPE = timezone(timedelta(hours=8))
START = "2026-12-28"                 # 實戰成績從這一晚起算（日期＝晚上那天）
MOVE_K, WAIT_M = 0.15, 30            # 美股開盤後 30 分鐘內離開盤價超過 0.15 ATR
SL_K, SL_SMALL, STOP_DD = gap10.SL_K, gap10.SL_SMALL, gap10.STOP_DD
LATE_M = 10                          # 晚超過 10 分鐘就不追（回測晚 5 分鐘內成績差不多，晚 15 分鐘少三成）
f0 = gap10.f0


# ---------- 時間 ----------
def mins(hm):
    """'HH:MM' → 夜盤開始（15:00）後的分鐘數；凌晨算同一段夜盤。"""
    h, m = int(hm[:2]), int(hm[3:5])
    return (h * 60 + m - 900) % 1440


def plus(hm, k):
    x = (int(hm[:2]) * 60 + int(hm[3:5]) + k) % 1440
    return f"{x // 60:02d}:{x % 60:02d}"


def times(d):
    """d 晚上的 (美股開盤, 判斷時間)：夏令 21:30、22:00；冬令 22:30、23:00。"""
    o = mktdays.us_open_tpe(d)
    return o, plus(o, WAIT_M)


# ---------- 規則 ----------
def no_night(d):
    """d 晚上照日曆能不能做；不能就回傳原因。"""
    if mktdays.next_day(d) != (date.fromisoformat(d) + timedelta(days=1)).isoformat():
        return "明天台股休市"
    if not mktdays.is_open(d, "US"):
        return "今晚美股休市"
    return ""


def blocked(sig):
    """signals.json（今天收盤後）→ 今晚能不能做。回傳 (種類, 原因)：("", "")＝可以；"busy"＝規則有部位；"cal"＝日曆；"nodata"＝資料還沒到。"""
    d = (sig.get("tx") or {}).get("date")
    why = no_night(d) if d else "沒有日K"
    if why:
        return "cal", why
    s = sig.get("systems") or {}
    L, H, P, E = s.get("txLong") or {}, s.get("txShort") or {}, sig.get("postShort") or {}, (sig.get("sleeves") or {}).get("tw") or {}
    act = lambda x: (x.get("pending") or {}).get("action")
    if L.get("pos"):
        return "busy", "規則今晚還抱著台指多單"
    if H.get("pos"):
        return "busy", "規則今晚還抱著台指空單"
    if P.get("status") in ("pending", "hold", "cover"):
        return "busy", "規則有外資轉空後的空單"
    if act(L) == "enter":
        return "busy", "規則明天 08:45 進場做多"
    if act(H) == "enter":
        return "busy", "規則明天 08:45 進場放空"
    if E.get("want"):
        return "busy", "規則明天抱 0050"
    if (sig.get("foreign") or {}).get("date") != d:
        return "nodata", "今天的外資資料還沒到"
    if (sig.get("etf") or {}).get("date") != d:
        return "nodata", "0050 今天的收盤還沒到"
    return "", ""


def judge(p0, p1, atr):
    """(方向 1／-1／0, 原因)。"""
    x = p1 - p0
    if abs(x) <= MOVE_K * atr:
        return 0, "美股開盤後動得不夠多"
    return (1 if x > 0 else -1), ""


# ---------- 用 15 分K 重算每一晚 ----------
def nights(rows):
    """tx_15m.csv → {晚上那天: {"K": [(分鐘數, 開, 高, 低, 收)…], "c": 合約, "next": (日盤日期, 08:45 開盤價, 合約) 或 None}}。"""
    out, day = {}, {}
    for r in rows:
        t = r["time"]
        if r.get("session") == "night":
            e = t[:10] if t[11:13] >= "15" else (date.fromisoformat(t[:10]) - timedelta(days=1)).isoformat()
            v = out.setdefault(e, {"K": [], "c": r.get("contract"), "next": None})
            v["K"].append((mins(t[11:16]), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
        elif t[11:16] == "08:45":
            day[t[:10]] = (t[:10], float(r["open"]), r.get("contract"))
    ds = sorted(day)
    for e, v in out.items():
        v["K"].sort()
        n = next((d for d in ds if d > e), None)
        v["next"] = day[n] if n else None
    return out


def walk(K, d, e, sl):
    """進場以後的 K 棒：碰到停損就出（開盤就跳過停損用開盤價）。回傳 (出場價, 分鐘數)；沒碰到＝(None, None)。"""
    st = e - d * sl
    for i, k in enumerate(K):
        if i and (k[1] - st) * d <= 0:
            return k[1], k[0]
        if ((k[3] if d > 0 else k[2]) - st) * d <= 0:
            return st, k[0]
    return None, None


def history(rows, tx, free):
    """每一晚照規則做一次（舊到新）。tx：日K（有 atr）；free(晚上那天, 下一個交易日)＝規則那晚是不是完全空手。
    r／exit／how＝停損 0.75 ATR；rS／exitS／howS＝資金小、停損 0.5 ATR 的版本。隔天 08:45 還沒開盤的那一晚 exit＝None。"""
    atr, pc = {b["d"]: b.get("atr") for b in tx}, {b["d"]: b.get("c") for b in tx}
    out = []
    for e, v in sorted(nights(rows).items()):
        a = atr.get(e)
        if not a or no_night(e):
            continue
        o, t = times(e)
        m = {k[0]: k for k in v["K"]}
        i0, i1, i2 = mins(o), mins(t) - 15, mins(t)
        if i0 not in m or i1 not in m or i2 not in m:
            continue
        x = v["next"]
        nd = x[0] if x else mktdays.next_day(e)           # 隔天臨時休市（颱風）：抱到下一個開盤才平倉
        p0, p1 = m[i0][1], m[i1][4]
        dr, why = judge(p0, p1, a)
        row = {"d": e, "p0": p0, "p1": p1, "move": round(p1 - p0), "thr": round(MOVE_K * a), "atr": round(a, 1), "risk": gap10.risk_of(round(a, 1), pc.get(e), e), "dir": dr, "why": why}
        if not free(e, nd):
            row.update(dir=0, why="規則有部位", busy=True)
        elif dr:
            en = m[i2][1]
            row["entry"] = en
            if x and x[2] != v["c"]:                      # 合約不同，價格不能比：這晚不算
                continue
            after = [k for k in v["K"] if k[0] >= i2]
            for k, sfx in ((SL_K, ""), (SL_SMALL, "S")):
                px, at = walk(after, dr, en, k * a)
                how = "停損" if px else "08:45"
                px = px or (x[1] if x else None)
                if px is None:
                    row.update({"exit" + sfx: None, "how" + sfx: None})
                    continue
                pts, r = gap10.result(en, px, dr, a)
                row.update({"exit" + sfx: round(px), "how" + sfx: how, "pts" + sfx: pts, "r" + sfx: r})
        out.append(row)
    return out


def section(data_dir, tx, free, out):
    """signals.json 的 night。out：signals.py 這次的輸出（要有 tx、systems、postShort、sleeves、foreign、etf）。"""
    import csv
    H = history(csv.DictReader(open(os.path.join(data_dir, "tx_15m.csv"), encoding="utf-8")), tx, free)
    d, a = out["tx"]["date"], out["tx"]["atr"]
    kind, why = blocked(out)
    if H and H[-1]["d"] == d and kind == "busy":          # 今晚這段：明天開盤才進場的單，free() 還看不到
        H[-1] = {**{k: H[-1][k] for k in ("d", "p0", "p1", "move", "thr", "atr")}, "dir": 0, "why": why, "busy": True}
    T = [h for h in H if h["dir"] and h.get("exit") is not None and h.get("exitS") is not None]
    o, t = times(d)
    last = H[-1] if H else None
    chk = gap10.read_json(os.path.join(data_dir, "night.json"), {}) or {}
    keep = lambda h: {k: h[k] for k in ("d", "dir", "move", "thr", "p0", "p1", "entry", "exit", "how", "pts", "r") + (("exitS", "howS", "ptsS", "rS") if h.get("exitS") != h.get("exit") else ()) if k in h}
    r = lambda k: int(round(k * a))
    return {"start": START, "k": {"move": MOVE_K, "sl": SL_K, "slS": SL_SMALL, "risk": gap10.risk_of(a, out["tx"].get("close"), d), "vol": gap10.VOL_K, "riskHi": gap10.RISK_HI, "riskLo": gap10.RISK_LO, "mult": swing.MULT, "late": LATE_M},
            "next": {"date": d, "kind": kind, "why": why, "open": o, "at": t, "atr": a, "thr": r(MOVE_K), "sl": r(SL_K), "slS": r(SL_SMALL)},
            "last": last and {**keep(last), "why": last["why"]}, "trades": [keep(x) for x in T[-5:]], "stats": gap10.stats(T, START), "statsS": gap10.stats(T, START, "rS"), "live": gap10.live_rows(T, START),
            "push": {k: chk[k] for k in ("date", "status", "why", "at", "dir", "entry", "morning") if k in chk} or None}


# ---------- 盤中 ----------
def fetch_night():
    """期交所行情資訊網這一段夜盤的 1 分K：{contract, cdate（夜盤開始那天）, ticks: [(分鐘數, 開, 高, 低, 收)]}，分鐘數＝那一分鐘結束時。"""
    sys.path.insert(0, ROOT)
    import intraday
    try:
        sym = intraday.near_symbol("1")
        return parse(intraday.post("getChartData1M", {"SymbolID": sym}), sym, intraday.contract_of)
    except Exception as e:  # noqa  行情資訊網抓不到（2026/12/25 起要求真人驗證）→ 備援
        print("行情資訊網抓不到，改用備援", repr(e)[:120])
        import txalt
        g = txalt.live("night")
        g["ticks"] = sorted((mins(k[0]), *k[1:]) for k in g["ticks"])
        return g


def parse(d, sym, contract_of=None):
    g = gap10.parse(d, sym, contract_of)
    g["ticks"] = sorted((mins(k[0]), *k[1:]) for k in g["ticks"])
    return g


def entry_msg(c, capital):
    """進場推播（標題, 內文）；資金不夠 1 口時也推，講清楚今晚不做。"""
    d, a = c["dir"], c["atr"]
    q, k = gap10.size(capital, a, c["risk"])
    act = "做多" if d > 0 else "放空"
    a1 = f"{c['open']} 美股開盤時台指 {f0(c['p0'])}，{c['t']} 是 {f0(c['p1'])}（{c['p1'] - c['p0']:+,.0f} 點，門檻 {f0(MOVE_K * a)}）→ 順著{act}"
    if not q:
        return f"台指｜夜盤單有訊號（{act}），但資金不夠", "\n".join(
            [a1, f"1 口微台就算停損縮到 {SL_SMALL:g} ATR 也要賠約 {f0(SL_SMALL * a * swing.MULT)} 元，超過本金 {c['risk'] * 100:g}%：今晚不做",
             f"（資金以 {capital / 10000:,.0f} 萬算）"])
    e, sl = c["entry"], k * a
    return f"台指｜空手時的夜盤單：現在{act}微台 {q} 口", "\n".join(
        [a1, f"參考價 {f0(e)}；{plus(c['t'], LATE_M)} 以後就不要追",
         f"停損 {f0(e - d * sl)}（{k:g} ATR，{f0(sl)} 點，{q} 口約賠 {f0(sl * swing.MULT * q)} 元），現在就掛，有效到明早 05:00",
         "明天 08:45 開盤平倉，不留到日盤：睡前先掛好預約單，08:35 左右會再提醒",
         "夜裡停損先成交的話，08:45 那張預約單一定要取消，不然開盤會變成反方向的新部位",
         f"（資金以 {capital / 10000:,.0f} 萬算，{gap10.risk_text(c)}）"])


def run_entry(data_dir, now=None, fetch=fetch_night, wait=True, dry=False, sleep=time.sleep):
    """回傳寫進 data/night.json 的內容。"""
    clock = now if callable(now) else (lambda: now) if now else (lambda: datetime.now(TPE).replace(tzinfo=None))
    t0 = clock()
    day = t0.strftime("%Y-%m-%d")
    o, t = times(day)
    at = lambda hm, sec=0: t0.replace(hour=int(hm[:2]), minute=int(hm[3:]), second=sec, microsecond=0)
    p = os.path.join(data_dir, "night.json")
    old = gap10.read_json(p, {}) or {}
    c = {"date": day, "status": "", "dir": 0, "why": "", "open": o, "t": t}
    if old.get("date") == day and old.get("warned"):
        c["warned"] = True                      # 「自己看」已經推過，同一晚不再推

    def done(status, why="", **k):
        c.update(status=status, why=why, at=clock().strftime("%H:%M"), **k)
        if not dry:
            json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(status, why, json.dumps(c, ensure_ascii=False))
        return c

    if not mktdays.is_open(day):
        print("今天休市"); return None
    if not dry and not at(o) + timedelta(minutes=WAIT_M - 10) <= t0 < at(t) + timedelta(minutes=60):
        print("不是檢查時間", t0); return None
    if old.get("date") == day and old.get("status") in ("signal", "none", "busy", "cal", "paused"):
        print("今晚檢查過了", old["status"]); return old
    sig = gap10.read_json(os.path.join(data_dir, "signals.json"), {}) or {}
    tx = sig.get("tx") or {}
    if tx.get("date") != day:
        return done("nodata", f"規則資料停在 {tx.get('date')}，不是今天 {day}")
    kind, why = blocked(sig)
    if kind:
        return done(kind, why)
    c["risk"] = gap10.risk_of(tx.get("atr"), tx.get("close"), day)      # 記下來：平倉提醒用同一個口數
    import signals
    capital = 400000 if dry else swing.capital_now()      # 試跑會把內容印在公開的 Actions 紀錄：用預設金額，不用真的資金
    if gap10.mine(sig.get("night"), capital, tx.get("atr"), tx.get("close")).get("stop"):
        return done("paused", f"累計損益從高點回落超過 {STOP_DD:g} ATR，已停用")
    if gap10.both_off(data_dir, sig, capital):
        return done("paused", gap10.BOTH_WHY)
    if signals.paused(data_dir, capital):
        return done("paused", "規則帳戶掉超過 35%，現在是暫停")
    while wait and clock() < at(t, 8):
        sleep(3)
    m, err = None, ""
    for _ in range(6):
        try:
            m = fetch()
            if m["cdate"] == day and m["ticks"] and m["ticks"][-1][0] >= mins(t):
                break
            err = f"行情還沒到 {t}（日期 {m['cdate']}，最後 {m['ticks'][-1][0] if m['ticks'] else '沒有'}）"
        except Exception as e:  # noqa
            err = repr(e)[:150]
        m = None
        if clock() >= at(t) + timedelta(minutes=LATE_M):
            break
        sleep(10)
    a = float(tx["atr"])
    if not m:
        return blind(done, clock, c, a, at(t), err, dry)
    first = [x for x in m["ticks"] if x[0] > mins(o)]
    before = [x for x in first if x[0] <= mins(t)]
    after = [x for x in first if x[0] > mins(t)]
    if not before or before[0][0] > mins(o) + 3:
        return blind(done, clock, c, a, at(t), "沒有美股開盤那幾分鐘的價格", dry)
    p0, p1 = before[0][1], before[-1][4]
    dr, why = judge(p0, p1, a)
    c.update(p0=p0, p1=p1, move=round(p1 - p0), thr=round(MOVE_K * a), atr=a, contract=m["contract"])
    if not dr:
        return done("none", why)
    c.update(dir=dr, entry=after[0][1] if after else p1)
    if clock() >= at(t) + timedelta(minutes=LATE_M):
        return done("late", f"檢查得太晚（過了 {plus(t, LATE_M)}），不追")
    msg = entry_msg(c, capital)
    if dry:
        print(msg[0] + "\n" + msg[1]); return done("signal")
    ok, r = swing.send(msg[0], msg[1], 5)
    if not ok and os.environ.get("NTFY_TOPIC") and os.environ.get("SWING_LIVE") == "1":
        sleep(5); ok, r = swing.send(msg[0], msg[1], 5)
    return done("signal", push=r)


def blind(done, clock, c, a, t, err, dry):
    """空手的晚上抓不到行情：第二次（33 分那輪）還是不行就推一則，請使用者自己看。一晚只推一次；資金不夠 1 口就不推。"""
    if t + timedelta(minutes=2) <= clock() < t + timedelta(minutes=LATE_M) and not dry and not c.get("warned"):
        q, k = gap10.size(swing.capital_now(), a, c["risk"])
        if q:
            c["warned"] = swing.send("台指｜今晚的夜盤單要自己看", "\n".join(
                [f"行情抓不到，沒辦法自動判斷。{c['t']} 的台指離 {c['open']} 那一刻超過 {f0(MOVE_K * a)} 點，才順著那個方向做；{plus(c['t'], LATE_M)} 以後不要追",
                 f"微台 {q} 口，停損 {f0(k * a)} 點（{k:g} ATR）；明天 08:45 開盤平倉。停損先成交的話，08:45 的預約單要取消"]), 4)[0]
    return done("nodata", err)


def last_night(data_dir, day):
    """tx_15m.csv 裡 day 晚上那段夜盤（清晨 05:20 的更新才有）；沒走到 04:45 就回傳空的。"""
    import csv
    p = os.path.join(data_dir, "tx_15m.csv")
    v = nights(csv.DictReader(open(p, encoding="utf-8"))).get(day) if os.path.exists(p) else None
    return v["K"] if v and v["K"][-1][0] == mins("04:45") else []


def run_morning(data_dir, now=None, dry=False):
    """平倉提醒：昨晚有做（status＝signal）才推。用 15 分K 看夜裡碰停損了沒。"""
    t = now or datetime.now(TPE).replace(tzinfo=None)
    day = t.strftime("%Y-%m-%d")
    p = os.path.join(data_dir, "night.json")
    c = gap10.read_json(p, {}) or {}
    if c.get("status") != "signal" or mktdays.next_day(c["date"]) != day or c.get("morning"):
        print("沒有要平倉的夜盤單", c.get("date"), c.get("status"), c.get("morning")); return None
    if not dry and not (5, 0) <= (t.hour, t.minute) < (9, 30):
        print("不是平倉提醒的時間"); return None
    d, a, e = c["dir"], c["atr"], c["entry"]
    q, k = gap10.size(400000 if dry else swing.capital_now(), a, c.get("risk", gap10.RISK_OLD))
    if q:
        K = [x for x in last_night(data_dir, c["date"]) if x[0] >= mins(c["t"])]
        px, at = walk(K, d, e, k * a)
        side = f"{'多' if d > 0 else '空'}單 {f0(e)} 進"
        late = (t.hour, t.minute) >= (8, 45)
        if px:
            hm = plus("15:00", at)
            title = "台指｜昨晚的夜盤單已碰到停損"
            body = f"{side}，{hm}～{plus(hm, 15)} 碰到停損 {f0(px)}（{(px - e) * d:+,.0f} 點）\n照規則已經出場：08:45 的平倉預約單現在就取消，不然會變成反方向的新部位\n停損沒成交、部位還在的話，08:45 一開盤就平倉"
        else:
            title = "台指｜昨晚的夜盤單現在平倉" if late else "台指｜昨晚的夜盤單 08:45 開盤平倉"
            z = K[-1][4] if K else None
            body = (side + (f"，今早 05:00 收 {f0(z)}（{(z - e) * d:+,.0f} 點，{q} 口約 {(z - e) * d * swing.MULT * q:+,.0f} 元）" if z else "")
                    + "\n不管賺賠都平倉，不留到日盤；停損單記得取消")
        if dry:
            print(title + "\n" + body)
        else:
            ok, r = swing.send(title, body, 5)
            if not ok:
                print("推播失敗", r)
                if os.environ.get("SWING_LIVE") == "1" and os.environ.get("NTFY_TOPIC"):
                    return None                     # 不記 morning，下一次觸發再試
    c["morning"] = t.strftime("%H:%M")
    if not dry:
        json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return c


def probe():
    """只看行情抓不抓得到（不推播、不存檔、不看規則）：印出最近一段夜盤的日期、合約，和那晚會怎麼判斷。休市日網站可能沒有資料，只印警告。"""
    say = lambda x, k="notice": print(f"::{k} title=夜盤行情::{x}")      # 印成 Actions 的註解，不用登入也看得到
    try:
        m = fetch_night()
    except Exception as e:  # noqa
        sys.path.insert(0, ROOT)
        import intraday
        say(f"抓不到：{type(e).__name__} {str(e)[:150]}", "warning")
        for mk, nm in (("0", "日盤"), ("1", "夜盤")):
            try:
                say(f"{nm}近月代號 {intraday.near_symbol(mk)}", "warning")
            except Exception as x:  # noqa
                say(f"{nm}報價表：{type(x).__name__} {str(x)[:150]}", "warning")
        return
    k = m["ticks"]
    say(f"{m['cdate']} 合約 {m['contract']} {m['sym']} 共 {len(k)} 分鐘 {plus('15:00', k[0][0])}～{plus('15:00', k[-1][0])}" if k else f"{m['cdate']} 沒有資料")
    if not k:
        return
    o, t = times(m["cdate"])
    a, b = next((x for x in k if x[0] > mins(o)), None), [x for x in k if x[0] <= mins(t)]
    if a and b and k[-1][0] >= mins(t):
        say(f"{o} 開盤價 {f0(a[1])}、{t} 價格 {f0(b[-1][4])}（{b[-1][4] - a[1]:+,.0f} 點）、下一分鐘開盤 {f0(next((x for x in k if x[0] > mins(t)), k[-1])[1])}、最後 {f0(k[-1][4])}")


def auto(t):
    """沒指定模式（GitHub cron 備援）時看台北時間：21:50～23:59 進場檢查、08:20～09:20 平倉提醒，其他時間不做事。"""
    m = t.hour * 60 + t.minute
    return "entry" if m >= 1310 else "morning" if 500 <= m < 560 else ""


if __name__ == "__main__":
    data = os.path.join(ROOT, "data")
    mode = next((x for x in sys.argv[1:] if x in ("entry", "morning", "probe")), "") or auto(datetime.now(TPE))
    if mode == "entry":
        run_entry(data, dry="--dry" in sys.argv)
    elif mode == "morning":
        run_morning(data, dry="--dry" in sys.argv)
    elif mode == "probe":
        probe()
    else:
        print("不是檢查時間")
