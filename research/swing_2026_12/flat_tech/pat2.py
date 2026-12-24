from fam import *
import pickle, pandas as pd
P=pickle.load(open('pat.pkl','rb')); rows=[]
for tf in (15,60):
    b=Bars(tf,'all'); c=b.c; a14=atr(b.h,b.l,c,14); df=pd.DataFrame(P[tf],columns=['nm','side','i'])
    m60=None
    # 順 1 小時 60MA：用全日 60 分K 的 60MA（最近一根收完的）
    h=Bars(60,'all'); hm=sma(h.c,60); hdir=np.where((h.c>hm)&(hm>lag(hm,3)),1,np.where((h.c<hm)&(hm<lag(hm,3)),-1,0)); hi1=h.i1
    for nm,g in list(df.groupby('nm'))+[('全部做多',df[df.side>0]),('全部做空',df[df.side<0]),('全部',df)]:
        g=g.sort_values('i'); j=g.i.to_numpy(); j=j[b.i1[j]+1<N]; sd=g.side.to_numpy()[:len(j)]; i0=b.i1[j]+1; d=DAY[i0]
        k=np.searchsorted(hi1,b.i1[j],'right')-1; hd=hdir[k]
        for flt,ft in ((np.ones(len(j),bool),'不看方向'),(hd==sd,'順1小時60MA')):
            for sl_,tp_,mode in (('K',2,'日誌停損·+2R'),('K',1,'日誌停損·+1R'),(.35,.7,'0.35/0.7ATR'),(.5,.5,'0.5/0.5ATR'),(.5,0,'0.5ATR·當盤出')):
                same=(DAY[i0]==b.day[j])&(SES[i0]==b.ses[j]); e=np.where(SES[i0]==1,END[d],NEND[d]); ok=same&(e-i0>=20)&flt&np.isfinite(A[d])
                if ok.sum()<30: continue
                if sl_=='K':
                    buf=.3*a14[j]; dist=np.where(sd>0,c[j]-b.l[j]+buf,b.h[j]-c[j]+buf); sl=dist; tp=tp_*dist; e=np.minimum(e,i0+16*tf)
                else: sl=sl_*A[d]; tp=tp_*A[d]
                R=run(i0[ok],sd[ok],sl[ok],tp[ok],e[ok]); 
                if len(R)<30: continue
                ii=R[:,0].astype(int); r=ret(R); da=DAY[ii]; x=r/(A[da]/R[:,3]); f,kn=flat_at(ii); f=f&kn; yy=YR[da]; tt=lambda v:v.mean()/v.std(ddof=1)*len(v)**.5 if len(v)>10 else np.nan
                rows.append((tf,nm,ft,mode,len(r),100*(r>0).mean(),x.mean(),tt(x),np.mean(r/R[:,7]),*[x[(yy>=p)&(yy<=q)].mean() if ((yy>=p)&(yy<=q)).sum()>5 else np.nan for p,q in ((2011,2014),(2015,2018),(2019,2022),(2023,2026))],f.sum(),100*(r[f]>0).mean() if f.any() else np.nan,x[f].mean() if f.any() else np.nan,tt(x[f])))
Q=pd.DataFrame(rows,columns='tf nm flt mode n win avg t R b1 b2 b3 b4 fn fwin favg ft'.split()); Q.to_pickle('pat2.pkl')
pd.set_option('display.width',240); pd.set_option('display.max_rows',400)
q=Q[(Q['mode']=='日誌停損·+2R')]; 
for tf in (15,60):
    for flt in ('不看方向','順1小時60MA'): print('\n',tf,flt,'日誌停損、+2R 停利、最多 16 根'); print(q[(q.tf==tf)&(q.flt==flt)].sort_values('t',ascending=False).drop(columns=['tf','flt','mode']).round(3).to_string(index=False))
print('\n全部型態合計，不同出場'); print(Q[Q.nm.str.startswith('全部')].round(3).to_string(index=False))
