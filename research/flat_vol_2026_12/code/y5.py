"""8 個外國指數（2005～2020/5）：現貨開盤跳空＋75 分後確認 → 收盤出。看門檻、多空、波動、停損在別的市場是不是同方向"""
import sys; sys.path.insert(0,'/tmp/w/s/w')
import numpy as np, pandas as pd
from multiprocessing import Pool
from numba import njit
M={'JP225_USD':('Asia/Tokyo',540,900),'AU200_AUD':('Australia/Sydney',600,960),'FR40_EUR':('Europe/Paris',540,1050),'NL25_EUR':('Europe/Amsterdam',540,1050),'UK100_GBP':('Europe/London',480,990),'SPX500_USD':('America/New_York',570,960),'NAS100_USD':('America/New_York',570,960),'US2000_USD':('America/New_York',570,960)}
@njit(cache=True)
def wk(o,h,l,c,i,e,s,sl,tp):
    n=len(i); x=np.empty(n)
    for k in range(n):
        E=o[i[k]]; st=E-s[k]*sl[k]; tg=E+s[k]*tp[k]; r=np.nan
        for j in range(i[k],e[k]+1):
            if j>i[k]:
                if s[k]*(o[j]-st)<=0: r=o[j]; break
                if s[k]*(o[j]-tg)>0: r=o[j]; break
            if s[k]*((l[j] if s[k]>0 else h[j])-st)<=0: r=st; break
            if s[k]*((h[j] if s[k]>0 else l[j])-tg)>0: r=tg; break
        if np.isnan(r): r=c[e[k]]
        x[k]=s[k]*(r-E)
    return x
def one(k):
    tz,a,b=M[k]; d=pd.read_pickle('/tmp/w/cache/fx/'+k+'.pkl'); lt=d.time.dt.tz_localize('UTC').dt.tz_convert(tz); m=(lt.dt.hour*60+lt.dt.minute).to_numpy(); O,H,L,C=(d[q].to_numpy(float) for q in('open','high','low','close')); f=np.flatnonzero((m>=a)&(m<b)&(lt.dt.weekday<5).to_numpy()); D=lt.dt.normalize().dt.tz_localize(None).to_numpy()[f]
    q=pd.DataFrame(dict(d=D,i=f,m=m[f],o=O[f],h=H[f],l=L[f],c=C[f])); G=q.groupby('d').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),i0=('i','first'),i1=('i','last'),n=('i','size'),m0=('m','first')); x=q[q.m>=a+75].groupby('d').agg(ie=('i','first'),oe=('o','first'),me=('m','first')); y=q[q.m<a+75].groupby('d').c.last(); G=G.join(x).join(y.rename('p')); G=G[(G.n>60)&(G.m0<=a+5)&(G.me<=a+80)]
    pc=G.c.shift(1); tr=np.maximum(G.h-G.l,np.maximum(abs(G.h-pc),abs(G.l-pc))); A=tr.rolling(20).mean().shift(1); G['A']=A; G['pc']=pc; G['g']=(G.o-pc)/A; G=G.dropna(); out=[]
    for sl,tp in ((.75,1.5),(.5,1.5)):
        s=np.sign(G.g).to_numpy(); ok=((G.p-G.o)*s>0).to_numpy()&(abs(G.g)>.1).to_numpy(); Z=G[ok]; s=s[ok]; r=wk(O,H,L,C,Z.ie.to_numpy(int),Z.i1.to_numpy(int),s,sl*Z.A.to_numpy(),tp*Z.A.to_numpy())
        out.append(pd.DataFrame(dict(mk=k,d=Z.index,s=s,g=abs(Z.g).to_numpy(),ap=(Z.A/Z.pc*100).to_numpy(),sl=sl,x=r/Z.A.to_numpy()-.00025*Z.oe.to_numpy()/Z.A.to_numpy())))
    return pd.concat(out)
if __name__=='__main__':
    with Pool(4) as p: F=pd.concat(p.map(one,list(M)))
    F.to_pickle('/tmp/w/cache/fgap.pkl')
    def dt(z): d=z.groupby('d').x.mean(); return '%5d筆 %+.3f t(以天)%.1f'%(len(z),z.x.mean(),d.mean()/d.std()*len(d)**.5)
    B=F[F.sl==.75]
    for l,z in (('>.2',B[B.g>.2]),('.1-.15',B[(B.g>.1)&(B.g<=.15)]),('.15-.2',B[(B.g>.15)&(B.g<=.2)]),('.2-.3',B[(B.g>.2)&(B.g<=.3)]),('>.3',B[B.g>.3]),('停損.5 >.2',F[(F.sl==.5)&(F.g>.2)])): print(l,dt(z))
    B=B[B.g>.2].copy(); B['q']=B.groupby('mk').ap.rank(pct=True)
    print('做多',dt(B[B.s>0]),'做空',dt(B[B.s<0])); print('低波動1/3',dt(B[B.q<1/3]),'中',dt(B[(B.q>=1/3)&(B.q<2/3)]),'高',dt(B[B.q>=2/3])); print('ATR<1%',dt(B[B.ap<1]),'1-1.5',dt(B[(B.ap>=1)&(B.ap<1.5)]),'≥1.5',dt(B[B.ap>=1.5]))
    print(B.groupby('mk').x.agg(['size','mean']).round(3).T.to_string())
