"""參數只用美股三個指數 2005～2020（台股在季線下的日子）挑，再拿去看台指夜盤 2017～2026（規則完全空手的日子）。"""
import numpy as np,pandas as pd,numba as nb,itertools
from fxpanel import SP,OUT
from masks import tw_ma,load_state,on
from noise2 import tx_panel,states
t,up=tw_ma(60)
@nb.njit(cache=True)
def sim(P,ref,atr,ok,m0,th,sl,tp,lastk,cost):
    """第 m0 分鐘收盤看離開盤多遠（ATR），超過 th 就順勢；停損 sl、停利 tp（ATR，0＝沒有），lastk 出。回傳每天報酬、每筆 ATR。"""
    D=P.shape[0]; r=np.zeros(D); x=np.full(D,np.nan)
    for d in range(D):
        if not ok[d]: continue
        p=P[d,m0-1]
        if np.isnan(p): continue
        z=(p-ref[d])/atr[d]
        if abs(z)<=th: continue
        s=1. if z>0 else -1.; e=p; q=p
        for k in range(m0,lastk+1):
            c=P[d,k]
            if np.isnan(c): continue
            q=c
            if sl>0 and (c-e)*s<=-sl*atr[d]: break
            if tp>0 and (c-e)*s>=tp*atr[d]: break
        r[d]=s*(q/e-1)-cost; x[d]=r[d]/(atr[d]/e)
    return r,x
sh=lambda z:z.mean()/(z.std()+1e-12)*252**.5
Z={}
for k in SP:
    z=np.load(OUT+k+'.npz'); dt=pd.to_datetime(z['dates']); P,ref,prev,atr,u=z['P'],z['ref'],z['prev'],z['atr'],z['up']; ok=np.isfinite(ref)&np.isfinite(atr)&np.isfinite(u); tu=on(dt,up.astype(float)).values; Z[k]=(P,ref,atr,ok,ok&(tu==0),ok&(tu==1),ok&(u==0),ok&(u==1))
P,Vw,ref,prev,atr,atrp,ok,LF,FL,Y=tx_panel('us'); M=states(Y); TX=(P,ref,atr,ok)
if __name__=='__main__':
    rows=[]
    for m0,th,sl in itertools.product((15,30,45,60,90,120),(0.,.1,.15,.2,.25,.3,.4),(0.,.35,.5,.75,1.)):
        R=[m0,th,sl]
        for k in('SPX500_USD','NAS100_USD','US2000_USD','JP225_USD','AU200_AUD'):
            q=Z[k]; r,x=sim(q[0],q[1],q[2],q[3],m0,th,sl,0.,q[0].shape[1]-3,.00015); R+=[sh(r[q[4]]),sh(r[q[6]]),sh(r[q[5]])]
        r,x=sim(*TX,m0,th,sl,0.,386,.00025)
        for c in('空手','空手_15to18','空手_18to22','空手_22to26','抱0050','有部位','季線下全部','季線上全部'): m=M[c]&ok; R.append(sh(r[m]))
        m=M['空手']&ok; R+=[np.nanmean(x[m]),np.isfinite(x[m]).sum()]; rows.append(R)
    c=['分','門檻','停損']+[f'{a}{b}' for a in('標普','那指','羅素','日經','澳洲') for b in('_台下','_自下','_台上')]+['TX空手','TX15-18','TX18-22','TX22-26','TX0050','TX有部位','TX季線下','TX季線上','TX每筆','TX筆數']
    d=pd.DataFrame(rows,columns=c); d['美三_台下']=d[['標普_台下','那指_台下','羅素_台下']].mean(axis=1); d['美三_自下']=d[['標普_自下','那指_自下','羅素_自下']].mean(axis=1); d['美三_台上']=d[['標普_台上','那指_台上','羅素_台上']].mean(axis=1); d.to_pickle('us_grid.pkl')
    pd.set_option('display.width',250); pd.set_option('display.unicode.east_asian_width',True)
    print('相關（210 組參數）：美三_台下 vs TX空手',d[['美三_台下','美三_自下','TX空手','TX季線下']].corr('spearman').round(2).to_string())
    print('各段長 中位'); print(d.groupby('分')[['美三_台下','美三_自下','美三_台上','日經_台下','澳洲_台下','TX空手','TX季線下','TX季線上','TX15-18','TX18-22','TX22-26']].median().round(2).to_string())
    print('各門檻 中位'); print(d.groupby('門檻')[['美三_台下','美三_自下','美三_台上','TX空手','TX季線下','TX季線上','TX每筆','TX筆數']].median().round(3).to_string())
    print('各停損 中位'); print(d.groupby('停損')[['美三_台下','美三_自下','美三_台上','TX空手','TX季線下','TX季線上','TX每筆']].median().round(3).to_string())
    print('照美股挑的前 12 組'); print(d.sort_values('美三_台下',ascending=False).head(12)[['分','門檻','停損','美三_台下','美三_自下','美三_台上','TX空手','TX15-18','TX18-22','TX22-26','TX季線下','TX季線上','TX每筆','TX筆數']].round(2).to_string())
    print('全部 210 組：TX 空手 夏普 分位',np.percentile(d.TX空手,[5,25,50,75,95]).round(2),'正的',(d.TX空手>0).mean(),'｜美三_台下 正的',(d['美三_台下']>0).mean(),'美三_台上 正的',(d['美三_台上']>0).mean())
