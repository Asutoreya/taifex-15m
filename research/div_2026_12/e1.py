"""E1 照實際做法回測兩腳：黃金（台幣黃金期貨 1 台兩，做多）＋美元（放空微型歐元），波動 5%，整數口，口數照「前一天的總資金」反推，
站上自己的 100 日線才抱，進場時決定口數抱到出場（推播就是這樣）。黃金損益含美元兌台幣。成本含手續費、滑價、轉倉。
合約以前不存在（1 台兩 2026 才有），等於假設以前也能買到同樣大小的合約。"""
import sys; sys.argv=['x']
from legs import *
px=lambda n:(lambda m:m.groupby(m.index.normalize()).last())(pd.read_csv(C+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True).PRICE.dropna())
IX=pd.bdate_range('1986-09-01','2026-12-24')
fx=y('twd'); fx=fx[(fx>25)&(fx<40)]; fx=fx[(fx/fx.rolling(11,center=True,min_periods=3).median()-1).abs()<.03]; FX0=fx.reindex(IX,method='ffill').fillna(fx.iloc[0])
iT=pd.Series({1986:.045,1997:.05,2000:.046,2001:.03,2002:.018,2003:.014,2005:.02,2006:.025,2007:.029,2008:.025,2009:.0125,2011:.018,2016:.0137,2020:.0112,2022:.015,2023:.018,2024:.02}); TWR=pd.Series([iT[iT.index<=d.year].iloc[-1]/252 for d in IX],index=IX)   # 台灣短率，概略值，只影響黃金的匯率利差
FXX=(FX0.pct_change()+rf.reindex(IX,method='ffill').fillna(0)-TWR); FXX[IX<fx.index[0]]=0.      # 2004/3 以前沒有台幣資料，匯率當作不變
gp=join(px('GOLD'),y('gc')); ep=join(px('EUR'),y('eurusd')); ep=ep[ep.index.dayofweek<5]
dx=px('DX'); e0=ep.index[0]; ep=join(1.05*dx.asof(e0)/dx[:e0-pd.Timedelta(days=1)],ep)      # 1999 以前用美元指數期貨反推大約的歐元價格（只決定一口多大）
usd=USD.dropna(); usd=usd[usd.abs()<.2]; usd99=join(DXF[:usd.index[0]-pd.Timedelta(days=1)].dropna(),usd)
GR,UR=GOLD.dropna()['1986-06':],usd99['1986-06':]
OZT=1.20565
def sig(r,N=100,span=40):
    p=own(r); return (p>p.rolling(N).mean())&p.rolling(N).mean().notna(),r.ewm(span=span,min_periods=30).std()*252**.5
def prep(N=100,span=40,gr=GR,ur=UR,ix=IX):
    o={}
    for k,r in(('金',gr),('美元',ur)):
        s,v=sig(r,N,span); o[k]=(s.reindex(ix,method='ffill').fillna(False).values,v.reindex(ix,method='ffill').values,r.reindex(ix).fillna(0).values)
    g=(1+o['金'][2])*(1+FXX.reindex(ix).fillna(0).values)-1; F=FX0.reindex(ix).values
    lot=np.c_[gp.reindex(ix,method='ffill').values*OZT*F,12500*ep.reindex(ix,method='ffill').values*F]
    return np.c_[o['金'][0],o['美元'][0]],np.c_[o['金'][1],o['美元'][1]],np.c_[g,o['美元'][2]],lot
CST=np.array([10e-4,3e-4]); ROLL=np.array([6,4])*2/252       # 單邊：黃金 0.10%（量小、價差大）、微型歐元 0.03%；每年轉倉黃金 6 次、歐元 4 次
def run(P,ix,a,b,tv=.05,C0=2e6,lag=1,daily=False,cm=1.,rule=None,use=(1,1),frac=False,cap=3.):
    """逐日。t 日的部位只用 t-lag 日收盤以前的訊號、波動、價格、總資金。回傳 (日期, 總資金, 兩腳口數, 兩腳損益)。"""
    on,vol,r,lot=P; i0,i1=ix.searchsorted(pd.Timestamp(a)),ix.searchsorted(pd.Timestamp(b),side='right'); n=sum(use); E=C0; q=np.zeros(2); Es=[];Q=[];PL=[]
    for t in range(i0,i1):
        s=t-lag; nq=np.zeros(2)
        for k in(0,1):
            if use[k] and on[s,k]:
                if q[k] and not daily: nq[k]=q[k]
                else: x=E*min(cap,tv/n**.5/vol[s,k])/lot[s,k]; nq[k]=x if frac else np.floor(x+.5)
        c=(np.abs(nq-q)*CST+nq*ROLL*CST)*lot[t-1]*cm; pl=nq*lot[t-1]*r[t]-c; q=nq
        E=E+pl.sum()+(E*rule[t] if rule is not None else 0.); Es.append(E);Q.append(q);PL.append(pl)
    return ix[i0:i1],np.array(Es),np.array(Q),np.array(PL)
def met(E,C0=2e6):
    v=np.r_[C0,E]; r=v[1:]/v[:-1]-1; dd=v/np.maximum.accumulate(v)-1; return (v[-1]/C0)**(261/len(r))*100-100,r.std()*261**.5*100,r.mean()/r.std()*261**.5,dd.min()*100
m=lambda E:'年%5.2f%% 波動%4.1f%% 夏普%5.2f 回檔%6.1f%%'%met(E)
if __name__=='__main__':
    P=prep(); 
    print('--- 兩腳自己，200 萬起，波動 5%，整數口')
    for a,b in(('2000-01-03','2026-12-24'),('1987-06-01','1999-12-31'),('2000-01-03','2008-12-31'),('2009-01-01','2017-12-31'),('2018-01-01','2026-12-24'),('2015-06-01','2026-12-24')): print(a[:7],b[:7],m(run(P,IX,a,b)[1]))
    d,E,Q,PL=run(P,IX,'2000-01-03','2026-12-24'); v=np.r_[2e6,E]; dd=v/np.maximum.accumulate(v)-1; i=dd.argmin(); j=v[:i+1].argmax(); print('最後 %.0f 萬；最大回檔 %.1f%%＝%.1f 萬，%s～%s'%(E[-1]/1e4,dd[i]*100,(v[j]-v[i])/1e4,d[max(j-1,0)].date(),d[i-1].date()),'各腳賺(萬)',(PL.sum(0)/1e4).round(1),'抱著',((Q>0).mean(0)*100).round(),'都空手 %.0f'%((Q.sum(1)==0).mean()*100),'換口次數每年',(np.count_nonzero(np.diff(Q,axis=0),axis=0)/27).round(1))
    u=pd.Series(1.,index=d); s=pd.Series(v[1:],index=d); yr=s.groupby(s.index.year).last(); yy=(yr/yr.shift(1).fillna(2e6)-1)*100; print('逐年',yy.round(1).to_dict(),'賠錢年 %d/%d 最差 %.1f'%((yy<0).sum(),len(yy),yy.min()))
    x=v[1:]/v[:-1]-1
    for H,n in((252,'1年'),(756,'3年'),(1260,'5年')): w=np.array([v[k+H]/v[k]-1 for k in range(0,len(v)-H,5)])*100; print('任何一天開始抱',n,'賠錢 %.0f%% 中位 %.1f 最差 %.1f'%((w<0).mean()*100,np.median(w),w.min()))
    st0=[met(run(P,IX,f'{y0}-01-02',min(pd.Timestamp(f'{y0+5}-01-01'),IX[-1]))[1]) for y0 in range(2000,2022)]; print('每年年初重新用 200 萬開始做 5 年：回檔 中位 %.1f 最差 %.1f'%(np.median([q[3] for q in st0]),min(q[3] for q in st0)))
    print('--- 做法不同'); B=dict(a='2000-01-03',b='2026-12-24')
    for n,k in(('晚一天才進出',dict(lag=2)),('口數每天調',dict(daily=True)),('小數口、每天調',dict(daily=True,frac=True)),('成本×2',dict(cm=2)),('成本0',dict(cm=0)),('波動10%',dict(tv=.1)),('100萬',dict(C0=1e6)),('500萬',dict(C0=5e6)),('只黃金',dict(use=(1,0))),('只美元',dict(use=(0,1)))):
        e=run(P,IX,**B,**k)[1]; c=k.get('C0',2e6); print(n,'年%5.2f%% 波動%4.1f%% 夏普%5.2f 回檔%6.1f%%'%met(e,c))
    print('--- 偷看檢查：把資料切到某天，之前的口數和損益要一模一樣；故意偷看要變好')
    for cut in('2008-10-15','2016-06-24','2022-09-28'):
        ix=IX[IX<=cut]; P2=prep(gr=GR[:cut],ur=UR[:cut],ix=ix); q2=run(P2,ix,'2000-01-03',cut); n=len(q2[1]); print(cut,'口數差',np.abs(q2[2]-Q[:n]).max(),'資金差 %.4f'%np.abs(q2[1]-E[:n]).max())
    print('故意偷看一天 lag=0',m(run(P,IX,**B,lag=0)[1]))
    print('--- 過度擬合'); 
    G={(N,s):met(run(prep(N,s),IX,**B)[1]) for N in(40,60,80,100,120,150,200,250) for s in(20,40,80)}
    print('鄰近參數 夏普',{k:round(q[2],2) for k,q in G.items()}); z=np.array([q[2] for q in G.values()]); print('24組 夏普 中位 %.2f 最差 %.2f 最好 %.2f；現行排第 %d；回檔最差 %.1f'%(np.median(z),z.min(),z.max(),(z>G[100,40][2]).sum()+1,min(q[3] for q in G.values())))
    rng=np.random.default_rng(1); on,vol,r,lot=P; i0=IX.searchsorted(pd.Timestamp('2000-01-03')); q=[]
    for _ in range(300):
        o=on.copy()
        for k in(0,1): o[i0-5:,k]=np.roll(on[i0-5:,k],rng.integers(250,len(on)-i0-250))
        q.append(met(run((o,vol,r,lot),IX,**B)[1])[2])
    me=met(E)[2]; print('把進出場日期隨機錯開 300 次：夏普 中位 %.2f 90%% %.2f；真的 %.2f 贏過 %.0f%%'%(np.median(q),np.percentile(q,90),me,(np.array(q)<me).mean()*100))
    # 每年年初只用以前的成績挑均線天數
    H={N:pd.Series(run(prep(N),IX,'1990-01-01','2026-12-24',frac=True,daily=True)[1],index=IX[IX>='1990-01-01'][:]).pct_change().fillna(0) for N in(40,60,80,100,120,150,200,250)}
    o=[];pk=[]
    for Y in range(2000,2027): b=max(H,key=lambda N:H[N][:f'{Y-1}'].mean()/H[N][:f'{Y-1}'].std()); pk.append(b); o.append(H[b][f'{Y}'])
    o=pd.concat(o); print('逐年挑天數 夏普 %.2f 固定100天 %.2f'%(o.mean()/o.std()*252**.5,(lambda s:s.mean()/s.std()*252**.5)(H[100]['2000':])),pk)
    L=three()['1990':]; o=[];pk=[]; cs=[('金','美元'),('金','債'),('美元','債')]; T={c:(L[c[0]]+L[c[1]])/8**.5*0+(L[c[0]]+L[c[1]]) for c in cs}
    for Y in range(2000,2027): b=max(cs,key=lambda c:T[c][:f'{Y-1}'].mean()/T[c][:f'{Y-1}'].std()); pk.append(b); o.append(T[b][f'{Y}'])
    o=pd.concat(o); print('逐年從三腳挑兩腳',f(o),'固定黃金＋美元',f(T[cs[0]]['2000':]),{c:pk.count(c) for c in cs})
    b=(x.reshape(-1)[:len(x)//20*20]).reshape(-1,20); w=[]
    for _ in range(2000): z=np.cumprod(1+b[rng.integers(0,len(b),63)].ravel()); w.append(((z/np.maximum.accumulate(np.r_[1.,z])[1:]-1).min()*100))
    print('打亂重抽的 5 年最大回檔 中位 %.1f 最差5%% %.1f'%(np.median(w),np.percentile(w,5)))
    print('--- 和台指規則合起來'); from b3 import D,f3,S_
    for nm,segs in(('2018/8～2026/12',('new',)),('2015/6～2018/8',('old',)),('2015/6～2026/12',('old','new'))):
        ds=pd.to_datetime(sum([list(D[s,5][1]) for s in segs],[])); rr=np.concatenate([D[s,5][0] for s in segs]); R=pd.Series(rr,index=ds); 
        # 台指日期不在工作日表的（週六補班）往前併；規則報酬用同一天
        R2=np.zeros(len(IX)); np.add.at(R2,IX.searchsorted(ds,side='right')-1,rr); a,b=ds[0],min(ds[-1],IX[-1])
        for tv in(0,.05,.10):
            for lg in((1,) if tv==0 else (1,2)):
                dd2,e,qq,_=run(P,IX,a,b,tv=tv,lag=lg,rule=R2); print(nm,'波動%d%%'%(tv*100),'晚一天' if lg==2 else '',m(e),'最後口數',qq[-1])
        if len(segs)==2:
            e0=run(P,IX,a,b,tv=0,rule=R2)[1]; e5=run(P,IX,a,b,rule=R2)[1]; f0=pd.Series(e0,index=dd2);f5=pd.Series(e5,index=dd2); g=lambda s:(s.groupby(s.index.year).last()/s.groupby(s.index.year).last().shift(1).fillna(2e6)-1)*100
            print('逐年 規則|加兩腳',{k:'%.0f|%.0f'%(g(f0)[k],g(f5)[k]) for k in g(f0).index})
