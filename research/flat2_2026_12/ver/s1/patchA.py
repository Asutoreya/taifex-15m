"""在私人副本（ver/fix）試修 A：最後一根日K每次都從『處理它之前的狀態』重算，資料晚到或官方價校正都會補上。"""
p='/tmp/claude-0/s/639170154110/scratchpad/ver/fix/tools/swing.py'; t=open(p,encoding='utf-8').read()
new='''def step_last(state, bars, *a, **k):
    """step() 的外層：最後一根日K每次都從「處理它之前的狀態」（state["base"]）重算。
    外資資料比 K 線晚到、官方開高低收晚一點才校正時，才不會因為 lastBar 已經往前走而漏掉那天的訊號。"""
    keep = ("lastBar", "pos", "pending", "trades")
    b, last = state.get("base"), bars[-1]["d"]
    if b and b["for"] == last and state.get("lastBar") == last:
        for x in keep:
            state[x] = copy.deepcopy(b[x])
    if state.get("lastBar") == last:
        return []
    ev = step(state, bars[:-1], *a, **k) if len(bars) > 1 else []
    state["base"] = {"for": last, **{x: copy.deepcopy(state.get(x) if x != "trades" else state.get(x, [])) for x in keep}}
    return ev + step(state, bars, *a, **k)


def add_ma60('''
assert t.count('\ndef add_ma60(')==1; t=t.replace('def add_ma60(',new,1)
o1='    ev = step(state, bars, zm, ozmap, filt, lev, risk, tier_of=lambda d: entry_tier(d, False, cut))\n    step(sm, bars, zm, ozmap, filt, lev, risk, tier_of=lambda d: entry_tier(d, True, cut))'
assert o1 in t; t=t.replace(o1,o1.replace('ev = step(','ev = step_last(').replace('\n    step(sm','\n    step_last(sm')); open(p,'w',encoding='utf-8').write(t); print('ok')
