"""第二批純技術面方法：KD、DMI、SAR、超級趨勢、VWAP、三關價、跳空＋確認、早盤走勢還在昨日區間、長紅長黑、固定時段漂移。"""
from fam import *
from numba import njit
@njit(cache=True)
def _kd(h,l,c,n):
    N_=len(c); k=np.full(N_,50.); d=np.full(N_,50.)
    for i in range(n-1,N_):
        hh=h[i-n+1:i+1].max(); ll=l[i-n+1:i+1].min(); r=100*(c[i]-ll)/(hh-ll) if hh>ll else 50.; k[i]=k[i-1]*2/3+r/3; d[i]=d[i-1]*2/3+k[i]/3
    return k,d
@njit(cache=True)
def _super(h,l,c,a,m):
    N_=len(c); s=np.zeros(N_); up=dn=0.; cur=1
    for i in range(N_):
        if not np.isfinite(a[i]): continue
        mid=(h[i]+l[i])/2; u=mid+m*a[i]; d=mid-m*a[i]
        if i and s[i-1]!=0:
            d=max(d,dn) if c[i-1]>dn else d; u=min(u,up) if c[i-1]<up else u
            cur=int(s[i-1]); cur=-1 if (cur>0 and c[i]<d) else (1 if (cur<0 and c[i]>u) else cur)
        up,dn=u,d; s[i]=cur
    return s
@njit(cache=True)
def _sar(h,l,af0,afm):
    N_=len(h); s=np.zeros(N_); up=True; sar=l[0]; ep=h[0]; af=af0
    for i in range(1,N_):
        sar=sar+af*(ep-sar)
        if up:
            sar=min(sar,l[i-1],l[max(i-2,0)])
            if l[i]<sar: up=False; sar=ep; ep=l[i]; af=af0
            elif h[i]>ep: ep=h[i]; af=min(af+af0,afm)
        else:
            sar=max(sar,h[i-1],h[max(i-2,0)])
            if h[i]>sar: up=True; sar=ep; ep=h[i]; af=af0
            elif l[i]<ep: ep=l[i]; af=min(af+af0,afm)
        s[i]=1 if up else -1
    return s
def dmi(h,l,c,n=14):
    up=np.diff(h,prepend=h[0]); dn=-np.diff(l,prepend=l[0]); p=np.where((up>dn)&(up>0),up,0.); m=np.where((dn>up)&(dn>0),dn,0.); t=rma(tr(h,l,c),n); P=100*rma(p,n)/t; M=100*rma(m,n)/t; dx=np.nan_to_num(100*abs(P-M)/(P+M+1e-9)); return P,M,rma(dx,n)
def osc():
    r=[]
    for tf,ses in ((5,'day'),(15,'day'),(15,'all'),(30,'all'),(60,'all'),(60,'day')):
        b=Bars(tf,ses); c=b.c; a=atr(b.h,b.l,c,14); m60=sma(c,60); up=(c>m60)&(m60>lag(m60,3)); dn=(c<m60)&(m60<lag(m60,3)); K,Dk=_kd(b.h,b.l,c,9); x=lambda f,g:(f>g)&(lag(f)<=lag(g)); g=x(K,Dk); q=x(Dk,K); P,M,X=dmi(b.h,b.l,c); s1=_super(b.h,b.l,c,a,3.); s2=_sar(b.h,b.l,.02,.2); v20=sma(b.v.astype(float),20); body=abs(c-b.o); rg=b.h-b.l; big=(rg>2*lag(a))&(body>.7*rg); e10,e20=ema(c,10),ema(c,20); kc=(c-e20)/a
        con={'KD低檔金叉高檔死叉':np.where(g&(Dk<25),1,np.where(q&(Dk>75),-1,0)),'KD交叉順60MA':np.where(g&up&(Dk<50),1,np.where(q&dn&(Dk>50),-1,0)),'KD高檔鈍化順勢':np.where((K>80)&(lag(K)<=80),1,np.where((K<20)&(lag(K)>=20),-1,0)),'DMI交叉ADX>20':np.where(x(P,M)&(X>20),1,np.where(x(M,P)&(X>20),-1,0)),'ADX升破25順勢':np.where((X>25)&(lag(X)<=25),np.where(P>M,1,-1),0),'超級趨勢轉向':np.where((s1>0)&(lag(s1)<0),1,np.where((s1<0)&(lag(s1)>0),-1,0)),'SAR轉向':np.where((s2>0)&(lag(s2)<0),1,np.where((s2<0)&(lag(s2)>0),-1,0)),'長紅長黑順勢':np.where(big,np.sign(c-b.o),0),'長紅長黑逆勢':np.where(big,-np.sign(c-b.o),0),'爆量長紅長黑順勢':np.where(big&(b.v>2*lag(v20)),np.sign(c-b.o),0),'肯特納通道順勢':np.where((kc>2)&(lag(kc)<=2),1,np.where((kc<-2)&(lag(kc)>=-2),-1,0)),'10/20EMA交叉順60MA':np.where(x(e10,e20)&up,1,np.where(x(e20,e10)&dn,-1,0))}
        hold=((None,'當盤出'),) if tf==5 else ((None,'當盤出'),(1,'隔日收'),(3,'最多3天'))
        for nm,s in con.items():
            j=np.flatnonzero((s!=0)&np.isfinite(m60)&np.isfinite(a)); j=j[j>250]; j=j[b.i1[j]+1<N]; i0=b.i1[j]+1; d=DAY[i0]; same=(DAY[i0]==b.day[j])&(SES[i0]==b.ses[j])
            for h,ht in hold:
                if h is None: e=np.where(SES[i0]==1,END[d],NEND[d]); ok=same&(e-i0>=30)
                else: q_=np.minimum(d+h,ND-1); e=END[q_]; ok=e>=0
                ok&=np.isfinite(A[d]); r.append((f'{tf}分K{"日" if ses=="day" else "全"}|{nm}|{ht}',i0[ok],s[j][ok].astype(np.int64),e[ok],d[ok]))
    return r
# 當天 VWAP（日盤累計）
VW=np.full(N,np.nan)
for d_ in np.flatnonzero(full):
    s_=slice(D0[d_],D1[d_]+1); VW[s_]=np.cumsum(C[s_]*V[s_])/np.maximum(np.cumsum(V[s_]),1)
def vwap():
    r=[]; st=np.searchsorted(B5.day,DD); en=np.searchsorted(B5.day,DD,'right'); c=B5.c; v=VW[B5.i1]; 
    def first(cond,frm,to):
        i0=np.full(len(DD),-1); s=np.zeros(len(DD))
        for j in range(len(DD)):
            for b in range(st[j]+1,en[j]):
                if B5.k1[b]<=frm or B5.k1[b]>to: continue
                q=cond(j,b,st[j])
                if q: i0[j]=B5.i1[b]+1; s[j]=q; break
        return i0,s
    a=A[DD]; op=dO[DD]; g=(op-REF[DD])/a
    cross=lambda j,b,s0: 1 if (c[b]>v[b] and c[b-1]<=v[b-1]) else (-1 if (c[b]<v[b] and c[b-1]>=v[b-1]) else 0)
    for frm in (555,570,600): i,s=first(cross,frm,780); r.append(pack(f'VWAP穿越順勢|{frm//60:02d}:{frm%60:02d}後第一次',DD,i,s,END[DD]))
    def pull(j,b,s0):                                                   # 早盤走出方向（離開盤 >0.3ATR）後拉回碰 VWAP 又收回去
        hh=B5.h[s0:b].max(); ll=B5.l[s0:b].min()
        if hh-op[j]>.3*a[j] and op[j]-ll<.3*a[j] and B5.l[b]<=v[b]<c[b] and c[b]>B5.o[b]: return 1
        if op[j]-ll>.3*a[j] and hh-op[j]<.3*a[j] and B5.h[b]>=v[b]>c[b] and c[b]<B5.o[b]: return -1
        return 0
    i,s=first(pull,540,750); r.append(pack('VWAP拉回順勢|早盤方向',DD,i,s,END[DD]))
    for k,t in ((570,'09:30'),(600,'10:00'),(660,'11:00')):
        p=cl(DD,1,k); q=VW[np.maximum(at(DD,1,k),0)]; x=(p-q)/a
        for th in (0,.1,.2): r.append(pack(f'VWAP偏離順勢|{t}|>{th}',DD,nx(DD,1,k),np.where(abs(x)>th,sg(x),0),END[DD])); r.append(pack(f'VWAP偏離逆勢|{t}|>{th}',DD,nx(DD,1,k),np.where(abs(x)>th,-sg(x),0),END[DD]))
    return r
def three():
    r=[]; ph,pl=PH[DD],PL[DD]; w=ph-pl; up=pl+1.382*w; dn=ph-1.382*w; md=(ph+pl)/2
    for to,tt in ((660,'11點前'),(780,'13點前')):
        for m,t in ((1,'順'),(-1,'逆')): i,s=firstbreak(up,dn,525,to,m); r.append(pack(f'三關價{t}|上下關|{tt}',DD,i,s,END[DD]))
    for k,t in ((555,'09:15'),(600,'10:00')): p=cl(DD,1,k); r.append(pack(f'三關價順|{t}在中關哪一側',DD,nx(DD,1,k),sg(p-md),END[DD]))
    return r
def confirm():
    r=[]; a=A[DD]; g=(dO[DD]-REF[DD])/a; op=dO[DD]
    for th in (.05,.1,.15,.2,.3):
        for k in (530,540,545,555,570,600,630):
            p=cl(DD,1,k); s=np.where((abs(g)>th)&(sg(p-op)==sg(g)),sg(g),0); r.append(pack(f'跳空＋確認|>{th}|{k//60:02d}:{k%60:02d}',DD,nx(DD,1,k),s,END[DD]))
    return r
def room():
    r=[]; a=A[DD]
    for k in (555,570,600,630,660):
        p=cl(DD,1,k); x=(p-PC[DD])/a
        for th in (.2,.3,.4,.5,.6):
            ins=(p<PH[DD])&(p>PL[DD]); r.append(pack(f'早盤順勢還在昨日區間|{k//60:02d}:{k%60:02d}|>{th}',DD,nx(DD,1,k),np.where((abs(x)>th)&ins,sg(x),0),END[DD])); r.append(pack(f'早盤順勢已出昨日區間|{k//60:02d}:{k%60:02d}|>{th}',DD,nx(DD,1,k),np.where((abs(x)>th)&~ins,sg(x),0),END[DD]))
    return r
def drift():
    r=[]; m20=lag(sma(Dd.c,20)); pc=PC
    seg=[('日盤 08:46→13:44',DD,nx(DD,1,526),END[DD]),('日盤 10:00→13:44',DD,nx(DD,1,600),END[DD]),('夜盤 15:01→04:59',NN,nx(NN,0,-539),NEND[NN]),('夜盤 21:00→04:59',NN,nx(NN,0,-180),NEND[NN]),('夜盤 15:01→21:00',NN,nx(NN,0,-539),at(NN,0,-180)),('夜盤 00:00→04:59',NN,nx(NN,0,0),NEND[NN])]
    for nm,d,i,e in seg:
        t=np.where(pc[d]>m20[d],1,-1) if '日盤' in nm else np.where(PC[d]>m20[d],1,-1)
        for s,t_ in ((np.ones(len(d)),'做多'),(-np.ones(len(d)),'做空'),(t,'順月線')): r.append(pack(f'固定時段|{nm}|{t_}',d,i,s,e))
    return r
FAMS2=dict(osc=osc,vwap=vwap,three=three,confirm=confirm,room=room,drift=drift)
def allsig2():
    S=allsig()
    for k,f in FAMS2.items(): S+=[(k,)+x for x in f()]
    return S
if __name__=='__main__':
    import time; t=time.time(); S=allsig2(); print(len(S),'種進場方法',sum(len(q[2]) for q in S),'個訊號',round(time.time()-t),'秒')
    from collections import Counter; print(Counter(q[0] for q in S))
