"""「幾天內 z 總和」研究：快速引擎（numba，和線上 signals.run_rules＋health.equity 逐日核對）＋訊號、條件。"""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from slib import *
import numba as nb
CF,CE=.0002,.001      # 期貨每邊成本（契約值比例）、0050 換手成本
P_DEF=dict(k0=2.,tr=3.,topup=1.,add=1.,lev=2.5,risk=.15,mxl=3.,postk=1.25,poston=1.,cf=CF,ce=CE,etf=1.,smk=1.,sk0=2.,strl=0.,shold=2.,bmul=1.5,bcap=3.,allm=1.,longon=1.)
PK=list(P_DEF)
@nb.njit(cache=True,fastmath=False)
def sim(o,h,l,c,a,ew,er,eon,d1k,i0,ent,sz,ext,sent,sext,bst,pdays,em,p,ret,tr,want):
    """每個陣列的 index＝訊號日（收盤知道）；隔天開盤執行。ret：每日報酬；tr：每筆 (類型,進場,出場,進場價,出場價,atr,size,出場原因)。回傳筆數。"""
    k0,trl,topup,add,LEV,RISK,MXL,postk,poston,cf,ce,etf,smk,sk0,strl,shold,bmul,bcap,allm,longon=p
    n=len(o); nt=0; eq=1.; u=0.; v=0.
    L=False; st=0.; xt=0.; e0=0.; at0=0.; size=1.; lev=0.; pn=0.; peq=1.; mk=0.; top=False; topN=False; addN=False; ji=0; bd=False
    H=0; hx=0; hst=0.; he=0.; hext=0.; hdue=0; ha=0.     # H：1 轉空後放空、2 另外的放空
    held=0.; ex=0.; nx=0
    for j in range(max(i0,1),n):
        eqp=eq; q=j-1; a1=a[q]; O=o[j]; pc=c[q]
        eq+=(u-v)*(O-pc)
        newpost=False; stopL=False; stopH=False
        if L and ext[q]:
            eq-=cf*u*O; u=0.; L=False; topN=False; addN=False
            if want: tr[nt,0]=1;tr[nt,1]=ji;tr[nt,2]=j;tr[nt,3]=e0;tr[nt,4]=O;tr[nt,5]=at0;tr[nt,6]=size;tr[nt,7]=1
            nt+=1; newpost=poston>0
        entered=False
        if longon>0 and (not L) and ent[q] and (not ext[q]) and sz[q]>0 and a1>0:
            L=True; entered=True; e0=O; at0=np.round(a1,2); st=np.round(O-k0*a1,2); xt=O; size=sz[q]; ji=j; top=False; topN=False; addN=False; bd=False
            lv=min(LEV,RISK/(2.*at0/O)); pn=min(lv*size,MXL)/O; lev=np.round(lv,4); peq=1.; mk=O
        # 空單到期／做多進場／訊號回補
        if H>0:
            out=False
            if H==1: out=entered or j>=hdue
            else: out=entered or (shold>0 and j>=hdue) or sext[q]
            if out:
                eq-=cf*v*O; v=0.
                if want: tr[nt,0]=-H;tr[nt,1]=hx;tr[nt,2]=j;tr[nt,3]=he;tr[nt,4]=O;tr[nt,5]=ha;tr[nt,6]=1.;tr[nt,7]=1
                nt+=1; H=0
        if entered:
            lv=min(LEV,RISK/(2.*a1/O)); u=eq*min(lv*size,MXL)*allm/O; eq-=cf*u*O
        to=0.
        if L and topN:
            top=True; topN=False; peq+=pn*(O-mk); mk=O; pn=max(pn,peq*min(lev,MXL)/O); to=np.round(pn*O/peq,2)
        if L and addN:
            addN=False; peq+=pn*(O-mk); mk=O; pn=max(pn,peq*min(lev*(1. if top else size),MXL)/O); to=np.round(pn*O/peq,2)
        if L and to>0:
            w=max(u,eq*to*allm/O); eq-=cf*(w-u)*O; u=w
        if L and (not bd) and bst[q]:
            w=max(u,min(u*bmul,eq*bcap/O)); eq-=cf*(w-u)*O; u=w; bd=True
        if newpost and H==0 and not L and pdays[q]>0:
            H=1; hx=j; he=O; ha=a1; hst=np.round(O+2.*a1,2); hdue=j+pdays[q]; v=eq*min(LEV,RISK/(2.*a1/O))*postk/O; eq-=cf*v*O
        elif H==0 and (not L) and sent[q] and a1>0:
            H=2; hx=j; he=O; ha=a1; hst=O+sk0*a1; hext=O; hdue=j+int(shold); v=eq*min(LEV,RISK/(2.*a1/O))*smk/O; eq-=cf*v*O
        busy=L or H>0
        if L: ex+=u*O/eq; nx+=1
        # 盤中停損
        if L:
            if l[j]<=st:
                px=np.round(min(st,O),2); eq+=u*(px-O); eq-=cf*u*px; u=0.; L=False
                if want: tr[nt,0]=1;tr[nt,1]=ji;tr[nt,2]=j;tr[nt,3]=e0;tr[nt,4]=px;tr[nt,5]=at0;tr[nt,6]=size;tr[nt,7]=0
                nt+=1
            elif a[j]>0: xt=max(xt,h[j]); st=max(st,np.round(xt-trl*a[j],2))
        if H>0:
            if h[j]>=hst:
                px=max(hst,O); eq-=v*(px-O); eq-=cf*v*px; v=0.
                if want: tr[nt,0]=-H;tr[nt,1]=hx;tr[nt,2]=j;tr[nt,3]=he;tr[nt,4]=px;tr[nt,5]=ha;tr[nt,6]=1.;tr[nt,7]=0
                nt+=1; H=0
            elif H==2:
                hext=min(hext,l[j])
                if strl>0 and a[j]>0: hst=min(hst,hext+strl*a[j])
            if H==1 and d1k[j]>.5 and j==hx: hdue=min(hdue,j+1)
        eq+=(u-v)*(c[j]-O)
        if L:
            peq+=pn*(c[j]-mk); mk=c[j]
            if not ext[j]:
                if topup>0 and size<1 and (not top) and st>=e0 and c[j]-e0>=2*at0: topN=True
                elif add>0 and c[j]>e0 and pn*mk/peq<min(lev*(1. if top else size),MXL)*.9: addN=True
        if etf>0:
            w=0. if busy else ew[j]*em[q]
            if ew[j]>=0:
                if etf==2 and held>0: eq*=1+held*eon[j]
                if w==0 or held==0 or abs(w-held)>.2*held:
                    if ce>0: eq*=1-ce*abs(w-held)
                    held=w
                if held>0: eq*=1+held*(er[j] if etf<2 else (1+er[j])/(1+eon[j])-1)
        ret[j]=eq/eqp-1
        if eq<=1e-6: eq=1e-6
    if want:
        if L: tr[nt,0]=1;tr[nt,1]=ji;tr[nt,2]=n;tr[nt,3]=e0;tr[nt,4]=c[n-1];tr[nt,5]=at0;tr[nt,6]=size;tr[nt,7]=2; nt+=1
        if H>0: tr[nt,0]=-H;tr[nt,1]=hx;tr[nt,2]=n;tr[nt,3]=he;tr[nt,4]=c[n-1];tr[nt,5]=ha;tr[nt,6]=1.;tr[nt,7]=2; nt+=1
    else: tr[0,0]=ex; tr[0,1]=nx
    return nt
@nb.njit(cache=True)
def stat(r,i0,im,out):
    """out：年化%、夏普、回檔%、前段年化/夏普、後段年化/夏普。"""
    n=len(r); g=0.; pk=0.; dd=0.; s=0.; s2=0.; m1=0.;q1=0.;g1=0.
    for j in range(i0,n):
        x=r[j]; g+=np.log1p(x); pk=max(pk,g); dd=min(dd,g-pk); s+=x; s2+=x*x
        if j==im-1: m1=s; q1=s2; g1=g
    T=n-i0; T1=im-i0; T2=n-im
    f=lambda a,b,k:(a/k)/np.sqrt(max(1e-16,(b/k-(a/k)**2)*k/(k-1)))*252**.5
    out[0]=(np.exp(g*252/T)-1)*100; out[1]=f(s,s2,T); out[2]=(np.exp(dd)-1)*100
    out[3]=(np.exp(g1*252/T1)-1)*100; out[4]=f(m1,q1,T1); out[5]=(np.exp((g-g1)*252/T2)-1)*100; out[6]=f(s-m1,s2-q1,T2)
def zroll(z,N,how='sum'):
    """最近 N 天（含今天）總和；缺一天就是 nan。how：sum／w（越近權重越大，權重和＝N）／big（只加 |z|≥1 的）／cnt（≥1.5 的天數減 ≤−1.5 的天數，×1.5）／sgn。"""
    if how=='big': z=np.where(np.isnan(z),np.nan,np.where(np.abs(z)>=1,z,0.))
    if how=='cnt': z=np.where(np.isnan(z),np.nan,1.5*(z>=1.5)-1.5*(z<=-1.5))
    w=np.ones(N) if how!='w' else np.arange(N,0,-1)*2./(N+1)
    out=np.full(len(z),np.nan)
    if N<=len(z):
        x=np.zeros(len(z))
        for k in range(N): x[N-1:]+=w[k]*z[N-1-k:len(z)-k]
        out[N-1:]=x[N-1:]
    return out
class Seg:
    """一段行情＋濾網，全部轉成陣列。"""
    def __init__(s,seg,raw=False):
        if seg=='new': tx,es,fl,st,D1,mid=TN,ES,FL,S0,DAY1,'2022-10-03'
        elif seg=='old': tx,es,fl,st,D1,mid=TO,ESL,FLL,OLDS,None,'2011-08-01'
        s.name=seg; s.tx=tx; s.D=[b['d'] for b in tx]; s.n=len(tx); s.st=st; s.i0=bisect.bisect_left(s.D,st); s.im=bisect.bisect_left(s.D,mid); s.ix={d:i for i,d in enumerate(s.D)}
        f=lambda k:np.array([np.nan if b.get(k) is None else b[k] for b in tx],float)
        s.o,s.h,s.l,s.c,s.a,s.ma,s.ma200=map(f,('o','h','l','c','atr','ma','ma200')); s.a=np.nan_to_num(s.a)
        s.ew=np.full(s.n,-1.); s.er=np.zeros(s.n); s.ewr=np.full(s.n,-1.); s.eon=np.zeros(s.n)
        aw={}      # 0050：前一個 es 日收盤決定
        ep=[max((b for b in ()),default=None)]
        lastA=None; T={}
        for i,b in enumerate(tx):
            if b['atr']: lastA=round(min(1.,.01/(b['atr']/b['c'])),2)
            T[b['d']]=lastA if lastA is not None else 1.
        s.above=np.zeros(s.n,bool)
        for x,y in zip(es,es[1:]):
            j=s.ix.get(y['d'])
            if j is None or j<s.i0: continue
            w=T.get(x['d']); 
            if w is None: k=bisect.bisect_right(s.D,x['d'])-1; w=T[s.D[k]] if k>=0 else 1.
            s.ew[j]=w if x['above'] else 0.; s.ewr[j]=w; s.er[j]=y['a']/x['a']-1; op=e0.get(y['d'],(None,))[0] if seg=='new' else tx[j]['o']; s.eon[j]=op/x['a']-1 if op and abs(op/x['a']-1)<.12 else (s.o[j]/s.c[j-1]-1); s.above[j]=bool(x['above'])
        s.d1k=np.array([(D1 or {}).get(d,{}).get('k',-9.) if D1 else -9. for d in s.D],float); s.D1=D1
        s.sz=np.ones(s.n); s.fl=[None]*s.n
        for i in range(max(0,s.i0-1),s.n):
            q=fl(s.D[i]); s.fl[i]=q; s.sz[i]=0. if q['skip'] else q.get('size',.5 if q['half'] else 1.)
        s.szraw=np.ones(s.n); s.up=np.nan_to_num(s.c>s.ma).astype(bool); s.no=np.zeros(s.n,bool); s.one=np.ones(s.n); s.d2=np.full(s.n,2,np.int64)
        s.vix=np.array([np.nan if q is None or q['vix'] is None else q['vix'] for q in s.fl],float)
    def arr(s,Z):
        z=np.array([Z.get(d,np.nan) for d in s.D],float); return z
    def base(s,z,o):
        """現行規則的進出場陣列。"""
        e=(z>=1.5)|((o>=1.5)&(np.nan_to_num(z)>-1.5)&(np.nan_to_num(z)<1.5)&s.up); return e,z<=-1.5
    def run(s,ent,ext,sz=None,sent=None,sext=None,bst=None,pdays=None,em=None,d1k=None,full=False,ew=None,**kw):
        p=dict(P_DEF); assert all(k in p for k in kw),kw; p.update(kw); ret=np.zeros(s.n); tr=np.zeros((1500 if full else 1,8)); ent=ent.copy(); ent[:s.i0]=False if False else ent[:s.i0]
        nt=sim(s.o,s.h,s.l,s.c,s.a,s.ew if ew is None else ew,s.er,s.eon,s.d1k if d1k is None else d1k,s.i0,ent,s.sz if sz is None else sz,ext,s.no if sent is None else sent,s.no if sext is None else sext,s.no if bst is None else bst,s.d2 if pdays is None else pdays,s.one if em is None else em,np.array([float(p[k]) for k in PK]),ret,tr,full)
        out=np.zeros(8); stat(ret,s.i0,s.im,out[:7]); out[7]=nt
        s.lastx=tr[0,0]/max(1.,tr[0,1]) if not full else None
        return (out,ret[s.i0:],tr[:nt]) if full else out
