"""主規則（看 5 天）完全空手的日子，其他天數／門檻的外資訊號如果還有部位，賺不賺？兩段都看，並用「錯開日期的假訊號」對照。"""
import sys,os
RB='/tmp/claude-0/s/639170154110/scratchpad/rb/'; os.environ['OLDF']='/tmp/claude-0/s/639170154110/scratchpad/w/oldf'
sys.path.insert(0,RB+'research/swing_2026_12/health')
from common import *
import pandas as pd, pickle, time
P_='/tmp/claude-0/s/639170154110/scratchpad/w/'; st=pd.read_csv(P_+'pack/state.csv').set_index('date'); FL={s:set(st.index[(st.seg==s)&(st.state=='flat')&(st.busy==0)]) for s in('old','new')}; DSN=sorted(d for d in ZT if d>=S0); 
def one(a):
    p,shift=a; z,o=zz(p); out={}
    if shift: ds=sorted(z); z=shiftz(z,ds,shift); o=shiftz(o,sorted(o),shift)
    for seg in('old','new'):
        R_,tx,st0=bt(seg,z if seg=='new' else {d:v for d,v in z.items()},o if seg=='new' else {}); A=account(R_,tx,cap=4e9,mult=10.,start=st0); D_=[x[0] for x in A]; r=daily(A)
        op=lambda t:[dict(t,exitDate='9999')] if t else []; T=R_['txL'][1]+op(R_['txL'][0])+R_['txS'][1]+op(R_['txS'][0])+[dict(q,exitDate=q['exitDate'] or '9999') for q in R_['runs']]
        out[seg]=[(d,x,int(any(t['entryDate']<=d<=t['exitDate'] for t in T))) for d,x in zip(D_,r) if d in FL[seg]]
    return p,shift,out
if __name__=='__main__':
    t=time.time(); G=[(l,60,a,-a) for l in (3,4,6,7,8,10) for a in (1.25,1.5,1.75)]+[(5,60,1.25,-1.25),(5,60,1.,-1.5),(5,40,1.5,-1.5),(5,90,1.5,-1.5)]
    J=[(g,0) for g in G]+[((l,60,1.5,-1.5),k) for l in (4,6) for k in (131,277,419,563,701,853,997,1151,1291,1427)]
    with Pool(4) as p: R=p.map(one,J,chunksize=1)
    pickle.dump(R,open(P_+'nbflat.pkl','wb')); print(len(J),'組',round(time.time()-t),'秒')
