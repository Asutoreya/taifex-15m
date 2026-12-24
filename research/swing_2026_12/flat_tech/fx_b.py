"""把「60 分K 的 KD 值衝過 80 做多、跌破 20 做空」原封不動搬到 8 個外國指數（2005～2020/5，1 分K），看是不是只有台指才有。"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from eng import sim, sma, lag, TICK
from fam2 import _kd
from eng import W
P=W+'fx/'; CO=.00025
M={'JP225_USD':('日經','Asia/Tokyo',(9,0),(15,0)),'AU200_AUD':('澳洲','Australia/Sydney',(10,0),(16,0)),'FR40_EUR':('法國','Europe/Paris',(9,0),(17,30)),'NL25_EUR':('荷蘭','Europe/Amsterdam',(9,0),(17,30)),'UK100_GBP':('英國','Europe/London',(8,0),(16,30)),'SPX500_USD':('標普','America/New_York',(9,30),(16,0)),'NAS100_USD':('那斯達克','America/New_York',(9,30),(16,0)),'US2000_USD':('羅素','America/New_York',(9,30),(16,0))}
def prep(x):
    nm,tz,op,cl=M[x]; d=pd.read_pickle(P+x+'.pkl'); t=d.time.dt.tz_localize('UTC'); lt=t.dt.tz_convert(tz); o,h,l,c=(d[k].to_numpy(float) for k in ('open','high','low','close')); m=(lt.dt.hour*60+lt.dt.minute).to_numpy(); day=lt.dt.normalize().dt.tz_localize(None).to_numpy(); cash=(m>=op[0]*60+op[1])&(m<cl[0]*60+cl[1])&(lt.dt.weekday<5).to_numpy()
    g=pd.DataFrame(dict(day=day[cash],i=np.flatnonzero(cash),o=o[cash],h=h[cash],l=l[cash],c=c[cash])).groupby('day').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),i0=('i','first'),i1=('i','last'),n=('i','size')); g=g[g.n>60]
    pc=g.c.shift(1); tr=np.maximum(g.h-g.l,np.maximum(abs(g.h-pc),abs(g.l-pc))); g['atr']=tr.rolling(14).mean()
    ts=(d.time.astype('datetime64[ns]').astype('int64')//60_000_000_000).to_numpy(); hb=ts//60; cut=np.r_[0,np.flatnonzero(np.diff(hb))+1]; e=np.r_[cut[1:],len(ts)]-1
    H=np.maximum.reduceat(h,cut); L=np.minimum.reduceat(l,cut); Cc=c[e]; return nm,o,h,l,c,ts,g,H,L,Cc,cut,e
def sig(q,hi=80,lo=20,n=9,skip=True):
    nm,o,h,l,c,ts,g,H,L,Cc,cut,e=q; K,_=_kd(H,L,Cc,n); s=np.where((K>hi)&(lag(K)<=hi),1,np.where((K<lo)&(lag(K)>=lo),-1,0)); j=np.flatnonzero(s!=0); j=j[(j>250)&(j<len(e)-1)]; i0=e[j]+1; gap=ts[i0]-ts[e[j]]; ok=gap<=30 if skip else np.ones(len(j),bool); j,i0=j[ok],i0[ok]
    i1=g.i1.to_numpy(); a=g.atr.to_numpy(); d=np.searchsorted(i1,i0,'left'); ok=(d>=15)&(d<len(i1)-1); j,i0,d=j[ok],i0[ok],d[ok]; return i0,s[j].astype(np.int64),a[d-1],i1[d+1],pd.to_datetime(g.index.to_numpy()[d])
def go(q,S,sl,tp,eps=None):
    i0,s,a,dl,dd=S; s=s if eps is None else s*eps; ok=np.isfinite(a)&(a>0); f=lambda x:np.ascontiguousarray(x[ok]); R=sim(f(i0).astype(np.int64),f(s).astype(np.int64),f(sl*a),f(tp*a),f(dl).astype(np.int64),q[1],q[2],q[3],q[4],0.,0.,TICK,False); pos=np.searchsorted(i0,R[:,0].astype(int)); x=(R[:,2]*(R[:,4]/R[:,3]-1)-CO)/(a[pos]/R[:,3]); return x,dd[pos]
t_=lambda v:v.mean()/v.std(ddof=1)*len(v)**.5
if __name__=='__main__':
    allx={}
    for x in M:
        q=prep(x); S=sig(q); ap=(q[6].atr/q[6].c).mean()*100
        for sl,tp in ((.75,.5),(.5,1.5),(1.,1.)):
            r,dd=go(q,S,sl,tp); y=dd.year; b=['%+.3f'%r[(y>=p)&(y<=u)].mean() for p,u in ((2005,2008),(2009,2012),(2013,2016),(2017,2020))]; allx.setdefault((sl,tp),[]).append(pd.Series(r,index=dd)); days,inv=np.unique(dd.values,return_inverse=True)
            rnd=[]; SS=S; u_,iv=np.unique(S[4].values,return_inverse=True)
            for k in range(200): rr,_=go(q,S,sl,tp,np.random.default_rng(k).choice(np.array([-1,1]),len(u_))[iv]); rnd.append((100*(rr>0).mean(),rr.mean()))
            rnd=np.array(rnd); print('%-5s ATR%.2f%% 停損%s 停利%s %5d筆 勝%4.1f%%（丟硬幣 %4.1f%%） 每筆%+.3f（丟硬幣 %+.3f） t%5.1f ｜'%(q[0],ap,sl,tp,len(r),100*(r>0).mean(),rnd[:,0].mean(),r.mean(),rnd[:,1].mean(),t_(r)),' '.join(b),flush=True)
    for k,v in allx.items():
        z=pd.concat(v); d=z.groupby(z.index).mean(); print('8 個市場合計',k,len(z),'筆 每筆 %+.3f，以天為單位 t %.1f'%(z.mean(),t_(d.to_numpy())))
