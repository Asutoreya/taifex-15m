"""線上（tools/gap10.py、signals.busy_open）怎麼認定「規則有沒有台指部位」：停損出場那天一律算有部位（開盤就停損也算）。存 busy_live.json。"""
import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','health'))
from common import *
import json
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'      # common 裡也有 W，要放在後面
out={}
for seg in ('old','new'):
    R_,tx,st0=bt(seg); sy=R_['longs']+[(R_['txS'][0],R_['txS'][1])]
    for b in tx:
        if b['d']>=st0: out[b['d']]=bool(S.busy_open(b['d'],sy))
json.dump(out,open(W+'busy_live.json','w')); print(len(out),'天，有部位',sum(out.values()))
