"""fetch.py：下載頁壞掉、檔案壞掉時不能整個停下來（2026/12/25 休市日早上真的發生過）。python tests/test_fetch.py"""
import io, json, os, sys, tempfile, zipfile
from datetime import date, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import fetch as F
# 猜檔名：最近 5 個交易日＋下一個交易日，加上已經有的
g = F.guess_files(["Daily_2026_12_01.zip"], datetime(2026, 12, 25, 9, 30))
assert [f for _, f in g] == ["Daily_2026_12_01.zip", "Daily_2026_12_18.zip", "Daily_2026_12_21.zip", "Daily_2026_12_22.zip", "Daily_2026_12_23.zip", "Daily_2026_12_24.zip", "Daily_2026_12_28.zip"], g
def z(rows):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as f:
        f.writestr("a.csv", ("成交日期,商品代號,到期月份,成交時間,價格,數量\n" + "\n".join(rows)).encode("big5"))
    return b.getvalue()
def tick(d, t, p, q=20): return f"{d},TX     ,202701     ,{t},{p},{q},-,-"
tmp = tempfile.mkdtemp(); F.DATA, F.BARS = tmp, os.path.join(tmp, "bars"); os.makedirs(F.BARS)
json.dump({"date": "2026-12-24", "text": "x"}, open(os.path.join(tmp, "foreign.json"), "w"))
good = {f"Daily_2026_12_{d}.zip": z([tick(f"202612{d}", "084500", 38000 + i) for i in range(3)] + [tick(f"202612{d}", f"{h:02d}{m:02d}00", 38000 + h * 10 + m) for h in range(9, 13) for m in (0, 15, 30, 45)]) for d in ("22", "23", "24")}
page = "".join(f'<a href="{k}">' for k in good).encode()
bad = {}
def get(url, tries=3):
    if url in bad: raise bad[url]
    if url == F.LIST_URL: return page
    fn = url.rsplit("/", 1)[1]
    if fn not in good: raise OSError("404")
    return good[fn]
F.get = get
sys.path.insert(0, os.path.join(ROOT, "tools")); import txalt
alt = []; txalt.fill = lambda bars, done: (alt.append(1), [])[1]          # 備援行情另外測（test_txalt.py），這裡不連網
import analyze
F.main(); s0 = open(os.path.join(tmp, "tx_15m.csv")).read(); assert s0.count("\n") > 40, s0[:300]
bad[F.LIST_URL] = OSError("維護中")                      # 下載頁打不開：直接猜檔名，結果一樣
F.main(); assert open(os.path.join(tmp, "tx_15m.csv")).read() == s0
bad.clear(); keep = good["Daily_2026_12_24.zip"]; good["Daily_2026_12_24.zip"] = b"<html>error</html>"      # 檔案變成錯誤頁：跳過，舊的K線還在
F.main(); assert open(os.path.join(tmp, "tx_15m.csv")).read() == s0
page = b"<html>maintenance</html>"; good["Daily_2026_12_24.zip"] = keep                                       # 下載頁有開、但沒有清單
F.main(); assert open(os.path.join(tmp, "tx_15m.csv")).read() == s0
bad[F.LIST_URL] = __import__("urllib.error").error.HTTPError("u", 403, "Forbidden", {}, None); n = len(alt)      # 網站擋住：不硬試每個檔案，直接換備援
calls = []; F.get = lambda url, tries=3: (calls.append(url), get(url))[1]
F.main(); assert calls == [F.LIST_URL] and len(alt) == n + 1 and open(os.path.join(tmp, "tx_15m.csv")).read() == s0
bad.clear(); st = json.load(open(os.path.join(tmp, "state.json"))); st["done"]["Daily_2026_12_22.zip"]["alt"] = True      # 恢復以後：備援存的那天用官方的蓋掉
page = b"".join(f'<a href="Daily_2026_12_{d}.zip">'.encode() for d in (17, 18, 21, 22, 23, 24)); json.dump(st, open(os.path.join(tmp, "state.json"), "w")); F.main()
st = json.load(open(os.path.join(tmp, "state.json"))); assert "alt" not in st["done"]["Daily_2026_12_22.zip"]
print("test_fetch OK")
