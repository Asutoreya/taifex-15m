import re
def sub(p, pairs):
    s=open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1,(p,s.count(a),a[:80]); s=s.replace(a,b)
    open(p,'w',encoding='utf-8').write(s)
sub('tools/gap10.py',[
('6. 停用線：累計損益從高點回落 5 ATR（STOP_DD）→ 停止推播、重新檢查。','6. 停用線：累計損益從高點回落 5 ATR（STOP_DD）→ 停止推播、重新檢查；之後帳面漲回來也不會自己恢復（要恢復就把 START 改成檢查完那天）。'),
('def stats(trades, start=START):\n    """實戰成績（ATR 單位，已扣成本）：只算 start 以後的單。"""\n',
 'def stats(trades, start=START, key="r"):\n    """實戰成績（ATR 單位，已扣成本）：只算 start 以後的單。key="rS"＝停損 0.5 ATR 那個版本（資金小的帳戶做的）。\n    stop：曾經從高點掉 STOP_DD 就一直是停用（以前只看現在的回檔，漲回來會不聲不響又開始推，2026/12/25 修正）。"""\n'),
('''        n += 1; w += t["r"] > 0
        cum += t["r"]; peak = max(peak, cum)''','''        r = t.get(key, t["r"])
        n += 1; w += r > 0
        cum += r; peak = max(peak, cum)'''),
('"line": -STOP_DD, "stop": dd <= -STOP_DD}\n','"line": -STOP_DD, "stop": mdd <= -STOP_DD}\n\n\ndef mine(sec, capital, atr):\n    """signals.json 的 gap10／night → 這個帳戶真正在做的那個版本（停損 0.75 或 0.5 ATR）的成績。"""\n    sec = sec or {}\n    return (sec.get("statsS") if atr and size(capital, atr)[1] == SL_SMALL else None) or sec.get("stats") or {}\n'),
('"trades": [keep(t) for t in T[-8:]], "stats": stats(T),','"trades": [keep(t) for t in T[-8:]], "stats": stats(T), "statsS": stats(T, key="rS"),'),
('''         f"停利 {f0(e + d * tp)}（{TP_K:g} ATR，很少碰到）",
''','''         f"停利 {f0(e + d * tp)}（{TP_K:g} ATR，很少碰到）。停損、停利一張成交，另一張馬上取消",
'''),
('''    if ((sig.get("gap10") or {}).get("stats") or {}).get("stop"):
        return done("paused", f"累計損益從高點回落超過 {STOP_DD:g} ATR，已停用")
    import signals
    capital = 400000 if dry else swing.capital_now()      # 試跑會把內容印在公開的 Actions 紀錄：用預設金額，不用真的資金
''','''    import signals
    capital = 400000 if dry else swing.capital_now()      # 試跑會把內容印在公開的 Actions 紀錄：用預設金額，不用真的資金
    if mine(sig.get("gap10"), capital, tx.get("atr")).get("stop"):
        return done("paused", f"累計損益從高點回落超過 {STOP_DD:g} ATR，已停用")
'''),
('''    c = {"date": day, "status": "", "dir": 0, "why": ""}

    def done(status, why="", **k):''','''    c = {"date": day, "status": "", "dir": 0, "why": ""}
    if old.get("date") == day and old.get("warned"):
        c["warned"] = True                      # 「自己看」已經推過，同一天不再推

    def done(status, why="", **k):'''),
('''    before = [x for x in m["ticks"] if x[0] <= "10:00"]
''','''    before = [x for x in m["ticks"] if x[0] <= "10:00"]
    if not before or before[0][0] > "08:47":
        return blind(done, clock, c, sig, data_dir, day, "沒有 08:45 開盤那一分鐘的價格", dry)
'''),
('''            body = f"{'多' if d > 0 else '空'}單 {f0(e)} 進，{hit[1]} {f0(hit[2])}（{(hit[2] - e) * d:+,.0f} 點）\\n照規則已經出場；還沒出的話現在就平倉"
''','''            body = f"{'多' if d > 0 else '空'}單 {f0(e)} 進，{hit[1]} {f0(hit[2])}（{(hit[2] - e) * d:+,.0f} 點）\\n照規則已經出場；還沒出的話現在就平倉。另一張還掛著的單記得取消"
'''),
])
s=open('tools/gap10.py',encoding='utf-8').read()
i=s.index('def blind(done, clock, c, sig'); j=s.index('def run_exit(data_dir')
s=s[:i]+'''def blind(done, clock, c, sig, data_dir, day, err, dry):
    """空手的日子抓不到行情：第二次（10:03 那輪）還是不行就推一則，請使用者自己看。一天只推一次；資金不夠 1 口就不推。"""
    t = clock()
    if (10, 2) <= (t.hour, t.minute) < T_LATE and not dry and not c.get("warned"):
        a = float(sig["tx"]["atr"])
        q, k = size(swing.capital_now(), a)
        ref = night_ref(data_dir, day, None, fetch=lambda: None)[0]
        L, st = levels(ref, a), settle_day(day)
        how = f"08:45 開盤在 {f0(L['up'])} 以上或 {f0(L['dn'])} 以下" if ref else f"08:45 開盤和夜盤 05:00 收盤差超過 {f0(L['thr'])} 點"
        if q:
            c["warned"] = swing.send("台指｜跳空單今天要自己看", "\\n".join(
                [f"行情抓不到，沒辦法自動判斷。{how}，而且 10:00 還在開盤價同一側，才順著跳空方向做；10:20 以後不要追"]
                + (["今天結算：看今天到期的那個月，不要看下個月"] if st else [])
                + [f"微台 {q} 口。停損 {f0(k * a)} 點（{k:g} ATR）、停利 {f0(L['tp'])} 點，一張成交就取消另一張",
                   f"{'13:29' if st else '13:44'} 前平倉，不留倉"]), 4)[0]
    return done("nodata", err)


'''+s[j:]
a='''    if c.get("date") != day or c.get("status") != "signal":
        print("今天沒有要平倉的跳空單"'''
assert s.count(a)==1
s=s.replace(a,'''    if c.get("date") == day and c.get("status") == "nodata" and c.get("warned"):      # 早上請使用者自己看的那天：也提醒平倉
        st = settle_day(day)
        if not dry and not c.get("exitAt") and (13, 20 if st else 30) <= (t.hour, t.minute) and swing.send(
                f"台指｜跳空單 {'13:29' if st else '13:44'} 前平倉", "今天早上是請你自己看的：有做的話現在就平倉，停損、停利單記得取消。沒做就不用管", 4)[0]:
            c["exitAt"] = t.strftime("%H:%M")
            json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return None
'''+a)
open('tools/gap10.py','w',encoding='utf-8').write(s)
sub('tools/night.py',[
('"stats": gap10.stats(T, START),','"stats": gap10.stats(T, START), "statsS": gap10.stats(T, START, "rS"),'),
('''    if ((sig.get("night") or {}).get("stats") or {}).get("stop"):
        return done("paused", f"累計損益從高點回落超過 {STOP_DD:g} ATR，已停用")
    import signals
    capital = 400000 if dry else swing.capital_now()      # 試跑會把內容印在公開的 Actions 紀錄：用預設金額，不用真的資金
''','''    import signals
    capital = 400000 if dry else swing.capital_now()      # 試跑會把內容印在公開的 Actions 紀錄：用預設金額，不用真的資金
    if gap10.mine(sig.get("night"), capital, tx.get("atr")).get("stop"):
        return done("paused", f"累計損益從高點回落超過 {STOP_DD:g} ATR，已停用")
'''),
('''    c = {"date": day, "status": "", "dir": 0, "why": "", "open": o, "t": t}
''','''    c = {"date": day, "status": "", "dir": 0, "why": "", "open": o, "t": t}
    if old.get("date") == day and old.get("warned"):
        c["warned"] = True                      # 「自己看」已經推過，同一晚不再推
'''),
('''         "明天 08:45 開盤平倉，不留到日盤：睡前先掛好預約單，08:35 左右會再提醒",
''','''         "明天 08:45 開盤平倉，不留到日盤：睡前先掛好預約單，08:35 左右會再提醒",
         "夜裡停損先成交的話，08:45 那張預約單一定要取消，不然開盤會變成反方向的新部位",
'''),
('''碰到停損 {f0(px)}（{(px - e) * d:+,.0f} 點）\\n照規則已經出場；還沒出的話 08:45 一開盤就平倉"''','''碰到停損 {f0(px)}（{(px - e) * d:+,.0f} 點）\\n照規則已經出場：08:45 的平倉預約單現在就取消，不然會變成反方向的新部位\\n停損沒成交、部位還在的話，08:45 一開盤就平倉"'''),
])
s=open('tools/night.py',encoding='utf-8').read(); i=s.index('def blind(done, clock, c, a, t, err, dry)'); j=s.index('def last_night(data_dir, day)')
s=s[:i]+'''def blind(done, clock, c, a, t, err, dry):
    """空手的晚上抓不到行情：第二次（33 分那輪）還是不行就推一則，請使用者自己看。一晚只推一次；資金不夠 1 口就不推。"""
    if t + timedelta(minutes=2) <= clock() < t + timedelta(minutes=LATE_M) and not dry and not c.get("warned"):
        q, k = gap10.size(swing.capital_now(), a)
        if q:
            c["warned"] = swing.send("台指｜今晚的夜盤單要自己看", "\\n".join(
                [f"行情抓不到，沒辦法自動判斷。{c['t']} 的台指離 {c['open']} 那一刻超過 {f0(MOVE_K * a)} 點，才順著那個方向做；{plus(c['t'], LATE_M)} 以後不要追",
                 f"微台 {q} 口，停損 {f0(k * a)} 點（{k:g} ATR）；明天 08:45 開盤平倉。停損先成交的話，08:45 的預約單要取消"]), 4)[0]
    return done("nodata", err)


'''+s[j:]
open('tools/night.py','w',encoding='utf-8').write(s)
