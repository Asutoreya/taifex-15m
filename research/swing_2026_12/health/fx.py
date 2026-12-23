"""規則空手時買美元、閒錢跟美元趨勢、其他貨幣（2026-12-23）。python health/fx.py"""
from common import *
from fxdata import *
import pandas as pd
sh=lambda r:r.mean()/r.std()*252**.5
def declines():
    """加權指數從高點跌 15% 以上的每一次：高點到低點，美元兌台幣漲多少。"""
    t=TWII['1999':]; v=t.values; ix=t.index; hi=low=st_=0; seg=[]
    for j in range(len(v)):
        if st_==0:
            if v[j]>v[hi]: hi=j
            if v[j]<=v[hi]*.85: st_=1; low=cr=j
        else:
            if v[j]<v[low]: low=j
            if v[j]>=v[low]*1.15: seg.append((hi,cr,low)); st_=0; hi=j
    if st_: seg.append((hi,cr,low))
    x=lambda a,b:(TWD.asof(ix[b])/TWD.asof(ix[a])-1)*100; A=np.array([(x(a,b),x(a,c),(ix[b]-ix[a]).days,(v[b]/v[a]-1)*100) for a,c,b in seg])
    for (a,c,b),r in zip(seg,A): print(f'  {ix[a].date()}→{ix[b].date()} {r[2]:.0f} 天 台股 {r[3]:.0f}% 美元 {r[0]:+.1f}%（跌破 15% 以前 {r[1]:+.1f}%）')
    L=A[:,2]>=120; print(f'{len(A)} 次，台幣沒升 {(A[:,0]>=0).sum()} 次，平均 {A[:,0].mean():+.1f}%；≥120 天 {L.sum()} 次 {A[L,0].mean():+.1f}%、<120 天 {(~L).sum()} 次 {A[~L,0].mean():+.1f}%')
    tw=TWII['2010':]; f=on(TWD,tw.index); fw=(f.shift(-20)/f-1)*100; wk=tw<tw.rolling(60).mean(); print(f'2010 起台股在季線下之後 20 天美元 {fw[wk].mean():+.2f}%，季線上 {fw[~wk].mean():+.2f}%')
def flat():
    """C／D：規則空手（沒有台指部位、0050 也沒抱）→ 隔天台銀賣出價買美元，下一個部位進場當天買入價換回，含利息。"""
    m=MID; cc=carry(m.index).cumsum(); up=brk(m)
    for seg,nm in(('old','2015/6～2018/8'),('new','2018/8～2026/12')):
        s=state(seg); G=[]; cur=None
        for k,(w,_) in s.items():
            if w=='flat': cur=cur or k
            elif cur: G.append((cur,k)); cur=None
        if cur: G.append((cur,None))
        print(nm,'空手',len(G),'段，長度中位',np.median([sum(1 for q in s if q>=a and (b is None or q<b)) for a,b in G]),'天')
        for lab,wait,cond in(('C 每次空手',0,False),('D 美元趨勢向上才買',0,True),('D 空手滿 5 天才買',5,False)):
            r=[]
            for a,b in G:
                if cond and up.asof(pd.Timestamp(a))!=1: continue
                i=m.index.searchsorted(pd.Timestamp(a))+1+wait; j=len(m)-1 if b is None else m.index.searchsorted(pd.Timestamp(b))
                if i>=len(m) or j<=i: continue
                t0,t1=m.index[i],m.index[j]; r.append((float(BANK.spot_buy[t1] if b else m[t1])/float(BANK.spot_sell[t0])-1)*100+(cc[t1]-cc[t0])*100)
            r=np.array(r); print(f'   {lab}：{len(r)} 次 合計 {r.sum():+.1f}%、賺 {np.mean(r>0)*100:.0f}%、最差 {r.min():+.1f}%')
def trend():
    """A／B：台銀即期買賣價；另用聯準會匯率 1990 起做錯開日期檢定。"""
    m=MID; c=carry(m.index)
    def bt_(s):
        p=s.shift(1).fillna(0); q=p.shift(1).fillna(0); r=pd.Series(0.,m.index); r+=np.where((q==1)&(p==1),m/m.shift(1)-1+c,0); r+=np.where((q==1)&(p==0),BANK.spot_buy/m.shift(1)-1+c,0); r+=np.where((q==0)&(p==1),m/BANK.spot_sell-1,0); return r
    for nm,s in(('B 一直抱',pd.Series(1.,m.index)),('A 60/30',brk(m)),('  40/20',brk(m,40,20)),('  90/45',brk(m,90,45)),('  60/30 而且台股在季線下',brk(m)*(on(TWII,m.index)<on(TWII.rolling(60).mean(),m.index)))):
        r=bt_(s); print(f'{nm}：'+'、'.join(f'{a[:4]}–{b[:4]} {r[a:b].mean()*24700:+.1f}%' for a,b in(('2006','2009'),('2010','2018-08-08'),('2018-08-09','2026'),('2006','2026')))+f'，回檔 {dd(r):.1f}%')
    s=brk(m); ch=s[s.diff().abs()>0]; e=None; R=[]; cc=c.cumsum()
    for k,v in ch.items():
        j=m.index.get_loc(k)+1
        if j>=len(m): break
        if v: e=j
        elif e is not None: R.append((BANK.spot_buy.iloc[j]/BANK.spot_sell.iloc[e]-1)*100+(cc.iloc[j]-cc.iloc[e])*100); e=None
    print(f'   {len(R)} 次換匯、{sum(x>0 for x in R)} 次賺、最差 {min(R):+.1f}%；最近轉換',[(k.date().isoformat(),int(v),round(float(m[k]),2)) for k,v in ch.tail(4).items()],'結束線',round(float(m.rolling(30).min().iloc[-1]),3))
    f=TWD['1990':]; P=brk(TWD['1989':]).shift(1).reindex(f.index).fillna(0).values; X=(f.pct_change().fillna(0)+carry(f.index,252)).values; rng=np.random.default_rng(0); obs=(np.r_[0,P[:-1]]*X).mean()*25200; sim=[(np.roll(P,int(k))*X).mean()*25200 for k in rng.integers(30,len(P)-30,3000)]; print(f'   聯準會匯率 1990 起 {obs:+.1f}%/年（未扣成本），進出日期整段錯開贏它的 {np.mean(np.array(sim)>=obs)*100:.1f}%')
def account_():
    """A 放進規則帳戶（理想部位）：① 固定 30% 資金，0050 優先 ② 所有閒錢（台指部位時留 50%，其他時候最多 90%）。"""
    for seg,nm in(('old','2015/6～2018/8'),('new','2018/8～2026/12')):
        A=acc(seg); s=state(seg); days=pd.to_datetime([x[0] for x in A]); r=pd.Series(daily(A),days); w0=pd.Series([x[5] for x in A],days); st_=pd.Series([s[x[0]][0] for x in A],days)
        f=on(MID,days); fr=(f/f.shift(1)-1).fillna(0); c=carry(days,245); sg=on(brk(MID),days).shift(1).fillna(0); room=pd.Series(np.where(st_.isin(['long','post','short']),.5,(1-w0).clip(lower=0)*.9),days).shift(1).fillna(0)
        for lab,want,step in(('固定 30%',np.minimum(sg*.3,(1-w0).clip(lower=0)),.05),('所有閒錢',sg*room,.2)):
            h=0.; p=[]
            for x in want.values:
                if (x==0 and h>0) or abs(x-h)>step: h=x
                p.append(h)
            p=pd.Series(p,days)
            for cost in(.001,.0025): e=p.shift(1).fillna(0)*(fr+c)-p.diff().abs().fillna(p.iloc[0])*cost; print(f'{nm} {lab} 每邊 {cost*100:.2f}%：外匯 {e.mean()*25200:+.2f}%/年，帳戶夏普 {sh(r):.2f}→{sh(r+e):.2f}、回檔 {dd(r):.1f}→{dd(r+e):.1f}%')
def others():
    """F：其他貨幣和黃金，同樣 60 日新高進、30 日新低出（換匯成本、利息各自假設）。"""
    days=TWII['1999-01-04':].index; f=on(TWD,days); o=lambda s:on(fred(s),days); y3=on(TB3,days)
    X={'美元':(f,(y3-.2).clip(lower=0),.001),'日圓':(f/o('DEXJPUS'),0,.002),'歐元':(f*o('DEXUSEU'),0,.002),'瑞郎':(f/o('DEXSZUS'),0,.003),'人民幣':(f/o('DEXCHUS'),1.5,.002),'韓元':(f/o('DEXKOUS'),2.,.005),'黃金':(on(yahoo('gold','GC%3DF'),days)*f,0,.0015)}
    for k,(px,rt,cost) in X.items():
        p=brk(px).shift(1).fillna(0); r=p.shift(1).fillna(0)*(px.pct_change().fillna(0)+rt/100/245)-p.diff().abs().fillna(0)*cost; print(f'{k}：1999 起 {r.mean()*24600:+.1f}%/年、2010～2018 {r["2010":"2018-08-08"].mean()*24600:+.1f}%、回檔 {dd(r):.0f}%')
if __name__=='__main__': declines(); flat(); trend(); account_(); others()
