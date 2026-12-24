"""用真的回測（整數口、正2 補零頭、0050、放空）加上每月 +2 萬，看「資金越小倍數越大」在真實走勢和小帳戶上差多少。
口數照今天的指數級距；從 2018/10 起每季開始一次，各跑 3 年。倍數在進場那天照當時淨值決定，抱到出場不換。上限跟著放大（×1.5 → 多單最多 4.5 倍）。"""
import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','regime'))
from base import *
import live_backtest as LB, pickle
CA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','_cache',''); PX=TX[-1]['c']; EST='2018-08-09'; CAPK=float(os.environ.get('CAPK','0')); MX=lambda k: min(3.*k,CAPK) if CAPK and k>1 else 3.*k      # CAPK=3.75：放大時總槓桿最多 3.75 倍
def rk(k,z=None,o=None):
    setk(k); swing.MAX_LEV=MX(k); R_,tx,_=LB.rules(start=EST,end=S1,ZT=ZT if z is None else z,ZO=ZO if o is None else o); setk(1.); return R_,tx
def acct(RK,tx,cap,mult,start,H,pol,add=2e4,cost=2.,min_etf=1e4):
    """pol(淨值)→k。回傳 每天淨值、累計投入、每天操作報酬。"""
    d_=[b['d'] for b in tx]; s=bisect.bisect_left(d_,start); en={}; sh_={}
    for k,R_ in RK.items():
        L_=R_['txL'][1]+([dict(R_['txL'][0],exitDate=None,exit=None,why='',full=R_['txL'][0]['lev'],lev=swing.size_lev(R_['txL'][0]['lev'],R_['txL'][0]['size']))] if R_['txL'][0] else [])
        en[k]={t['entryDate']:t for t in L_}; sh_[k]={r['entryDate']:r for r in R_['runs']}
    S.LIVE_START=EST; path=dict(S.sleeve_path(ES,RK[1.]['longs'],tx)); eq=cap; put=cap; q=e2=hw=sq=sx_=0.; cur=sh=None; pc=None; K=1.; E=[];P=[];r=[]; mo=start[:7]
    def buy(Lt,px):
        n_=np.floor(eq*Lt/(px*mult)+1e-9); x=(eq*Lt-n_*px*mult)/2; x=min(x,max(0.,.9*eq-n_*px*mult*.1)); return n_,(x if x>=min_etf else 0.)
    for i in range(s,min(len(tx),s+H)):
        b=tx[i]; d=b['d']; o=b['o']; p=tx[i-1]; z2=LB.E2.get(d); y2=LB.E2.get(p['d'])
        if d[:7]!=mo: eq+=add; put+=add; mo=d[:7]
        e0_=eq; eq+=q*mult*(o-p['c'])
        if e2: g=z2[0]/y2[3] if z2 and y2 and z2[0] else 1+2*(o/p['c']-1); eq+=e2*(g-1); e2*=g
        if sh:
            if sq: eq-=sq*mult*(o-p['c'])
            else: eq-=sx_*(o/p['c']-1); sx_*=1-(o/p['c']-1)
        if cur and cur['exitDate']==d and '停損' not in cur['why']: eq-=q*cost*mult+e2*.0015; q=e2=0.; cur=None
        if sh and sh['exitDate']==d and '停損' not in (sh['why'] or ''): eq-=sq*cost*mult if sq else sx_*.0015; sh=None; sq=sx_=0.
        w=path.get(d,0.); e=LB.e0.get(d)
        if hw:
            oo=(e[0] or e[3]) if e else pc; eq*=1+hw*(oo/pc-1); pc=oo
            if w!=hw: eq-=eq*abs(w-hw)*.001; hw=w
        elif w and e: hw=w; pc=e[0] or e[3]; eq-=eq*w*.001
        if not cur and d in en[1.]: K=pol(eq); cur=en[K][d]; q,e2=buy(cur['lev'],o); eq-=q*cost*mult+e2*.0005
        elif cur:
            for a in cur.get('adds',[]):
                if a['date']==d:
                    full=cur['lev']/cur['size']; n2,m2=buy(full*(1. if cur.get('top') and cur['top']['date']<=d else cur['size']),o); eq-=abs(n2-q)*cost*mult+abs(m2-e2)*(.0005 if m2>e2 else .0015); q,e2=n2,m2
        if d in sh_[1.] and not sh:
            sh=sh_[1.][d]; at=p['atr']; k=pol(eq); sq=np.floor(eq*min(min(2.5*k,.15*k/(2*at/o))*1.25,CAPK if CAPK and k>1 else 9)/(o*mult)+1e-9)
            if sq==0: sx_=eq; eq-=eq*.0005
            else: eq-=sq*cost*mult
        px=b['c']
        if cur and cur['exitDate']==d: x=cur['exit']; eq+=q*mult*(x-o)+e2*2*(x/o-1); eq-=q*cost*mult+e2*.0015; q=e2=0.; cur=None
        elif cur:
            eq+=q*mult*(px-o)
            if e2: g=z2[3]/z2[0] if z2 and z2[0] else 1+2*(px/o-1); eq+=e2*(g-1); e2*=g
        if sh and sh['exitDate']==d and '停損' in (sh['why'] or ''): x=sh['exit']; eq-=sq*mult*(x-o) if sq else sx_*(x/o-1); eq-=sq*cost*mult if sq else sx_*.0015; sh=None; sq=sx_=0.
        elif sh:
            if sq: eq-=sq*mult*(px-o)
            else: eq-=sx_*(px/o-1); sx_*=1-(px/o-1)
        if hw and e: eq*=1+hw*(e[3]/pc-1); pc=e[3]
        E.append(eq); P.append(put); r.append(eq/e0_-1)
    return np.array(E),np.array(P),np.array(r)
PL={'照規則':lambda w:1.,'<100萬 ×1.25':lambda w:1.25 if w<1e6 else 1.,'<100萬 ×1.5':lambda w:1.5 if w<1e6 else 1.,'<100萬 ×2':lambda w:2. if w<1e6 else 1.,'<100 ×1.5、<300 ×1.25':lambda w:1.5 if w<1e6 else 1.25 if w<3e6 else 1.,'一直 ×1.5':lambda w:1.5}
ST=[f'{y}-{m}-01' for y in range(2018,2024) for m in ('01','04','07','10') if '2018-09'<f'{y}-{m}']
def one(p):
    RK={}
    for k in (1.,1.25,1.5,2.):
        z,o=(ZT,ZO) if p is None else zz(p); RK[k],tx=rk(k,z,o)
    out={}
    for cap in (2e5,3e5,5e5,1e6,2e6):
        for s0 in ST:
            px=next(b['c'] for b in tx if b['d']>=s0)
            for nm,f in PL.items():
                E,Pt,r=acct(RK,tx,cap,10*PX/px,s0,756,f); v=np.cumprod(1+r); pl=E-Pt; out[(cap,s0,nm)]=(E[-1],Pt[-1],(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min(),(pl-np.maximum.accumulate(np.r_[0.,pl])[1:])[:252].min(),E[251]/Pt[251]-1)
    return p,out
if __name__=='__main__':
    J=[None]+[NB[i] for i in range(0,81,5)]
    with Pool(1 if os.environ.get('ONE') else 2) as P: res=P.map(one,J,chunksize=1)
    pickle.dump(res,open(CA+'_c9.pkl','wb')) if 'pickle' in globals() else None
    for lab,R0 in (('現行參數',[r for p,r in res if p is None]),('17 組鄰近參數',[r for p,r in res if p is not None])):
        print('\n==',lab,'（從 %d 個不同的季初開始，各 3 年）'%len(ST))
        for cap in (2e5,3e5,5e5,1e6,2e6):
            for nm in PL:
                a=np.array([r[(cap,s,nm)] for r in R0 for s in ST]); print('  起始%4d萬 %-20s 3年後 最差一成%5.0f 中位%5.0f 萬（投入 %.0f）｜操作回檔 中位%6.1f%% 最差一成%6.1f%% ｜第 1 年帳面最多賠掉 中位%5.1f 最差一成%6.1f 萬 ｜第 1 年底少於投入 %3.0f%%'%(cap/1e4,nm,np.percentile(a[:,0],10)/1e4,np.median(a[:,0])/1e4,a[0,1]/1e4,np.median(a[:,2])*100,np.percentile(a[:,2],10)*100,np.median(a[:,3])/1e4,np.percentile(a[:,3],10)/1e4,(a[:,4]<0).mean()*100))
