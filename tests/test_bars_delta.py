"""bars_delta.py 測試：用 repo 裡現有的資料檔。
檢查：全量輸出根數、since 之後才輸出、重算的均線和資料檔一致、只有最後一根可能是沒走完。"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import bars_delta as bd

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


def parse(rows):
    return [r.split(",") for r in rows]


def test():
    full = bd.build(DATA)
    assert len(full["b15"]) == 360 and len(full["b60"]) == 300, (len(full["b15"]), len(full["b60"]))
    r15 = parse(full["b15"])
    keys = [r[0] for r in r15]
    assert keys == sorted(keys) and len(set(keys)) == len(keys)
    assert all(len(r) == 6 for r in r15[:-1]), "只有最後一根可以帶沒走完標記"
    # since：只輸出那根和之後
    k = keys[-3]
    d = bd.build(DATA, since15=k, since60=full["last60"])
    assert [r.split(",")[0] for r in d["b15"]] == keys[-3:], d["b15"]
    assert len(d["b60"]) == 1
    # 沒有比 since 更新的K → 只回最後一根（給頁面更新）
    d = bd.build(DATA, since15=keys[-1])
    assert len(d["b15"]) == 1
    # 頁面用這些收盤重算 15分20MA，要和 csv 一致
    src = {}
    import csv
    for r in csv.DictReader(open(os.path.join(DATA, "tx_15m.csv"))):
        src[bd.key(r["time"])] = r["ma20"]
    c = [float(r[4]) for r in r15]
    n = 0
    for i in range(19, len(r15)):
        s = src.get(r15[i][0])
        if s:
            assert abs(sum(c[i - 19:i + 1]) / 20 - float(s)) < 0.11, r15[i][0]
            n += 1
    assert n > 100
    print("ok", len(full["b15"]), len(full["b60"]), "ma20 checked", n)


if __name__ == "__main__":
    test()
