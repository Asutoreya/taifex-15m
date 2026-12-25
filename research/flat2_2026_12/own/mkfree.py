"""每個交易日 D：前一晚（D-1 晚上→D 早上）規則是不是完全空手（signals.night_free）→ pack/free.csv"""
import sys,os
RB='/tmp/claude-0/s/639170154110/scratchpad/rb/'; os.environ['OLDF']='/tmp/claude-0/s/639170154110/scratchpad/w/oldf'
sys.path.insert(0,RB+'research/swing_2026_12/health')
from common import *
import pandas as pd, datetime as dt
OUT='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'; rows=[]
for seg in('old','new'):
    if seg=='new': R_,tx,_=rules(start=S0,end='2026-12-24'); st0=S0
    else: R_,tx,_=rules(start=O0,end=O1,ZT=ZTL,ZO={},D1=DAYL); st0=O0
    S.LIVE_START=st0; sysm=R_['longs']+[(R_['txS'][0],R_['txS'][1])]; path=dict(S.sleeve_path(ES,sysm,tx)); D_=[b['d'] for b in tx]
    for e,d in zip(D_,D_[1:]):
        if d<st0: continue
        nc=(dt.date.fromisoformat(d)-dt.date.fromisoformat(e)).days==1; us=e in SPX
        rows.append((d,e,int(S.night_free(e,d,sysm,path)),int(nc),int(us)))
pd.DataFrame(rows,columns=['date','eve','nfree','nextcal','usopen']).to_csv(OUT+'free.csv',index=False); print(len(rows),sum(r[2] for r in rows),sum(r[2] and r[3] and r[4] for r in rows))
