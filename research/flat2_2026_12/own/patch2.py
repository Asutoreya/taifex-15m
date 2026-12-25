def sub(p, pairs):
    s=open(p,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1,(p,s.count(a),a[:90]); s=s.replace(a,b)
    open(p,'w',encoding='utf-8').write(s)
s=open('tools/signals.py',encoding='utf-8').read()
i=s.index('    gs = ((out.get("gap10") or {}).get("stats") or {})\n    if gs.get("stop") and st.get("gap10") != "stop":'); j=s.index('    ps = out.get("postShort")\n    v8 = out.get("lev8")')
s=s[:i]+'''    # 跳空單、夜盤單碰到停用線：推一次，之後 gap10.py、night.py 不再推進場。0.75 和 0.5 ATR 兩個版本各記各的，只推自己帳戶在做的那個
    for key, name in (("gap10", "空手日跳空單"), ("night", "空手時的夜盤單")):
        sec = out.get(key) or {}
        own = gap10.mine(sec, capital, out["tx"].get("atr"))
        for sfx in ("", "S"):
            x, k = sec.get("stats" + sfx) or {}, key + sfx
            if not x.get("stop"):
                st.pop(k, None)
            elif st.get(k) != "stop":
                if x is own:
                    ok, r = swing.send(f"台指｜{name}先停用", f"{x['n']} 筆累計 {x['cum']:+.1f} ATR，最多從高點回落 {-x['maxDD']:.1f} ATR，超過停用線 {-x['line']:.0f} ATR\\n之後不再推這種單，檢查過才會恢復；其他規則照常", 4)
                    out.setdefault("push", {})[key] = r
                    if not ok:
                        continue
                st[k] = "stop"
    rm = roll_msg(out)                              # 明天結算：手上有期貨就提醒換月（以前沒有提醒，2026/12/25 起）
    if rm and st.get("roll") != rm[0]:
        ok, r = swing.send(rm[1], rm[2], 5)
        out.setdefault("push", {})["roll"] = r
        if ok:
            st["roll"] = rm[0]
'''+s[j:]
a='''def notify(out, data_dir):
    """費半與做空的進出場推播（台指做多由 swing.py 推）。"""
'''
assert s.count(a)==1
s=s.replace(a,'''def roll_msg(out):
    """下一個交易日是台指結算日，而且規則手上有（或那天要進場）期貨 → (結算日, 標題, 內文)；不用提醒就回傳 None。
    K 線資料從結算日 08:45 起用下個月的合約、停損價不跟著價差移（回測就是這樣算；停損跟著價差移的結果一樣，都是 108.5%）。"""
    d = mktdays.next_day(out["tx"]["date"])
    if not gap10.settle_day(d):
        return None
    act = lambda x: (x.get("pending") or {}).get("action")
    L, H = out["systems"]["txLong"], out["systems"]["txShort"]
    ps, tw = out.get("postShort") or {}, (out.get("sleeves") or {}).get("tw") or {}
    have = [n for n, ok in (("台指多單", L.get("pos") and act(L) != "exit"), ("外資轉空後的空單", ps.get("status") == "hold"),
                            ("台指空單", H.get("pos") and act(H) != "exit"), ("小型 0050 期貨", tw.get("held") and tw.get("want"))) if ok]
    new = act(L) == "enter" or act(H) == "enter" or ps.get("status") == "pending" or (tw.get("want") and not tw.get("held"))
    if not have and not new:
        return None
    m1, m2 = int(d[5:7]), int(d[5:7]) % 12 + 1
    lines = []
    if have:
        lines += ["規則手上有：" + "、".join(have), f"明天 08:45 開盤把 {m1} 月的平掉、同時做同方向的 {m2} 月，口數一樣；不換的話 13:30 會自動結清，部位就沒了",
                  f"停損單也重掛在 {m2} 月，價位照推播的數字，不用加減兩個月的價差"]
    if new:
        lines.append(f"明天開盤要新進場的單，直接做 {m2} 月")
    return d, f"台指｜明天結算：08:45 換到 {m2} 月" if have else f"台指｜明天結算：新進場的單做 {m2} 月", "\\n".join(lines)


'''+a)
open('tools/signals.py','w',encoding='utf-8').write(s)
sub('tools/swing.py',[
('''def flat_line(sig):
    """空手那天的推播多一行''','''def no_data(out, now):
    """晚上 21:00 那次更新，今天的日K或外資資料還沒到 → (標題, 內文)，不然使用者會以為是「今天沒訊號」。資料齊了、還沒到晚上、休市就回傳 None。"""
    day = now.strftime("%Y-%m-%d")
    miss = [n for n, d in (("日K", out["date"]), ("外資未平倉", out["foreignDate"])) if d != day]
    if not miss or not mktdays.is_open(day) or now.hour * 60 + now.minute < 20 * 60 + 50:
        return None
    return ("日線波段｜今天的資料還沒到齊", f"到 {now:%H:%M} 還沒有今天的{'、'.join(miss)}，明天要不要進出場還不知道\\n"
            "清晨 05:20～06:00 會再抓，有訊號會補推；手上有單的話停損照掛（今天是颱風假就不用管）")


def flat_line(sig, capital=PUB_CAP):
    """空手那天的推播多一行'''),
('''    n, g = (sig.get("night") or {}).get("next") or {}, (sig.get("gap10") or {}).get("next") or {}
''','''    import gap10
    n, g, atr = (sig.get("night") or {}).get("next") or {}, (sig.get("gap10") or {}).get("next") or {}, (sig.get("tx") or {}).get("atr")
'''),
('if n and not n.get("kind") and not ((sig["night"].get("stats") or {}).get("stop")):','if n and not n.get("kind") and not gap10.mine(sig["night"], capital, atr).get("stop"):'),
('if g and not g.get("busy") and not ((sig["gap10"].get("stats") or {}).get("stop")):','if g and not g.get("busy") and not gap10.mine(sig["gap10"], capital, atr).get("stop"):'),
('''== o["date"] and flat_line(sig):
            o["message"] += "\\n" + flat_line(sig)
''','''== o["date"] and flat_line(sig, cap):
            o["message"] += "\\n" + flat_line(sig, cap)
'''),
('''        lines.append(f"⚠ 外資資料日期 {fdate} 和今天日K {b['d']} 不同，訊號可能還沒更新")
''','''        lines.append(f"⚠ 外資資料日期 {fdate} 和今天日K {b['d']} 不同，訊號可能還沒更新")
    elif oj and oj.get("date") != fdate and not (pend and pend["action"] in ("enter", "exit")):
        lines.append("外資選擇權今天的資料還沒到：到了會再算一次，結果不同會再推")
'''),
('''        if ok:
            state["sentKey"] = key
    json.dump(pub''','''        if ok:
            state["sentKey"] = key
    now = now or datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None)
    for k, msg in (("lateKey", no_data(out, now)), ("diffKey", mismatch(state, sig, out["date"], out["foreignDate"]))):
        if msg and state.get(k) != out["date"]:
            t, m = msg if isinstance(msg, tuple) else ("日線波段｜程式對不起來，請看一下", msg)
            if send(t, m, 5 if k == "diffKey" else 4)[0]:
                state[k] = out["date"]
    json.dump(pub'''),
('def run(data_dir):\n','def run(data_dir, now=None):\n'),
])
sub('.github/workflows/update.yml',[('''      - uses: actions/checkout@v4
''','''      - uses: actions/checkout@v4
        with:
          ref: main      # 排隊的那一輪要拿最新的：不然會用觸發當時的舊狀態，可能重複推播、存不回去（2026/12/25）
''')])
