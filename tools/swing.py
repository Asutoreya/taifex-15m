"""日線波段（外資期貨方向）：每天收盤資料更新後算一次，輸出 data/swing.json，狀態在 data/swing_state.json，必要時 ntfy 推播。

規則（tools/trend_flow.py／flow_robust.py 的研究，2018/8～2026/12 回測）：
- 進場：外資期貨 z ≥ +1.5（data/foreign.json），或外資選擇權 z ≥ +1.5 且台指收盤在 60 日均線上
  （data/opt_foreign.json，opt_foreign.py），手上沒部位 → 下一個日盤開盤做多。
  外資期貨 z ≤ −1.5（轉空）的日子，選擇權 z 達標也不進場（和 signals.py 一致，2026/12/17 修正）。
- 初始停損：進場價 − 2×ATR20（訊號那天的日K ATR）。
- 移動停損：每天收盤後改成「進場以來最高價 − 3×ATR20」，只往上移。
- 出場：日K最低價碰到停損（以停損價出場，開盤就跳空過停損用開盤價），或 z ≤ −1.5 → 下一個日盤開盤出場。
  停損只看日盤（2026/12/19 起明訂）：夜盤跌破不出場，隔天日盤開盤還在停損下就用開盤價出。回測一直是這樣算；
  夜盤也停損的話 8 年多 10 次停損、年化 98.9%→93.9%（research/swing_2026_12/gemini/t2.py）。
- 目標槓桿＝min(2.5, 0.15 ÷ (2×ATR ÷ 價格)) × 濾網倍數（半倉 ×0.5、VIX 加大 ×1.5），而且總槓桿最多 3 倍（MAX_LEV，2026/12/20 起；
  VIX 加大、補倉、補口數都不超過）。第二項是「停損一次最多虧資金 15%」的上限：波動大時自動減量。
- 小帳戶（2026/12/25 起進場的單，tier()）：資金低於 100 萬 → 全倉目標 ×1.5（最多 3.75 倍、停損一次最多虧 22.5%），總槓桿最多 3.75 倍；
  狀態多記一份 state["small"]：進出場、停損都一樣，只有補口數的時間不同。
- 行情差（2026/12/25 起是正式規則，以前只提醒）：規則帳戶收盤從最高點回檔 ≥15%（signals.py 的 lev8）→ 之後進場的單全倉目標 ×0.8、總槓桿最多 2.4 倍，
  小帳戶的 1.5 倍也先關掉；回到離高點 5% 以內恢復。進場時決定（entry_tier()），抱到出場不換。signals.py 要先跑，這裡才讀得到今天收盤的狀態。
- 買法（2026/12/17 起，split()）：微台口數＝floor(淨值 × 目標槓桿 ÷ (價格×10))；不夠 1 口的零頭買正2（00631L），
  金額＝(淨值 × 目標槓桿 − 口數 × 契約值) ÷ 2，不到 1 萬元就不買；期貨保證金先留著。
- 半倉補倉：半倉的單，收盤時停損已移到成本以上、且收盤賺到 +1R（R＝2×ATR）、明天不出場
  → 下一個日盤開盤把目標槓桿改成全倉，照現在淨值補到目標。只補一次。
- 補槓桿（2026/12/17 起，want_add()）：收盤賺錢、而且實際槓桿（持有契約值 ÷ 現在淨值）低於目標的 9 成、明天不出場
  → 下一個日盤開盤補回目標槓桿。只加不減，停損不變。實際槓桿用「不取整數」的理想部位算，所以哪天要補和資金大小無關。
- 連買加大（2026/12/30 起，want_boost()／boost()）：抱著多單（或明天要進場）時，外資期貨 z 最近 5 個交易日（含今天）加總 ≥ +7.5
  → 下一個日盤開盤把實際槓桿 ×1.5，總槓桿上限不變（3 倍；小帳戶 3.75、行情差時進場的 2.4），已經在上限就不動。一筆單只加一次、停損不變。
  和補倉、補口數同一天就先補再加。研究：research/z_sum_2026_12/（2018/8～2026/12 加過 16 次；40 萬 111.5%→116.6%，回檔不變）。
- 美股濾網（tools/usmkt.py，2026/12 加入）：訊號日看台股日期之前最後一個美股收盤。
  標普 500 二十天跌超過 5% → 這次訊號不進場；否則台指收盤在 200 日線下 → 最多半倉、不加大（2026/12/19 起）；否則 VIX ≥ 25 且台指收盤在季線上 → 不減半、目標槓桿 ×1.5（2026/12/19 起；總槓桿最多 3 倍）；
  否則費半距 200 日線不到 +10% → 口數減半。資料缺就不套用。

日K用 data/tx_15m.csv 的日盤（session=day）合成，ATR20 用簡單平均的真實區間。
模擬部位照規則自動進出（假設你照做）；實際成交價不同沒關係，停損價以規則為準。
環境變數：SWING_CAPITAL（預設 400000；放在 repo 的 Secret 就不會出現在公開紀錄）、SWING_SMALL=0（關掉小帳戶加大）、SWING_LEV（2.5）、SWING_RISK（0.15）、NTFY_TOPIC／NTFY_TOKEN／NTFY_SERVER、
         SWING_LIVE=1 才真的推播（沒設＝只寫 swing.json）。
用法：python tools/swing.py [--data DIR]
"""
import copy, csv, json, math, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usmkt  # noqa: E402
import mktdays  # noqa: E402  休市日
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPE = timezone(timedelta(hours=8))
ENTER_Z, EXIT_Z = 1.5, -1.5
OPT_MA = 60  # 選擇權訊號要台指收盤在這條均線上
INIT_K, TRAIL_K = 2.0, 3.0
MULT = 10  # 微台每點 10 元
# 小帳戶加大（2026/12/25 起進場的單；使用者 12/24 同意）：資金低於 SMALL_CAP → 全倉目標（2.5 倍、停損 15%）都 ×SMALL_K，總槓桿最多 SMALL_MAX 倍；
# 做多和外資轉空後放空都算。進場時決定，抱到出場不換。前提是每月固定投入（研究：research/swing_2026_12/contrib/）。
# 散戶放空、0050、空手日跳空單、美國帳戶、規則帳戶的成績都不變。環境變數 SWING_SMALL=0 可以關掉。
SMALL_CAP, SMALL_K, SMALL_MAX, SMALL_FROM = 1000000, 1.5, 3.75, "2026-12-25"
CUT_K = 0.8                # 行情差（signals.py 的 lev8 成立）時進場的單：倍數 ×0.8，不再用小帳戶的 1.5 倍（2026/12/25 起是正式規則）
SPLIT = False              # 帳戶 100 萬以上分三份、避險三腳（tools/spread.py）：2026/12/28 使用者決定都不做，不論資金多少（research/div_2026_12/）。True＝恢復
THIRDS = 3                 # SPLIT 開著時：外資 z 看 4／5／6 天各一份，各自進出，這支推的是看 5 天的那一份
PUB_CAP = 400000           # data/swing.json 和 Actions 紀錄是公開的：一律用 40 萬當例子，真的資金只用在推播
LEV, RISK = 2.5, 0.15      # 槓桿上限、停損一次最多虧資金的比例
MAX_LEV = 3.0              # 多單總槓桿上限：VIX 加大、補倉、補口數都不超過（2026/12/20 起；research/swing_2026_12/gemini/r2_caps.py：
                           # 40 萬 103.7%→97.2%、回檔 −26.0%→−21.2%，−12.7% 跳空的損失約 −55%→−42%）
ADD_BAND = 0.10            # 實際槓桿比目標低一成以上 → 補
BOOST_N, BOOST_SUM, BOOST_K = 5, 7.5, 1.5      # 連買加大：外資期貨 z 最近 5 個交易日加總 ≥ 7.5 → 隔天開盤實際槓桿 ×1.5（一筆一次，上限不變）
BOOST_MIN = 1.02           # 離總槓桿上限不到 2% 就當成已經到頂：這次機會用掉，不用動
MARGIN = 0.10              # 買正2 前先留的期貨保證金（約契約值 10%；2026/12 原始保證金 35,050 元約 9%）
MIN_ETF = 10000            # 正2 零頭不到 1 萬元就不買


def env_f(k, d):
    try:
        return float(os.environ.get(k, d))
    except ValueError:
        return d


def read_capital(v):
    """資金設定 → 元；看不懂回 None。460000、460,000、46萬、46（不到 1 萬當成萬元）、NT$460,000 元 都可以。"""
    t = str(v or "").translate(str.maketrans("０１２３４５６７８９．，", "0123456789.,"))
    t = re.sub(r"(?i)nt|twd|[$＄,_\s元]|新?台幣", "", t)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(萬|万|w)?", t, re.I)
    if not m:
        return None
    x = float(m[1]) * (10000 if m[2] or float(m[1]) < 10000 else 1)
    return x if x > 0 else None


def capital_now():
    """推播用的資金：SWING_CAPITAL，沒設或看不懂用 PUB_CAP（40 萬）。"""
    return read_capital(os.environ.get("SWING_CAPITAL")) or float(PUB_CAP)


def capital_note():
    """印在（公開的）Actions 紀錄：只說讀到沒有，不寫金額。"""
    v = os.environ.get("SWING_CAPITAL")
    return "資金設定：沒設，用 40 萬" if not (v or "").strip() else "資金設定：讀到了" if read_capital(v) else "資金設定：看不懂，先用 40 萬"


def daily_bars(path):
    """tx_15m.csv 日盤 → [{d,o,h,l,c}]，按日期排序。"""
    days = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("session") != "day":
                continue
            d = r["time"][:10]
            o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
            b = days.get(d)
            if b is None:
                days[d] = {"d": d, "o": o, "h": h, "l": l, "c": c, "first": r["time"], "last": r["time"]}
            else:
                if r["time"] < b["first"]:
                    b["o"], b["first"] = o, r["time"]
                if r["time"] > b["last"]:
                    b["c"], b["last"] = c, r["time"]
                b["h"], b["l"] = max(b["h"], h), min(b["l"], l)
    out = [days[d] for d in sorted(days)]
    for b in out:
        b.pop("first"); b.pop("last")
    return out


def add_atr(bars, n=20):
    for i, b in enumerate(bars):
        b["atr"] = None
        if i >= n:
            tr = [max(bars[k]["h"] - bars[k]["l"], abs(bars[k]["h"] - bars[k - 1]["c"]), abs(bars[k]["l"] - bars[k - 1]["c"]))
                  for k in range(i - n + 1, i + 1)]
            b["atr"] = sum(tr) / n
    return bars


def z_by_date(fj):
    z = {h["date"]: h["z"] for h in fj.get("history", []) if h.get("z") is not None}
    if fj.get("date") and fj.get("z") is not None:
        z[fj["date"]] = fj["z"]
    return z


def lev_cap(price, atr, lev=LEV, risk=RISK):
    """全倉的目標槓桿：最多 lev 倍，而且停損一次（2×ATR）最多虧資金的 risk。"""
    return min(lev, risk / (INIT_K * atr / price)) if atr else lev


def size_lev(full, k=1.0, mx=None):
    """全倉目標槓桿 × 濾網倍數，最多 mx（預設 MAX_LEV）倍。"""
    return min(full * k, mx or MAX_LEV)


def is_small(capital):
    """帳戶低於 100 萬、而且沒有用 SWING_SMALL=0 關掉 → 平常用 1.5 倍。"""
    return 0 < capital < SMALL_CAP and os.environ.get("SWING_SMALL", "1") != "0"


def tier(capital, cut=False):
    """這個資金下一筆進場的（倍數, 總槓桿上限）：行情差（cut）是 (0.8, 2.4)，低於 SMALL_CAP 是 (1.5, 3.75)，其他是 (1, 3)。"""
    if cut:
        return CUT_K, round(MAX_LEV * CUT_K, 4)
    return (SMALL_K, SMALL_MAX) if is_small(capital) else (1.0, MAX_LEV)


def entry_tier(d, small=False, cut=None):
    """d 那天開盤進場的單用的（倍數, 總槓桿上限）。small＝小帳戶那一份；cut(d)＝前一個收盤時行情差成不成立（signals.cut_at）。"""
    if cut and cut(d):
        return CUT_K, round(MAX_LEV * CUT_K, 4)
    return (SMALL_K, SMALL_MAX) if small and d >= SMALL_FROM else (1.0, MAX_LEV)


def share(capital):
    """台指規則用的資金：整個帳戶。SPLIT 開著時，100 萬以上分成三份，這是看 5 天的那一份（tools/spread.py）。"""
    return capital / THIRDS if SPLIT and capital >= SMALL_CAP else capital


def long_lev(price, atr, capital, size=1.0, lev=LEV, risk=RISK, cut=False):
    """這個資金做多的目標槓桿（size＝濾網倍數）。"""
    k, mx = tier(capital, cut)
    return size_lev(lev_cap(price, atr, lev * k, risk * k), size, mx)


def post_lev(price, atr, capital, post_k, cut=False):
    """這個資金在外資轉空後放空的目標槓桿：全倉 × post_k；小帳戶最多 SMALL_MAX 倍。"""
    k, mx = tier(capital, cut)
    x = lev_cap(price, atr, LEV * k, RISK * k) * post_k
    return min(x, mx) if k > 1 else x


def split(equity, price, lev):
    """把目標槓桿換成實際要買的：微台整數口＋正2 補零頭。回傳 {micro, etf2, lev(實際), target}。"""
    one = price * MULT
    q = int(equity * lev / one + 1e-9) if one else 0
    cash = max(0.0, equity * 0.9 - q * one * MARGIN)
    etf = min((equity * lev - q * one) / 2, cash)
    etf = int(etf / 1000 + 0.5) * 1000 if etf >= MIN_ETF else 0
    return {"micro": q, "etf2": etf, "lev": round((q * one + 2 * etf) / equity, 2) if equity else 0, "target": round(lev, 2)}


def lots_text(sp):
    a = [f"微台 {sp['micro']} 口"] if sp["micro"] else []
    if sp["etf2"]:
        a.append(f"正2 約 {sp['etf2'] / 10000:,.1f} 萬元")
    return "＋".join(a) or "資金太少，買不到"


# ---------- 部位的槓桿（理想部位，進場時淨值＝1；signals.py 共用） ----------
def open_lev(pos, lev=LEV, risk=RISK, *, mx=None):
    """進場：記下全倉目標槓桿 lev、每 1 元淨值持有的點數 n、淨值 eq、上次結算價 mk。mx＝總槓桿上限（小帳戶才給）。"""
    L = lev_cap(pos["entry"], pos["atr0"], lev, risk)
    if mx:
        pos["mx"] = mx
    pos.update(lev=round(L, 4), n=size_lev(L, pos.get("size", 1.0), mx) / pos["entry"], eq=1.0, mk=pos["entry"])


def mark(pos, px):
    if "n" in pos:
        pos["eq"] += pos["n"] * (px - pos["mk"])
        pos["mk"] = px


def target_lev(pos):
    return size_lev(pos["lev"], 1.0 if pos.get("top") else pos.get("size", 1.0), pos.get("mx"))


def eff_lev(pos, px=None):
    """實際槓桿＝持有契約值 ÷ 現在淨值。"""
    px = pos["mk"] if px is None else px
    return pos["n"] * px / (pos["eq"] + pos["n"] * (px - pos["mk"]))


def want_add(pos, close):
    return "n" in pos and close > pos["entry"] and eff_lev(pos, close) < target_lev(pos) * (1 - ADD_BAND)


def add_price(pos):
    """收盤漲到多少會觸發補槓桿（照現在的部位算；目標 ×0.9 不到 1 倍就永遠不會觸發 → None）。"""
    if "n" not in pos:
        return None
    t = target_lev(pos) * (1 - ADD_BAND)
    if t <= 1.0001:
        return None
    # n×P ÷ (eq + n×(P − mk)) ＝ t  →  P ＝ t×(n×mk − eq) ÷ (n×(t − 1))
    return max(pos["entry"], t * (pos["n"] * pos["mk"] - pos["eq"]) / (pos["n"] * (t - 1)))


def retarget(pos, px, date, kind):
    """在 px 把部位補回目標槓桿（只加不減），記在 pos["adds"]。"""
    if "n" not in pos:
        return
    mark(pos, px)
    a = eff_lev(pos, px)
    pos["n"] = max(pos["n"], pos["eq"] * target_lev(pos) / px)
    pos.setdefault("adds", []).append({"date": date, "px": px, "kind": kind, "from": round(a, 2), "to": round(eff_lev(pos, px), 2)})


# ---------- 連買加大 ----------
def z_sum(zmap, days):
    """days（交易日，最後一個＝今天）最近 BOOST_N 天的外資期貨 z 加總；每天先取兩位小數（json 和 csv 算出來才會一樣），缺一天就是 None。"""
    v = [zmap.get(d) for d in days[-BOOST_N:]]
    return None if len(v) < BOOST_N or None in v else round(sum(round(x, 2) for x in v), 2)


def boost_lev(pos, px=None):
    """加大以後的實際槓桿：現在 ×BOOST_K，最多到這筆單的總槓桿上限。"""
    a = eff_lev(pos, px)
    return max(a, min(a * BOOST_K, pos.get("mx") or MAX_LEV))


def want_boost(pos, zs):
    """這筆單還沒用過、而且 z 加總夠高。已經在上限的由 boost_full() 記成用掉。"""
    return "n" in pos and "boost" not in pos and zs is not None and zs >= BOOST_SUM


def boost_full(pos, px, date):
    """z 加總夠高、但槓桿已經在上限（差不到 2%）→ 記成用掉，回傳 True。"""
    if boost_lev(pos, px) >= eff_lev(pos, px) * BOOST_MIN:
        return False
    pos["boost"] = {"date": date, "full": True}
    return True


def boost(pos, px, date):
    """在 px 加大（只加不減、一筆一次），記在 pos["boost"] 和 pos["adds"]。"""
    mark(pos, px)
    a, to = eff_lev(pos, px), boost_lev(pos, px)
    if to <= a * 1.005:                    # 開盤跳空往下，實際槓桿已經到上限：不用動
        pos["boost"] = {"date": date, "full": True}
        return
    pos["n"] = pos["eq"] * to / px
    pos["boost"] = {"date": date, "px": px, "from": round(a, 2), "to": round(to, 2)}
    pos.setdefault("adds", []).append({"date": date, "px": px, "kind": "boost", "from": round(a, 2), "to": round(to, 2)})


def weighted_R(pos, px):
    """這筆單對帳戶的損益，用「全倉停損一次」當 1R（半倉、補倉、補槓桿、連買加大都算進去）。"""
    unit = pos["lev"] * INIT_K * pos["atr0"] / pos["entry"]
    return (pos["eq"] + pos["n"] * (px - pos["mk"]) - 1) / unit if unit else 0.0


def why_enter(z, oz):
    parts = []
    if z is not None and z >= ENTER_Z:
        parts.append(f"外資期貨 z {z:+.2f}")
    if oz is not None and oz >= ENTER_Z:
        parts.append(f"外資選擇權 z {oz:+.2f}（台指在季線上）")
    return "、".join(parts) + "（≥+1.5）"


def step(state, bars, zmap, ozmap=None, filt=None, lev=LEV, risk=RISK, mx=None, tier_of=None):
    """把狀態推進到最後一根日K。回傳這次發生的事件。ozmap＝外資選擇權 z（≥+1.5 也進場）。
    filt(訊號日)＝美股濾網（usmkt.risk_filter），skip 就不進場、size 乘在口數上；None＝不套用。
    tier_of(進場日)＝這筆的（倍數, 總槓桿上限）（entry_tier）；沒給就照 lev、risk、mx。"""
    ev = []
    ozmap = ozmap or {}
    idx = {b["d"]: i for i, b in enumerate(bars)}
    last_done = state.get("lastBar")
    start = idx[last_done] + 1 if last_done in idx else 0
    if last_done and last_done not in idx:
        start = next((i for i, b in enumerate(bars) if b["d"] > last_done), len(bars))
    for i in range(start, len(bars)):
        b = bars[i]
        pend = state.get("pending")
        pos = state.get("pos")
        # 1. 開盤：執行昨天決定的進／出場
        if pend and pend["action"] == "enter" and not pos:
            e = b["o"]
            pos = {"entryDate": b["d"], "entry": e, "atr0": pend["atr"], "stop": round(e - INIT_K * pend["atr"]),
                   "high": e, "signalDate": pend["signalDate"], "z": pend.get("z"), "size": pend.get("size", 1.0)}
            k, m = tier_of(b["d"]) if tier_of else (1.0, mx)
            open_lev(pos, lev * k, risk * k, mx=None if tier_of and k == 1 else m)
            if k < 1:
                pos["cut"] = True      # 行情差時進場：補倉、補口數也只到 0.8 倍
            if pend.get("boost"):
                boost(pos, e, b["d"])  # 訊號日 z 加總已經夠高：一進場就用 1.5 倍
            state["pos"] = pos
            ev.append({"type": "entered", "date": b["d"], "price": e, "stop": pos["stop"]})
            state["pending"] = None
        elif pend and pend["action"] == "exit" and pos:
            ev.append(close_pos(state, b["d"], b["o"], "外資 z ≤ −1.5"))
            pos = None
            state["pending"] = None
        elif pend and pend["action"] == "topup" and pos and "top" not in pos:
            pos["top"] = {"date": b["d"], "px": b["o"], "size": round(1.0 - pos.get("size", 1.0), 2)}
            retarget(pos, b["o"], b["d"], "topup")
            if pend.get("boost"):
                boost(pos, b["o"], b["d"])
            ev.append({"type": "topped", "date": b["d"], "price": b["o"]})
            state["pending"] = None
        elif pend and pend["action"] == "add" and pos:
            retarget(pos, b["o"], b["d"], "add")
            if pend.get("boost"):
                boost(pos, b["o"], b["d"])
            ev.append({"type": "added", "date": b["d"], "price": b["o"]})
            state["pending"] = None
        elif pend and pend["action"] == "boost" and pos and "boost" not in pos:
            boost(pos, b["o"], b["d"])
            ev.append({"type": "boosted", "date": b["d"], "price": b["o"]})
            state["pending"] = None
        elif pend:
            state["pending"] = None
        # 2. 盤中：碰停損
        pos = state.get("pos")
        if pos and b["l"] <= pos["stop"]:
            px = min(pos["stop"], b["o"])
            ev.append(close_pos(state, b["d"], px, "碰到停損" + ("（開盤跳空）" if b["o"] < pos["stop"] else "")))
            pos = None
        # 3. 收盤：更新移動停損、決定明天
        if pos:
            mark(pos, b["c"])
            pos["high"] = max(pos["high"], b["h"])
            if b["atr"]:
                new = round(pos["high"] - TRAIL_K * b["atr"])
                if new > pos["stop"]:
                    pos["stop"] = new
                    ev.append({"type": "trail", "date": b["d"], "stop": new})
        z = zmap.get(b["d"])
        oz = ozmap.get(b["d"])
        ma = b.get("ma60") or (sum(x["c"] for x in bars[i - OPT_MA + 1:i + 1]) / OPT_MA if i >= OPT_MA - 1 else None)
        if oz is not None and oz >= ENTER_Z and not (ma and b["c"] > ma):
            oz = None   # 選擇權訊號只在台指收盤 > 60 日線時算
        if z is not None and z <= EXIT_Z:
            oz = None   # 外資期貨轉空的日子不看選擇權訊號（signals.py 同樣條件）
        go = (z is not None and z >= ENTER_Z) or (oz is not None and oz >= ENTER_Z)
        if pos and z is not None and z <= EXIT_Z:
            state["pending"] = {"action": "exit", "signalDate": b["d"], "z": z}
            ev.append({"type": "exit_signal", "date": b["d"], "z": z})
        elif pos and pos.get("size", 1.0) < 1 and "top" not in pos and pos["stop"] >= pos["entry"] \
                and b["c"] - pos["entry"] >= INIT_K * pos["atr0"]:
            state["pending"] = {"action": "topup", "signalDate": b["d"], "R": round((b["c"] - pos["entry"]) / (INIT_K * pos["atr0"]), 2)}
            ev.append({"type": "topup_signal", "date": b["d"]})
        elif pos and want_add(pos, b["c"]):
            state["pending"] = {"action": "add", "signalDate": b["d"], "from": round(eff_lev(pos), 2), "to": round(target_lev(pos), 2)}
            ev.append({"type": "add_signal", "date": b["d"]})
        elif not pos and go and b["atr"]:
            f = filt(b["d"]) if filt else None
            if f and f["skip"]:
                ev.append({"type": "skipped", "date": b["d"], "z": z, "oz": oz, "why": why_enter(z, oz), "filter": f["text"]})
            else:
                state["pending"] = {"action": "enter", "signalDate": b["d"], "z": z, "oz": oz, "why": why_enter(z, oz),
                                     "atr": b["atr"], "close": b["c"], "size": f["size"] if f else 1.0,
                                     "filter": f["text"] if f else None}
                ev.append({"type": "enter_signal", "date": b["d"], "z": z, "oz": oz})
        # 連買加大：明天不出場、這筆還沒用過、z 加總夠高 → 明天開盤一起做（單獨加、和補倉或補口數一起、或一進場就用）
        zs, p = z_sum(zmap, [x["d"] for x in bars[max(0, i - BOOST_N + 1):i + 1]]), state.get("pending")
        if (pos and (p or {}).get("action") != "exit" and want_boost(pos, zs) and not boost_full(pos, b["c"], b["d"])) \
                or (not pos and p and p["action"] == "enter" and zs is not None and zs >= BOOST_SUM):
            state["pending"] = {**(p or {"action": "boost", "signalDate": b["d"]}), "boost": zs}
            ev.append({"type": "boost_signal", "date": b["d"], "sum": zs})
        state["lastBar"] = b["d"]
    return ev


BASE_KEYS = ("lastBar", "pos", "pending", "trades")


def step_last(state, bars, *a, **k):
    """每天呼叫的入口：最後一根日K每次都從「處理它之前的狀態」（state["base"]）重算一次。
    外資資料常比 K 線晚到、官方開高低收晚一點才校正；只算一次的話，晚到的那天會永遠漏掉進出場（2026/12/25 修正）。
    前面的日K照舊只處理一次。回傳最後一根（和它前面還沒處理的）發生的事件。"""
    last, base = bars[-1]["d"], state.get("base") or {}
    if state.get("lastBar") == last:
        if base.get("for") != last:
            return []                         # 剛換成這個版本：處理前的狀態沒存，這一根不重算
        for x in BASE_KEYS:
            state[x] = copy.deepcopy(base.get(x))
        if state["trades"] is None:
            state.pop("trades")               # 小帳戶那一份不記交易
    ev = step(state, bars[:-1], *a, **k)
    state["base"] = {"for": last, **{x: copy.deepcopy(state.get(x)) for x in BASE_KEYS}}
    return ev + step(state, bars, *a, **k)


def mismatch(state, sig, date, fdate):
    """swing.py（一天一天往前走）和 signals.py（每次從頭重算）的台指多單要一樣。資料同一天才比；不同就回傳一句話給推播。"""
    L = (sig.get("systems") or {}).get("txLong") or {}
    if (sig.get("tx") or {}).get("date") != date or (sig.get("foreign") or {}).get("date") != fdate or "pos" not in L:
        return ""
    act = lambda x: (x or {}).get("action") or "沒有動作"
    a, b = state.get("pos"), L["pos"]
    bst = lambda x: bool((x or {}).get("boost"))
    if bool(a) != bool(b) or (a and b and a["entryDate"] != b["entryDate"]) or act(state.get("pending")) != act(L.get("pending")) or bst(state.get("pending")) != bst(L.get("pending")):
        s = lambda p, q: (f"{p['entryDate']} 進場的多單" if p else "空手") + "、明天" + {"enter": "進場", "exit": "出場", "topup": "補倉", "add": "補口數", "boost": "連買加大"}.get(act(q), "沒有動作") + ("（加到 1.5 倍）" if bst(q) and act(q) != "boost" else "")
        return f"⚠ 兩支程式算的不一樣：推播是「{s(a, state.get('pending'))}」，頁面是「{s(b, L.get('pending'))}」。先看頁面，並回報這則訊息"
    return ""


def add_ma60(bars, data_dir):
    """tx_15m.csv 只有約 1～2 個月：用 data/tx_1d.csv（signals.py 滾動保存）補長，算每根的 60 日、200 日均線（b["ma60"]、b["ma200"]）。"""
    closes = {}
    p = os.path.join(data_dir, "tx_1d.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            closes[r["time"]] = float(r["close"])
    for b in bars:
        closes[b["d"]] = b["c"]
    ds = sorted(closes)
    pos = {d: i for i, d in enumerate(ds)}
    for b in bars:
        i = pos[b["d"]]
        b["ma60"] = sum(closes[d] for d in ds[i - OPT_MA + 1:i + 1]) / OPT_MA if i >= OPT_MA - 1 else None
        b["ma200"] = sum(closes[d] for d in ds[i - 199:i + 1]) / 200 if i >= 199 else None
    return bars


def close_pos(state, d, px, why):
    pos = state["pos"]
    pts = px - pos["entry"]
    risk = INIT_K * pos["atr0"]
    top = pos.get("top")
    R = pts / risk if risk else 0.0
    addR = (px - top["px"]) / risk if top and risk else 0.0
    wR = weighted_R(pos, px) if "n" in pos else R * pos.get("size", 1.0) + addR * (top["size"] if top else 0)
    tr = {"entryDate": pos["entryDate"], "entry": pos["entry"], "exitDate": d, "exit": px, "pts": round(pts),
          "R": round(R, 2) if risk else None, "why": why, "size": pos.get("size", 1.0), "top": top,
          "adds": pos.get("adds", []), "wR": round(wR, 2)}
    state.setdefault("trades", []).append(tr)
    state["trades"] = state["trades"][-50:]
    state["pos"] = None
    return {"type": "closed", **tr}


def tier_note(capital, cut=False):
    """推播裡說明用了幾倍的那一行；標準倍數就不寫。"""
    if cut:
        return f"行情差：規則帳戶離最高點超過 15%，口數已經只用 {CUT_K:g} 倍" + ("，小帳戶的 1.5 倍也先關掉" if is_small(capital) else "")
    if is_small(capital):
        return f"帳戶低於 {SMALL_CAP / 10000:.0f} 萬：倍數已經用 {SMALL_K:g} 倍，總槓桿最多 {SMALL_MAX:g} 倍"
    return ""


def summary(state, bars, fj, capital, lev, risk, oj=None, filt=None, cut=False, whole=None):
    """cut＝今天收盤後行情差成不成立（下一筆進場的倍數用）；whole＝整個帳戶的資金（100 萬以上分三份時，capital 是看 5 天的那一份）。"""
    b = bars[-1]
    z = fj.get("z")
    oz = (oj or {}).get("z") if (oj or {}).get("date") == fj.get("date") else None
    fdate = fj.get("date")
    pos, pend = state.get("pos"), state.get("pending")
    whole = whole or capital
    tk, mx = tier(whole, cut)                 # 小帳戶：state 要給小帳戶那一份（run() 的 small）
    lev, risk = lev * tk, risk * tk
    cap_lev = lev_cap(b["c"], b["atr"], lev, risk) if b["atr"] else 0.0
    small = tier_note(whole, cut)
    full = split(capital, b["c"], cap_lev)
    stop_pct = INIT_K * (b["atr"] or 0) / b["c"] if b["c"] else 0
    fnow = filt(b["d"]) if filt else None     # 今天收盤若有訊號，會套用的美股濾網
    out = {"date": b["d"], "close": b["c"], "atr": round(b["atr"]) if b["atr"] else None,
           "atrPct": round(b["atr"] / b["c"] * 100, 2) if b["atr"] else None,
           "foreignDate": fdate, "z": z, "foreignText": fj.get("text"), "optZ": oz, "optText": (oj or {}).get("text"),
           "capital": capital, "pos": pos, "pending": pend, "trades": state.get("trades", [])[-10:],
           "usFilter": fnow,
           "rule": "外資期貨 z ≥ +1.5，或外資選擇權 z ≥ +1.5 且台指在 60 日線上（期貨 z ≤ −1.5 那天不算）→ 隔天開盤做多；標普 500 二十天跌超過 5% 不進場，否則台指在 200 日線下最多半倉，否則 VIX ≥ 25 且台指在季線上不減半且槓桿 ×1.5（總槓桿最多 3 倍），否則費半距 200 日線不到 +10% 減半；微台整數口＋正2 補零頭；初始停損 −2×ATR20，移動停損＝進場後最高 −3×ATR20；半倉單停損過成本且賺 +1R 補滿；賺錢且實際槓桿低於目標 9 成就補口數；外資期貨 z 5 天加總 ≥ +7.5 → 隔天開盤實際槓桿 ×1.5（一筆一次、總槓桿上限不變）；z ≤ −1.5 隔天開盤出場。資金低於 100 萬：倍數 ×1.5、總槓桿最多 3.75 倍。規則帳戶離最高點超過 15%：下一筆起只用 0.8 倍（1.5 倍也先關掉），回到 5% 以內恢復",
           "sizing": {"micro": full["micro"], "etf2": full["etf2"], "levCap": round(cap_lev, 2),
                      "lossPctPerStop": round(full["lev"] * stop_pct * 100, 1),
                      "note": f"微台＝floor(資金×min({lev},停損上限{int(risk * 100)}%換算槓桿)÷契約值)；正2＝剩下的金額÷2"}}
    stale = fdate != b["d"]
    skipped = [e for e in state.get("_events", []) if e["type"] == "skipped" and e["date"] == b["d"]]
    equity = capital * pos.get("eq", 1.0) if pos else capital       # 規則部位照這筆損益推估的淨值
    zs = z_sum(z_by_date(fj), [x["d"] for x in bars]) if not stale else None
    out["zSum"] = zs
    bz = (pend or {}).get("boost")            # 明天開盤要連買加大（z 加總）
    bwhy = f"外資期貨 z 最近 {BOOST_N} 天加總 {bz:+.2f}（≥+{BOOST_SUM:g}）" if bz else ""
    if pend and pend["action"] == "enter":
        est = round(b["c"] - INIT_K * pend["atr"])
        k = pend.get("size", 1.0)
        sp = split(capital, b["c"], size_lev(cap_lev, k * (BOOST_K if bz else 1), mx))
        out["sizing"].update({"size": k, "boost": bool(bz), "microAdj": sp["micro"], "etf2Adj": sp["etf2"], "lev": sp["lev"], "target": sp["target"]})
        out["status"], out["title"] = "enter", "日線波段｜明天 08:45 開盤做多" + ("（口數減半）" if k < 1 else "（VIX 高，加大）" if k > 1 else "") + ("（連買加大）" if bz else "")
        lines = [f"買：{lots_text(sp)}（合計 {sp['lev']:.2f} 倍；目標 {sp['target']:.2f} 倍{'，已減半' if k < 1 else f'，VIX ≥ 25 已加大（×{k:g}，總槓桿最多 {mx:g} 倍）' if k > 1 else ''}）",
                 f"停損：成交價 − {round(INIT_K * pend['atr']):,} 點（以今收 {b['c']:,.0f} 估約 {est:,}），觸價單只掛日盤；日盤碰到就微台和正2 一起賣",
                 f"碰到停損一次約虧資金 {sp['lev'] * stop_pct * 100:.0f}%",
                 f"理由：{pend.get('why') or why_enter(pend.get('z'), pend.get('oz'))}",
                 *([f"連買加大：{bwhy}，口數已經 ×{BOOST_K:g}（總槓桿最多 {mx:g} 倍）；這筆單不會再加第二次"] if bz else []),
                 f"（資金以 {capital / 10000:,.0f} 萬算；正2 09:00 開盤才買得到）"]
        if small:
            lines.insert(1, small)
        if pend.get("filter"):
            lines.append("美股濾網：" + pend["filter"].replace("美股濾網：", ""))
    elif skipped and not pos:
        e = skipped[-1]
        out["status"], out["title"] = "skip", "日線波段｜訊號被擋，明天不進場"
        lines = [f"{e['why']}，本來明天要做多",
                 f"但 {e['filter']}",
                 "標普 500 二十天跌超過 5% 時，外資轉多常常只是搶反彈"]
    elif pend and pend["action"] in ("topup", "add", "boost") and pos:
        top, only = pend["action"] == "topup", pend["action"] == "boost"
        pmx = pos.get("mx") or MAX_LEV
        to = boost_lev(pos, b["c"]) if only else pos["lev"] if top else target_lev(pos)
        if bz and not only:                   # 先補再加
            to = max(to, min(to * BOOST_K, pmx))
        now, sp = split(equity, b["c"], eff_lev(pos, b["c"])), split(equity, b["c"], to)
        out["sizing"].update({"from": now, "to": sp, "equity": round(equity)})
        out["status"] = pend["action"]
        out["title"] = "日線波段｜明天開盤補倉（半倉→全倉）" if top else "日線波段｜明天開盤加大（外資連買）" if only else "日線波段｜明天開盤補口數（把槓桿補回來）"
        why = (f"{bwhy}，實際槓桿 {eff_lev(pos, b['c']):.2f} → {to:.2f} 倍（×{BOOST_K:g}，總槓桿最多 {pmx:g} 倍）；這筆單只加這一次" if only else
               f"停損 {pos['stop']:,} 已在成本 {pos['entry']:,.0f} 以上，今收 {b['c']:,.0f} 賺 {pend.get('R', 0):+.1f}R" if top else
               f"賺錢後實際槓桿掉到 {pend['from']:.2f} 倍，低於目標 {pend['to']:.2f} 倍的 9 成") + (f"；另外{bwhy}，再加到 {to:.2f} 倍" if bz and not only else "")
        same = sp["micro"] <= now["micro"] and sp["etf2"] <= now["etf2"]
        lines = [f"調整到：{lots_text(sp)}（現在約 {lots_text(now)}）；" + ("算出來口數一樣，不用動" if same else "只加不減，手上比這個多就不用動"),
                 f"停損不變：{pos['stop']:,}，加進來的也用同一個停損" + (f"；加完碰到停損約虧資金 {sp['lev'] * max(0.0, b['c'] - pos['stop']) / b['c'] * 100:.0f}%" if bz else ""),
                 f"理由：{why}" + ("。這筆是行情差時進場的，只補到 0.8 倍" if pos.get("cut") else ""),
                 f"（淨值以 {equity / 10000:,.1f} 萬估；請用自己帳戶的淨值在頁面重算）"]
    elif pend and pend["action"] == "exit":
        out["status"], out["title"] = "exit", "日線波段｜明天 08:45 開盤出場"
        lines = ["微台和正2 全部出場；同一個開盤放空，抱 1～2 天（放空另外推播）",
                 f"理由：外資期貨 z {pend['z']:+.2f}（≤−1.5）",
                 f"進場 {pos['entryDate'][5:]} @ {pos['entry']:,.0f}，今收 {b['c']:,.0f}（{b['c'] - pos['entry']:+,.0f} 點）"]
    elif pos:
        out["status"], out["title"] = "hold", "日線波段｜持有中"
        r = (b["c"] - pos["entry"]) / (INIT_K * pos["atr0"])
        half = pos.get("size", 1.0) < 1 and "top" not in pos
        ap = add_price(pos)
        out["addPrice"] = round(ap) if ap else None
        lines = [f"停損 {pos['stop']:,}（進場後最高 {pos['high']:,.0f} − 3×ATR，只往上移）",
                 f"進場 {pos['entryDate'][5:]} @ {pos['entry']:,.0f}，今收 {b['c']:,.0f}（{b['c'] - pos['entry']:+,.0f} 點，{r:+.1f}R）"
                 + ("；半倉" if half else "；VIX 加大" if pos.get("size", 1.0) > 1 else ""),
                 "接下來：",
                 f"・日盤盤中跌到 {pos['stop']:,} → 馬上全部出場（夜盤跌破不用動，隔天 08:45 開盤還在停損下就開盤出）",
                 f"・外資期貨 z ≤ −1.5（現在 {z:+.2f}）→ 隔天開盤出場，同時放空 1～2 天" if z is not None else "・外資資料缺"]
        if half:
            lines.append(f"・停損移到 {pos['entry']:,.0f} 以上，而且收盤 ≥ {pos['entry'] + INIT_K * pos['atr0']:,.0f} → 隔天補到全倉")
        elif ap:
            lines.append(f"・收盤 ≥ {ap:,.0f} → 隔天開盤補口數")
        if "boost" not in pos and boost_lev(pos, b["c"]) >= eff_lev(pos, b["c"]) * BOOST_MIN:
            lines.append(f"・外資期貨 z 最近 {BOOST_N} 天加總 ≥ +{BOOST_SUM:g}" + (f"（現在 {zs:+.2f}）" if zs is not None else "") + f" → 隔天開盤加大到 {BOOST_K:g} 倍（只加一次）")
    else:
        out["status"], out["title"] = "flat", "日線波段｜今天沒訊號"
        k = 1.0 if not fnow else fnow["size"]
        sp = split(capital, b["c"], size_lev(cap_lev, k or 1.0, mx))
        lines = [(f"外資期貨 z {z:+.2f}" + (f"、選擇權 z {oz:+.2f}" if oz is not None else "") + "（期貨 z ≥+1.5，或選擇權 z ≥+1.5 且台指在季線上，才進場）") if z is not None else "外資資料缺",
                 f"空手。現在若有訊號會買：{lots_text(sp)}" + ("（口數減半）" if k == 0.5 else "（VIX 高，加大）" if k > 1 else "") if k else "空手。現在就算有訊號，美股濾網也會擋住"]
        if z is not None and z <= EXIT_Z and oz is not None and oz >= ENTER_Z:
            lines.append("選擇權 z 達標，但外資期貨 z ≤ −1.5（外資轉空）→ 不進場")
        if small and k:
            lines.insert(2, small)
        if fnow:
            lines.append("美股濾網：" + fnow["text"].replace("美股濾網：", ""))
    if stale:
        lines.append(f"⚠ 外資資料日期 {fdate} 和今天日K {b['d']} 不同，訊號可能還沒更新")
    elif oj and oj.get("date") != fdate and not (pend and pend["action"] in ("enter", "exit")):
        lines.append("外資選擇權今天的資料還沒到：到了會再算一次，結果不同會再推")
    closed = [e for e in state.get("_events", []) if e["type"] == "closed"]
    for c in closed:
        lines.insert(0, f"已出場 {c['exitDate'][5:]} @ {c['exit']:,.0f}（{c['why']}）：{c['pts']:+,} 點，{c['R']:+.2f}R")
    out["message"] = "\n".join(lines)
    out["stale"] = stale
    out["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return out


def send(title, msg, prio=3):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic or os.environ.get("SWING_LIVE") != "1":
        return False, "沒開推播（SWING_LIVE≠1 或沒 NTFY_TOPIC）"
    title, msg = mktdays.fix_when(title), mktdays.fix_when(msg)      # 「明天」→ 正確的日子（凌晨推＝今天；週末、休市＝12/28（一））
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    body = {"topic": topic, "title": title, "message": msg, "priority": prio, "tags": ["calendar"]}
    if os.environ.get("NOTIFY_CLICK"):
        body["click"] = os.environ["NOTIFY_CLICK"]
    hdr = {"Content-Type": "application/json"}
    if os.environ.get("NTFY_TOKEN"):
        hdr["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"]
    try:
        req = urllib.request.Request(server, data=json.dumps(body, ensure_ascii=False).encode(), headers=hdr, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300, f"HTTP {r.status}"
    except Exception as e:  # noqa
        return False, f"{type(e).__name__}: {e}"


def read_signals(data_dir):
    """signals.json。signals.py 先跑（update.yml），所以是今天收盤的；沒有就空的。lev8＝行情差的狀態（沒有＝當作正常）。"""
    try:
        return json.load(open(os.path.join(data_dir, "signals.json"), encoding="utf-8")) or {}
    except Exception:  # noqa
        return {}


def pause_line(data_dir, out, capital=PUB_CAP):
    """規則帳戶（照你的倍數算）掉超過 35%（signals.py 推過「先暫停」、還沒解除）時，進場的推播第一行先提醒。"""
    import signals
    return signals.PAUSED if out["status"] == "enter" and signals.paused(data_dir, capital) else None


def no_data(out, now):
    """晚上 21:00 那次更新，今天的日K或外資資料還沒到 → (標題, 內文)，不然使用者會以為是「今天沒訊號」。資料齊了、還沒到晚上、休市就回傳 None。"""
    day = now.strftime("%Y-%m-%d")
    miss = [n for n, d in (("日K", out["date"]), ("外資未平倉", out["foreignDate"])) if d != day]
    if not miss or not mktdays.is_open(day) or now.hour * 60 + now.minute < 20 * 60 + 50:
        return None
    return ("日線波段｜今天的資料還沒到齊", f"到 {now:%H:%M} 還沒有今天的{'、'.join(miss)}，明天要不要進出場還不知道\n"
            "清晨 05:20～06:00 會再抓，有訊號會補推；手上有單的話停損照掛（今天是颱風假就不用管）")


def flat_line(sig, capital=PUB_CAP, data_dir=""):
    """空手那天的推播多一行：今晚、明天有沒有當沖單和夜盤單要看（gap10.py、night.py）。沒有資料、已經停用就不寫。"""
    import gap10
    if gap10.both_off(data_dir, sig, capital):
        return None
    n, g, atr = (sig.get("night") or {}).get("next") or {}, (sig.get("gap10") or {}).get("next") or {}, [(sig.get("tx") or {}).get(k) for k in ("atr", "close")]
    a = []
    if n and not n.get("kind") and not gap10.mine(sig["night"], capital, *atr).get("stop"):
        a.append(f"今晚 {n['at']} 看夜盤單")
    if g and not g.get("busy") and not gap10.mine(sig["gap10"], capital, *atr).get("stop"):
        a.append("明天 10:00 看跳空單")
    return "空手時還有：" + "、".join(a) + "。有訊號才推播" if a else None


def run(data_dir, now=None):
    bars = add_atr(daily_bars(os.path.join(data_dir, "tx_15m.csv")))
    add_ma60(bars, data_dir)
    fj = json.load(open(os.path.join(data_dir, "foreign.json"), encoding="utf-8"))
    sp = os.path.join(data_dir, "swing_state.json")
    state = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    if not state:   # 第一次：從最後一根開始，不回溯（避免依舊資料自動「進場」）
        state = {"lastBar": bars[-2]["d"] if len(bars) > 1 else None, "pos": None, "pending": None, "trades": []}
    try:
        oj = json.load(open(os.path.join(data_dir, "opt_foreign.json"), encoding="utf-8"))
    except Exception:  # noqa  沒有選擇權資料就只用期貨 z
        oj = {}
    ozmap = {h["date"]: h["z"] for h in oj.get("history", []) if h.get("z") is not None}
    spx, sox = usmkt.load(data_dir)
    vix = usmkt.load_vix(data_dir)
    ma = {b["d"]: b.get("ma60") and b["c"] > b["ma60"] for b in bars}   # VIX 加大要台指收盤在季線上
    lo200 = {b["d"]: bool(b.get("ma200") and b["c"] < b["ma200"]) for b in bars}   # 在 200 日線下最多半倉
    filt = (lambda d: usmkt.risk_filter(spx, sox, d, vix, bool(ma.get(d)), lo200.get(d))) if (spx or sox or vix) else None
    capital, lev, risk = capital_now(), env_f("SWING_LEV", LEV), env_f("SWING_RISK", RISK)
    zm = z_by_date(fj)
    # 小帳戶另外記一份部位：進出場和停損完全一樣，只有目標槓桿、補口數的時間不同（和資金是多少無關，兩份都一直算）
    sm = state.get("small") or {k: copy.deepcopy(state.get(k)) for k in ("lastBar", "pos", "pending")}
    import signals                                    # 行情差：每筆單用「前一個收盤」的狀態決定倍數
    sig = read_signals(data_dir)
    v8 = sig.get("lev8") or {}
    cut = lambda d: signals.cut_at(v8, d)
    ev = step_last(state, bars, zm, ozmap, filt, lev, risk, tier_of=lambda d: entry_tier(d, False, cut))
    step_last(sm, bars, zm, ozmap, filt, lev, risk, tier_of=lambda d: entry_tier(d, True, cut))
    sm.pop("trades", None)
    state["small"] = sm

    def view(cap):
        use, part = sm if is_small(cap) else state, share(cap)
        o = summary({**state, "pos": use["pos"], "pending": use["pending"], "_events": ev}, bars, fj, part, lev, risk, oj, filt, bool(v8.get("on")), cap)
        if part != cap and o["status"] != "flat":
            o["message"] += f"\n（帳戶 100 萬以上分三份，這是看 5 天的那一份，用 {part / 10000:,.0f} 萬算；看 4 天、6 天的另外推播）"
        fl = flat_line(sig, cap, data_dir) if o["status"] == "flat" and (sig.get("tx") or {}).get("date") == o["date"] else None
        if fl:
            o["message"] += "\n" + fl
        pz = pause_line(data_dir, o, cap)
        if pz:
            o["message"] = pz + "\n" + o["message"]
        return o

    out = view(capital)
    if os.environ.get("SWING_CAPITAL", "").strip() and not read_capital(os.environ["SWING_CAPITAL"]):
        out["message"] += "\n⚠ GitHub Secret 的 SWING_CAPITAL 看不懂，口數先用 40 萬算。請改成純數字，例如 400000"
    pub = view(PUB_CAP)                       # 公開檔看不出真的資金
    key = f"{out['date']}|{out['foreignDate']}|{out['status']}"
    if state.get("sentKey") != key and not out["stale"]:
        prio = 4 if out["status"] in ("enter", "exit", "skip", "topup", "add", "boost") or any(e["type"] == "closed" for e in ev) else 3
        ok, msg = send(out["title"], out["message"], prio)
        pub["push"] = msg
        if ok:
            state["sentKey"] = key
    now = now or datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None)
    for k, msg in (("lateKey", no_data(out, now)), ("diffKey", mismatch(state, sig, out["date"], out["foreignDate"]))):
        if msg and state.get(k) != out["date"]:
            t, m = msg if isinstance(msg, tuple) else ("日線波段｜程式對不起來，請看一下", msg)
            if send(t, m, 5 if k == "diffKey" else 4)[0]:
                state[k] = out["date"]
    json.dump(pub, open(os.path.join(data_dir, "swing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(state, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return pub


if __name__ == "__main__":
    d = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    o = run(d)
    print(capital_note()); print(o["title"]); print(o["message"])
