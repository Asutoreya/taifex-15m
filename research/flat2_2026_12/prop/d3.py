"""D3 個股期貨橫斷面反轉（完整商品清單、只用當時的成交量過濾）：台股季線下是不是特別強？"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
f=CA+'ssf_mat.pkl'
if not os.path.exists(f):
    D=pd.read_pickle(CA+'ssf_all.pkl'); D=D[D.v>0].sort_values(['k','d','v']); near=D.groupby(['k','d']).tail(1).set_index(['d','k'])      # 當天量最大的月份
    C=D.set_index(['d','k','con']).c; days=sorted(D.d.unique()); pv={d:days[i-1] for i,d in enumerate(days) if i}
    n=near.reset_index(); n['pd']=n.d.map(pv); pc=C.reindex(pd.MultiIndex.from_frame(n[['pd','k','con']])).values; n['r']=n.c/pc-1; n['g']=n.o/pc-1
    M={x:n.pivot(index='d',columns='k',values=x) for x in ('r','g','v','c','o')}; pd.to_pickle(M,f)
M=pd.read_pickle(f); R=M['r']; ix=R.index; V=M['v'].reindex(ix).fillna(0); PX=M['c']; R=R.where(R.abs()<.115)
ds=pd.to_datetime(ix); UP_=pd.Series(PC>MA60,index=DATES).reindex(ix).fillna(True).astype(bool); FL_=pd.Series(FLAT,index=DATES).reindex(ix).fillna(False).astype(bool)
def tick(p): return np.select([p<10,p<50,p<100,p<500,p<1000],[.01,.05,.1,.5,1.],5.)
spr=pd.DataFrame(tick(PX.values)/PX.values,index=ix,columns=R.columns)*1.15+.0002       # 價差≈1 個跳動點（前面的估計 1.0～1.3 倍）＋手續費稅
amt=(V*PX).rolling(20,min_periods=10).mean().shift(1)
def xs(score,h,sign=1,q=.2,minv=100,top=None):
    liq=(V.rolling(20,min_periods=10).mean().shift(1)>=minv); s=score.where(liq&R.notna())
    if top: rkv=V.rolling(20,min_periods=10).mean().shift(1).where(s.notna()).rank(axis=1,ascending=False); s=s.where(rkv<=top)
    rk=s.rank(axis=1,pct=True); n=s.notna().sum(axis=1); L=(rk>1-q).astype(float); S=(rk<=q).astype(float); w=(L.div(L.sum(axis=1).replace(0,np.nan),axis=0)-S.div(S.sum(axis=1).replace(0,np.nan),axis=0)).where(n>=10).fillna(0)*sign
    W=sum(w.shift(j) for j in range(1,h+1))/h; g=(W*R.fillna(0)).sum(axis=1); c=(W.diff().abs()*spr.ffill().fillna(.003)/2).sum(axis=1); return g,g-c,W
def s_(y,m): y=y[m]; return '%+.2f'%(y.mean()/y.std()*252**.5) if len(y)>30 else 'na'
def an(y,m): return '%+.0f%%'%(y[m].mean()*25200)
if __name__=='__main__':
    print('商品數',R.shape,'每年可用檔數(≥100口)',(V.rolling(20,min_periods=10).mean().shift(1)>=100).sum(axis=1).groupby(ds.year).mean().round(0).to_dict()); ok=ix>='2012'
    for minv in (100,500):
        for n in (3,5,10,20,40,60):
            sc=np.log1p(R.fillna(0)).rolling(n).sum()
            for h in (5,20):
                g,y,W=xs(sc,h,-1,minv=minv); print(f'量≥{minv} 反轉 {n}日/抱{h}日','毛 全',s_(g,ok),'季線下',s_(g,ok&~UP_),'季線上',s_(g,ok&UP_),'空手',s_(g,ok&FL_),'｜淨 全',s_(y,ok),an(y,ok),'季線下',s_(y,ok&~UP_),an(y,ok&~UP_),'12-17下',s_(y,ok&~UP_&(ix<'2018')),'18-23下',s_(y,ok&~UP_&(ix>='2018')),'空手',s_(y,ok&FL_),an(y,ok&FL_))
