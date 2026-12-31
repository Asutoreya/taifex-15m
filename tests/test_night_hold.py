"""tools/night_hold.py 假資料測試：β、少走／多走、清晨先記收盤後補結果、停損、合約不同、重跑不變。python tests/test_night_hold.py"""
import csv, json, os, shutil, sys, tempfile
from datetime import datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import night_hold as H  # noqa: E402
bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print(("OK   " if ok else "FAIL ") + name)


def grid(d0, hm, n, px, contract, ses):
    """從 d0 hm 起 n 根 15 分K；px＝{開始時間: (開, 高, 低, 收)}，沒寫的照前一根收盤。"""
    out, t, last = [], datetime.fromisoformat(d0 + "T" + hm), None
    for _ in range(n):
        k = px.get(t.strftime("%H:%M")) or (last,) * 4
        out.append(dict(time=t.strftime("%Y-%m-%d %H:%M"), open=k[0], high=k[1], low=k[2], close=k[3], volume=1, contract=contract, session=ses)); last = k[3]; t += timedelta(minutes=15)
    return out


E, D1 = "2026-12-28", "2026-12-29"
f = lambda p: (p, p, p, p)
UP = {"15:00": f(38000), "22:30": (38000, 38260, 38000, 38250), "23:00": (38250, 38300, 38200, 38280), "04:45": (38280, 38400, 38280, 38380)}     # +1%：22:30 開 38000 → 05:00 38380
nt = lambda px=UP: grid(E, "15:00", 56, px, "202701", "night")
dy = lambda px, c="202701", n=20: grid(D1, "08:45", n, px, c, "day")
DAY = {"08:45": f(38400), "09:45": f(38500), "13:30": f(38900)}
tx = [{"d": E, "c": 38000, "atr": 1000.0, "ma": 39000}, {"d": D1, "c": 38900, "atr": 1000.0, "ma": 39000}]
SG = {"night": {"last": {"d": E, "dir": 1}, "trades": []}}
old = {f"2026-{m:02d}-{d:02d}": (0.5 * x, x) for m in (9, 10, 11) for d in range(1, 26) for x in [((m * 7 + d * 3) % 11 - 5) / 5]}   # 台指永遠走小那的一半：β＝0.5
nd = lambda r: {E: [100.0, 0, 0, 100 + r]}
go = lambda rows, r=3.0, sig=SG, log=(), now="2026-12-29 05:21": H.update(rows, tx, nd(r), sig, log, old, now)[0]

check("β＝前 60 晚的倍數，不含當晚；不夠 60 晚就沒有", abs(H.beta({**old, E: (9, -9)}, E) - .5) < 1e-9 and H.beta(dict(list(old.items())[:59]), E) is None)
a = go(nt())
check("清晨：小那 +3%、台指 +1% → 少走，先記判斷，結果空著", len(a) == 1 and a[0]["side"] == "少走" and a[0]["rel"] == round((1 - 1.5) / 100 * 38, 3) and a[0]["seen"] == "2026-12-29 05:21" and not a[0].get("how") and a[0]["real"] == 1 and a[0]["below"] == 1)
check("小那只 +1% → 多走", go(nt(), 1.0)[0]["side"] == "多走")
check("小那還沒到 → 先不記", H.update(nt(), tx, {}, SG, [], old, "x")[0] == [])
b = go(nt() + dy(DAY), -9.0, log=a, now="2026-12-29 16:45")
check("收盤後補結果：08:45 38400 → 10:00 38500（+0.1）、收盤 38900（+0.5）；判斷和時間不回頭改", b[0]["side"] == "少走" and b[0]["seen"] == a[0]["seen"] and (b[0]["o845"], b[0]["m10"], b[0]["more"], b[0]["how"]) == (38400, .1, .5, "收盤"))
check("日盤還沒走完 → 不補", not go(nt() + dy(DAY, n=8), log=a)[0].get("how"))
c = go(nt() + dy({"08:45": f(38400), "11:00": (38400, 38400, 37000, 37200)}))
check("留著以後碰停損（38250 − 750）→ 用停損價，10:00 那欄不受影響", c[0]["how"] == "停損" and c[0]["more"] == round((37500 - 38400) / 1000, 3) and c[0]["m10"] == 0)
c = go(nt() + dy({"08:45": f(37400)}))
check("08:45 一開盤就在停損外面 → 和照規則平倉一樣（0）", c[0]["how"] == "停損" and c[0]["more"] == 0)
c = go(nt({**UP, "02:00": (38200, 38200, 37400, 37500)}) + dy(DAY))
check("夜裡就碰停損 → 沒有要不要留的問題", c[0]["how"] == "夜裡停損" and c[0].get("more") is None)
c = go(nt() + dy(DAY, "202702"), log=a)
check("隔天換了合約 → 不算", c[0]["how"] == "合約不同" and c[0].get("more") is None)
c = go(nt() + dy(DAY), sig={"night": {"last": {"d": E, "dir": 0, "busy": True}}, "gap10": {"last": {"d": D1, "dir": -1}}})
check("規則有部位的晚上：real＝0 只當參考；10:00 有早盤單訊號 → gap10＝1", c[0]["real"] == 0 and c[0]["gap10"] == 1)
dn = {"15:00": f(38000), "22:30": (38000, 38000, 37740, 37750), "23:00": (37750, 37760, 37700, 37720), "04:45": f(37620)}
check("空單：台指 −1%、小那 −3% → 少走；小那 −1% → 多走；往下走才多賺", go(nt(dn), -3.0)[0]["side"] == "少走" and go(nt(dn), -1.0)[0]["side"] == "多走" and go(nt(dn) + dy({"08:45": f(37600), "13:30": f(37300)}), -3.0)[0]["more"] == .3)
check("沒動超過 0.15 ATR → 沒有單、不記", go(nt({**UP, "22:30": f(38100)})) == [])

# 整支跑一次（離線）：讀檔、存檔、重跑不變
t = tempfile.mkdtemp()
W = lambda n, cols, rows: H.write_csv(os.path.join(t, n), cols, rows)
W("tx_15m.csv", ["time", "open", "high", "low", "close", "volume", "contract", "session"], nt() + dy(DAY))
W("tx_1d.csv", ["time", "open", "high", "low", "close"], [dict(time=(datetime(2026, 12, 28) - timedelta(days=k)).strftime("%Y-%m-%d"), open=38000, high=38500, low=37500, close=38000) for k in range(70, -1, -1)])
W("ndx_1d.csv", ["time", "open", "high", "low", "close"], [dict(time=E, open=100, high=104, low=99, close=103)])
W("night_move.csv", ["d", "tx", "ndx"], [{"d": d, "tx": v[0], "ndx": v[1]} for d, v in old.items()])
json.dump(SG, open(os.path.join(t, "signals.json"), "w"))
L = H.run(t, offline=True, now="2026-12-29 16:45")
one = open(os.path.join(t, "night_hold.csv"), encoding="utf-8").read()
H.run(t, offline=True, now="2026-12-30 05:21")
check("存檔後重跑，內容不變", len(L) == 1 and L[0]["more"] == .5 and one == open(os.path.join(t, "night_hold.csv"), encoding="utf-8").read())
check("這一晚的漲跌也存進 night_move.csv", [r for r in csv.DictReader(open(os.path.join(t, "night_move.csv")))][-1] == {"d": E, "tx": "1.0", "ndx": "3.0"})
s = H.summary(H.read_csv(os.path.join(t, "night_hold.csv")))
check("摘要：真的做的少走 1 筆 +0.50", "少走 1 筆 平均 +0.50 ATR、100% 多賺" in s[1])
check("沒有推播、不寫 signals.json", "send(" not in open(H.__file__, encoding="utf-8").read() and json.load(open(os.path.join(t, "signals.json"))) == SG)
shutil.rmtree(t)
print("全部通過" if not bad else f"{bad} 項失敗"); sys.exit(bool(bad))
