"""快速引擎（numba）。規則和 base.run 一致，多了「持倉中調整口數」「回檔煞車」等旋鈕。"""
import numpy as np, numba as nb, json, bisect
from base import D,O,H,L,C,A,MA,E,EM,ZT,ZO,ZU,n,SPX,SOX,usmkt,signals,foreign,opt_foreign
import data
ix={d:i for i,d in enumerate(D)}
S0=bisect.bisect_left(D,'2018-08-09'); S1=bisect.bisect_right(D,'2026-12-15')
RS=np.zeros(n)
for d,v in json.load(open('rolls.json')).items():
    if d in ix and v is not None: RS[ix[d]]=v
# 0050：開盤、收盤（還原）、昨收是否在季線上
eo=np.full(n,np.nan); ec=np.full(n,np.nan); up=np.zeros(n,bool); has=np.zeros(n,bool)
for i,d in enumerate(D):
    e=E.get(d)
    if e: ec[i]=e[3]; eo[i]=e[0] if e[0] else np.nan; has[i]=True; up[i]=d in EM and e[3]>EM[d]
# 訊號陣列：index j＝「第 j 天開盤要執行」
def sig(zin=1.5,zout=-1.5,zo_in=1.5,ZT=ZT,ZO=ZO,ma=MA,opt=True):
    ent=np.zeros(n,bool); ext=np.zeros(n,bool)
    for j in range(1,n):
        y=D[j-1]; zt=ZT.get(y); zo=ZO.get(y)
        ent[j]=(zt is not None and zt>=zin) or (opt and zo is not None and zo>=zo_in and C[j-1]>ma[j-1] )
        ext[j]=zt is not None and zt<=zout
    ent&=~ext
    return ent,ext
_f={}
def ff(d):
    if d not in _f: _f[d]=usmkt.risk_filter(SPX,SOX,d)
    return _f[d]
def ksize(skip=-.05,half=.10,hs=.5):
    k=np.ones(n)
    for j in range(max(1,S0-5),n):
        f=ff(D[j-1])
        if f['spx20'] is not None and f['spx20']<skip: k[j]=0
        elif f['soxGap'] is not None and f['soxGap']<half: k[j]=hs
    return k
ENT,EXT=sig(); K=ksize(); K1=np.ones(n)
P0=dict(cap=400000.,lmax=2.5,risk=.15,cost=2.,costp=0.,etfc=.001,mult=10.,frac=0.,fracc=.0015,
 top=1., mode=0.,band=.2,addR=1.,lock=1.,down=0.,hmax=2.5,hrisk=.15,orisk=9.,
 k0=2.,tr=3.,trg=99.,tr2=3.,sm=1.,sw=1.,ddx=-1.,ddf=.5,roll=0.,rf=0.,tpR=99.,tpf=0.,days=2.,ddh=0.,smax=99.,ks=0.,rs=0.,rsl=1.25,rsr=.075,topR=1.,exe=0.)
KEYS=list(P0)
@nb.njit(cache=True)
def sim(O,H,L,C,A,RS,eo,ec,SWA,SMA,has,ENT,EXT,K,SE,SX,s0,s1,p,trec):
    cap,lmax,risk,cost,costp,etfc,mult,frac,fracc,top,mode,band,addR,lock,down,hmax,hrisk,orisk,k0,tr,trg,tr2,sm,sw,ddx,ddf,roll,rf,tpR,tpf,days,ddh,smax,ks,rs_on,rsl,rsr,topR,exe=p
    m=s1-s0; eqv=np.empty(m); qv=np.zeros(m)
    eq=cap; pk=cap
    q=0.;e=0.;a=0.;st=0.;hi=0.;k=1.;eq0=0.;L0=0.;topped=False;act=0;inpos=False;jin=0;avg=0.;tpdone=False
    sq=0.;sx=0;ins=False;etf=False;pc=0.;swn=0.;isr=False;sst=0.;slo=0.;sa=0.;se=0.
    nt=0; turn=0.
    def_q=0
    for t in range(m):
        j=s0+t
        rs=RS[j] if roll>0 else 0.
        # 隔夜
        eqm=eq
        if inpos:
            eq+=q*mult*(O[j]-C[j-1]-rs)
            if rs!=0.: e+=rs; st+=rs; hi+=rs; eq-=2*q*(cost*mult+costp*O[j]*mult)
        if ins:
            eq-=sq*mult*(O[j]-C[j-1]-rs)
            if rs!=0.: eq-=2*sq*(cost*mult+costp*O[j]*mult); sst+=rs; slo+=rs; se+=rs
        scale=1.
        if ddx>0 and eq<pk*(1-ddx): scale=ddf
        a1=A[j-1]
        uc=cost*mult+costp*O[j]*mult     # 每口單邊成本
        if inpos and EXT[j]:
            eq-=q*uc; turn+=q*mult*O[j]/eq
            trec[nt,0]=jin;trec[nt,1]=j;trec[nt,2]=(O[j]-e)/(2*a);trec[nt,3]=k;trec[nt,4]=1; nt+=1
            inpos=False; q=0.
            if sm>0:
                w=eq*min(lmax,risk/(2*a1/O[j]))*sm*SMA[j]*scale/(O[j]*mult)
                w=min(w,eq*smax/(O[j]*mult))
                sq=np.floor(w) if frac==0 else w
                ins=sq>0; sx=j+int(days); isr=False; sst=O[j]+ks*a1 if ks>0 else 1e12; eq-=sq*uc; turn+=sq*mult*O[j]/eq
        elif inpos and act!=0:
            if act==1:      # 補倉（現行：補到進場時算的全倉）
                tgt=np.floor(eq0*L0/(e*mult)) if frac==0 else eq0*L0/(e*mult)
                add=max(0.,tgt-q); topped=True
            else:           # 調整口數（用現在的資金和價格）
                kk=1. if topped else k
                kk*=scale if ddh>0 else 1.
                if mode==1: Lt=L0*kk
                elif mode==2: Lt=min(hmax,hrisk/max((O[j]-st)/O[j],1e-4))*kk
                elif mode==3: Lt=min(hmax,hrisk/(2*a1/O[j]))*kk
                else: Lt=0.
                w=eq*Lt/(O[j]*mult); w=np.floor(w) if frac==0 else w
                add=w-q
                if act==2 and add<0: add=0.
                if act==3 and add>0: add=0.
                if add>0 and orisk<9.:  # 加碼後碰停損最多吐回 orisk
                    mx=eq*orisk/(max(O[j]-st,1.)*mult); mx=np.floor(mx) if frac==0 else mx
                    add=max(0.,min(add,mx-q))
                if act==4:
                    add=-np.floor(q*tpf) if frac==0 else -q*tpf
            q+=add; eq-=abs(add)*uc; turn+=abs(add)*mult*O[j]/eq
        act=0
        if ins and ((not isr and (j>=sx or (ENT[j] and not inpos and j>sx-int(days) and K[j]>0))) or (isr and (SX[j] or ENT[j]))):
            eq-=sq*uc; ins=False; turn+=sq*mult*O[j]/eq; sq=0.
        new=(not inpos) and ENT[j] and (not ins) and K[j]>0 and (exe>0 or not EXT[j])
        if new:
            kk=K[j]; L_=min(lmax,risk/(k0*a1/O[j]))
        if rs_on>0 and SE[j] and not inpos and not ins and not new:
            w=eq*min(rsl,rsr/(2*a1/O[j]))*scale/(O[j]*mult); sq=np.floor(w) if frac==0 else w
            if sq==0 and 2*a1*mult<=.15*eq: sq=1.
            if sq>0:
                ins=True; isr=True; se=O[j]; sa=a1; sst=O[j]+2*a1; slo=O[j]; eq-=sq*uc; turn+=sq*mult*O[j]/eq
        wt=SWA[j-1]*sw if (not inpos and not ins and not new and has[j-1]) else 0.
        want=wt>0
        if etf:
            o_=pc
            if has[j]: o_=eo[j] if not np.isnan(eo[j]) else ec[j]
            eq*=1+swn*(o_/pc-1); pc=o_
            if not want: eq*=1-etfc*swn; etf=False; swn=0.
            elif abs(wt-swn)>.2*swn: eq*=1-etfc*abs(wt-swn); swn=wt
        elif want and has[j] and not np.isnan(eo[j]):
            etf=True; pc=eo[j]; swn=wt; eq*=1-etfc*swn
        if new:
            w=eq*L_*kk*scale/(O[j]*mult); w0=np.floor(w); q=w0 if frac==0 else w
            if q>0 :
                eq0=eq; L0=L_; inpos=True; e=O[j]; a=a1; st=e-k0*a1; hi=e; k=kk; topped=False; jin=j; tpdone=False
                eq-=q*uc; turn+=q*mult*O[j]/eq
                if frac>0: eq-=(w-w0)*mult*O[j]*fracc
        if inpos:
            if L[j]<=st:
                px=min(st,O[j]); eq+=q*mult*(px-O[j]); eq-=q*uc; turn+=q*mult*px/eq
                trec[nt,0]=jin;trec[nt,1]=j;trec[nt,2]=(px-e)/(2*a);trec[nt,3]=k;trec[nt,4]=0; nt+=1
                inpos=False; q=0.
            else:
                eq+=q*mult*(C[j]-O[j]); hi=max(hi,H[j])
                g=(hi-e)/(2*a); trm=tr if g<trg else tr2
                st=max(st,hi-trm*A[j])
                gc=(C[j]-e)/(2*a); nex=j+1<len(EXT) and EXT[j+1]
                if not nex:
                    if top>0 and k<1 and not topped and st>=e and gc>=topR: act=1
                    elif tpR<90 and not tpdone and gc>=tpR: act=4; tpdone=True
                    elif mode>0:
                        kk=1. if topped else k
                        sc=scale if ddh>0 else 1.
                        if mode==1: Lt=L0*kk*sc
                        elif mode==2: Lt=min(hmax,hrisk/max((C[j]-st)/C[j],1e-4))*kk*sc
                        else: Lt=min(hmax,hrisk/(2*A[j]/C[j]))*kk*sc
                        le=q*mult*C[j]/eq
                        if le<Lt*(1-band) and gc>=addR and (lock==0 or st>=e): act=2
                        elif down>0 and le>Lt*(1+band): act=3
        if ins:
            if H[j]>=sst:
                px=max(sst,O[j]); eq-=sq*mult*(px-O[j]); eq-=sq*uc; turn+=sq*mult*px/eq; ins=False; sq=0.; isr=False
            else:
                eq-=sq*mult*(C[j]-O[j])
                if isr: slo=min(slo,L[j]); sst=min(sst,slo+3*A[j])
        if etf:
            c_=ec[j] if has[j] else pc
            eq*=1+swn*(c_/pc-1); pc=c_
        if rf>0:
            used=swn if etf else 0.
            eq*=1+rf/252*max(0.,1-used)
        if eq<=1.: eq=1.
        pk=max(pk,eq); eqv[t]=eq/cap; qv[t]=q-sq
    return eqv,qv,nt,turn
SW0=(up&has).astype(float); SM0=np.ones(n); NO=np.zeros(n,bool)
# 美國散戶做空（signals.py 規則 3）
SE=np.zeros(n,bool); SX=np.zeros(n,bool)
for d_,z in ZU.items():
    r=signals.release(d_); k_=bisect.bisect_right(D,r)
    if 0<k_<n:
        if z>=1.5 and C[k_-1]<MA[k_-1]: SE[k_]=True
        if z<=-1.5: SX[k_]=True
def run(ENT=ENT,EXT=EXT,K=K,SW=SW0,SM=SM0,s0=S0,s1=S1,full=False,**kw):
    p=dict(P0); 
    for x in kw: assert x in p,x
    p.update(kw); tr=np.zeros((600,5))
    v,q,nt,turn=sim(O,H,L,C,A,RS,eo,ec,SW,SM,has,ENT,EXT,K,SE,SX,s0,s1,np.array([float(p[k]) for k in KEYS]),tr)
    return (v,q,tr[:nt],turn) if full else v
def st(v,wan=40.):
    w=np.concatenate([[1.],v]); r=w[1:]/w[:-1]-1; pk=np.maximum.accumulate(w); dd=w/pk-1; y=len(r)/252
    cagr=w[-1]**(1/y)-1; under=0; mu=0
    for x in dd:
        under=under+1 if x<0 else 0; mu=max(mu,under)
    return dict(fin=w[-1]*wan,cagr=cagr*100,sh=r.mean()/r.std(ddof=1)*252**.5,dd=dd.min()*100,mar=cagr/-dd.min(),ulcer=(dd**2).mean()**.5*100,uw=mu)
def ret(v): w=np.concatenate([[1.],v]); return w[1:]/w[:-1]-1
def line(lab,v): s=st(v); print(f"{lab:46s} {s['fin']:8.0f}萬 年化{s['cagr']:6.1f}% Sh {s['sh']:.2f} 回檔{s['dd']:6.1f}% MAR {s['mar']:.2f} Ulcer {s['ulcer']:.1f} 水下{s['uw']}天")
if __name__=='__main__':
    import base
    o,t,p=base.run(); v0=np.array([x[1] for x in o]); v,q,tr,turn=run(full=True)
    print('最大差異',np.max(np.abs(v/v0-1)),len(tr)); line('現行規則',v); line('無濾網無補倉',run(K=K1,top=0)); line('換月調整＋滾倉成本',run(roll=1)); line('成本×3',run(cost=6.)); line('單邊0.02%',run(cost=0.,costp=.0002))
    line('換月＋單邊0.02%',run(roll=1,cost=0.,costp=.0002))
    line('不放空',run(sm=0)); line('不抱0050',run(sw=0)); line('只有多單',run(sw=0,sm=0)); line('只有0050季線',run(ENT=np.zeros(n,bool)))
