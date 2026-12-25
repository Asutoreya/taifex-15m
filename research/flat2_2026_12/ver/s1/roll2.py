"""忘了轉倉：多單在第一次碰到的結算日 13:30 被現金結算、之後空手到下一筆進場 → 帳戶差多少。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import copy
for seg in('new','old'):
    R_,tx,st0=bt(seg); print('==',seg); pr('照規則（有轉倉）',A2(R_,tx,st0,roll=True)); sd=sorted(ROLL); C={b['d']:b['c'] for b in tx}
    Q=dict(R_); L=[]; n=0
    for t in R_['txL'][1]:
        k=next((d for d in sd if t['entryDate']<d<=t['exitDate']),None); t=dict(t)
        if k and k<t['exitDate']: t.update(exitDate=k,exit=C[k]-ROLL[k],why='碰到停損（忘了轉倉）',adds=[a for a in t.get('adds',[]) if a['date']<k]); n+=1
        L.append(t)
    Q['txL']=(R_['txL'][0],L); pr(f'忘了轉倉（{n} 筆提早沒了）',A2(Q,tx,st0,roll=True))
