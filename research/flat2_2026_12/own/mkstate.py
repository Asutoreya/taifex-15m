"""規則每天的狀態＋規則帳戶報酬（理想部位）→ pack/state.csv。old＝2015/6/15～2018/8/8（只有外資期貨 z），new＝2018/8/9～2026/12/24。"""
import sys,os,json,collections
RB='/tmp/claude-0/s/639170154110/scratchpad/rb/'
os.environ['OLDF']='/tmp/claude-0/s/639170154110/scratchpad/w/oldf'
sys.path.insert(0,RB+'research/swing_2026_12/health')
from common import *
import pandas as pd
OUT='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'; os.makedirs(OUT,exist_ok=True)
E1='2026-12-24'; rows=[]
def go(seg,small):
    if seg=='new': R_,tx,_=rules(start=S0,end=E1,small=small); st0=S0
    else: R_,tx,_=rules(start=O0,end=O1,ZT=ZTL,ZO={},D1=DAYL,small=small); st0=O0
    A=account(R_,tx,cap=4e9,mult=10.,start=st0); return R_,tx,st0,A
for seg in('old','new'):
    R_,tx,st0,A=go(seg,False); R2,_,_,A2=go(seg,True)
    op=lambda t:[dict(t,exitDate='9999')] if t else []
    L_=R_['txL'][1]+op(R_['txL'][0]); P_=[dict(r,exitDate=r['exitDate'] or '9999') for r in R_['runs']]; H_=R_['txS'][1]+op(R_['txS'][0])
    S.LIVE_START=st0; sysm=R_['longs']+[(R_['txS'][0],R_['txS'][1])]; path=dict(S.sleeve_path(ES,sysm,tx))
    r=daily(A); r2=daily(A2); D_=[a[0] for a in A]; print(seg,len(D_),D_[0],D_[-1],'年化 %.1f%% 回檔 %.1f%% ; 1.5倍 年化 %.1f%% 回檔 %.1f%%'%((np.prod(1+r)**(252/len(r))-1)*100,mdd(r),(np.prod(1+r2)**(252/len(r2))-1)*100,mdd(r2)))
    zt=ZT if seg=='new' else ZTL
    for k,(d,a) in enumerate(zip(D_,A)):
        on=lambda T:any(t['entryDate']<=d<t['exitDate'] for t in T)
        s='long' if on(L_) else 'post' if on(P_) else 'short' if on(H_) else '0050' if path.get(d,0)>0 else 'flat'
        rows.append((d,seg,s,round(path.get(d,0.),4),int(bool(S.busy_open(d,sysm))),r[k],r2[k],zt.get(d),ZO.get(d),ZU.get(d)))
    if seg=='new': json.dump({k:[{kk:vv for kk,vv in t.items() if not isinstance(vv,(set,))} for t in R_[k][1]] for k in('txL','txS','soxL')}|{'runs':R_['runs']},open(OUT+'trades_new.json','w'),default=str,ensure_ascii=False,indent=0)
    else: json.dump({k:R_[k][1] for k in('txL','txS','soxL')}|{'runs':R_['runs']},open(OUT+'trades_old.json','w'),default=str,ensure_ascii=False,indent=0)
df=pd.DataFrame(rows,columns=['date','seg','state','w0050','busy','rule','rule_small','z_fut','z_opt','z_retail']); df.to_csv(OUT+'state.csv',index=False)
print(df.groupby(['seg','state']).size()); f=df[(df.state=='flat')&(df.busy==0)]; print('完全空手（busy=0）',len(f),len(df))
