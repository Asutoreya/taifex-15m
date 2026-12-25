"""同時有多單和空單、同一開盤多件事的情況，在歷史（含 81 組鄰近）裡有幾次。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import collections
def ov(R_):
    out=[]
    for r in R_['runs']:
        for t in R_['txL'][1]:
            if r['entryDate']<=t['entryDate']<(r['exitDate'] or '9999'): out.append(('放空還沒回補就進多單',r['entryDate'],r['exitDate'],r['why'][:8],t['entryDate'],t['entryWhy'][:14]))
            if r['exitDate']==t['entryDate']: out.append(('同一開盤回補＋進多單',r['entryDate'],r['exitDate'],r['why'][:8],t['entryDate'],t['entryWhy'][:14]))
    for t in R_['txS'][1]:
        for x in R_['txL'][1]:
            if t['entryDate']<=x['entryDate']<t['exitDate']: out.append(('散戶空單中進多單',t['entryDate'],t['exitDate'],'',x['entryDate'],''))
            if t['exitDate']==x['entryDate']: out.append(('散戶空單回補同一開盤進多單',t['entryDate'],t['exitDate'],'',x['entryDate'],''))
    return out
for seg in('new','old'):
    R_,tx,st0=bt(seg); print(seg); [print('  ',x) for x in ov(R_)]
c=collections.Counter()
for p in NB[::4]:
    z_,o_=zz(p); R_,tx,st0=bt('new',z_,o_); c.update(x[0] for x in ov(R_))
print('鄰近 21 組合計',c)
