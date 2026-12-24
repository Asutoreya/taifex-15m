"""規則出場那天的細節：開盤就出（當天日盤算空手），還是盤中碰停損才出（那天日盤不算空手，收盤後的夜盤才算）。"""
import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','health'))
from common import *
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'      # common 裡也有 W，要放在後面
import json, collections
S_=json.load(open(W+'state.json')); intr=[]; why=collections.Counter()
for seg in ('old','new'):
    R_,tx,st0=bt(seg); by={b['d']:b for b in tx}
    if seg=='old': print('欄位',list(R_['txL'][1][0]), list(R_['runs'][0]) if R_['runs'] else None, list(R_['txS'][1][0]) if R_['txS'][1] else None)
    for nm,T in (('long',R_['txL'][1]),('post',R_['runs']),('short',R_['txS'][1])):
        for t in T:
            x=t.get('exitDate')
            if not x or x<st0 or x not in by: continue
            px=t.get('exit') or t.get('exitPrice') or t.get('px'); op=by[x]['o']; at_open=px is not None and abs(px/op-1)<1e-6; why[(nm,t.get('why'),'開盤出' if at_open else '盤中出')]+=1
            if not at_open: intr.append((x,nm,t.get('why'),t.get('night')))
for k,v in sorted(why.items(),key=str): print(k,v)
json.dump(intr,open(W+'intraday_exit.json','w'),ensure_ascii=False); print(len(intr),'天是盤中出場；其中狀態原本標成空手的',sum(S_.get(x[0],['?'])[0] in('flat','0050') for x in intr)); print(intr[:5])
