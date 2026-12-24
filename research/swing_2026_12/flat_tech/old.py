"""1998/7～2010/12 日K（這次研究完全沒看過的 12 年半）：跳空順勢（開盤進、收盤出、0.75 ATR 停損）和隔夜做多。"""
import pandas as pd, numpy as np
d=pd.read_csv('txd/fm_tx_daily.csv'); d=d[(d.trading_session=='position')&(d.open>0)&(d.volume>0)&(~d.contract_date.astype(str).str.contains('/'))]
d['contract_date']=d.contract_date.astype(str); g=d.sort_values(['date','contract_date'])
# 每天的近月＝成交量最大、且到期月 ≥ 當月 的合約；跳空只用「同一個合約」昨收
rows=[]; prev=None; byd={k:v.set_index('contract_date') for k,v in g.groupby('date')}; ds=sorted(byd)
for i,x in enumerate(ds):
    q=byd[x]; c=q.volume.idxmax(); r=q.loc[c]; pc=np.nan
    if i and c in byd[ds[i-1]].index: pc=byd[ds[i-1]].loc[c,'close']
    rows.append((x,c,r.open,r['max'],r['min'],r.close,pc,r.volume))
D=pd.DataFrame(rows,columns='date c o h l cl pc v'.split()); D['date']=pd.to_datetime(D.date)
tr=np.maximum(D.h-D.l,np.maximum(abs(D.h-D.pc),abs(D.l-D.pc)))/D.pc; D['atrp']=tr.rolling(14).mean().shift(1); D['a']=D.atrp*D.pc; D['g']=(D.o-D.pc)/D.a
adj=(D.cl/D.pc).fillna(1).cumprod(); D['ma20']=(adj.rolling(20).mean()/adj).shift(1)     # 昨天收盤 / 月線
D['up20']=D.ma20<1
def st(x):
    x=x.dropna(); return '%5d筆 勝%4.1f%% %+.3f ATR t%5.1f'%(len(x),100*(x>0).mean(),x.mean(),x.mean()/x.std()*len(x)**.5) if len(x)>10 else '-'
def trade(m,s,sl,cost=.00025,tp=0):
    q=D[m]; s=s[m]; e=q.o; a=q.a; stop=e-s*sl*a; worst=np.where(s>0,q.l,q.h); hit=s*(worst-stop)<=0; out=np.where(hit,stop,q.cl); 
    return pd.Series(((s*(out/e-1)-cost)*e/a).values,index=q.date.values), hit.mean()
s=np.sign(D.g); 
print('資料',D.date.min().date(),D.date.max().date(),len(D),'天'); 
per=[('1998-07','2001-12'),('2002-01','2004-12'),('2005-01','2007-12'),('2008-01','2010-12'),('1998-07','2010-12'),('2011-01','2014-12'),('2015-01','2017-05'),('2017-06','2026-12')]
for cost in (.00025,.0008):
    print('\n成本',cost)
    for th in (.1,.15,.2,.3,.5):
        for sl in (.5,.75,99):
            r,h=trade((abs(D.g)>th)&D.a.notna(),s,sl,cost); print('跳空>%.2f 停損%s'%(th,sl),'|',' | '.join('%s~%s %s'%(p[2:4],q[2:4],st(r[(r.index>=p)&(r.index<=q+'-31')])) for p,q in per))
r,h=trade((abs(D.g)>.15)&D.a.notna()&(s>0),s,.75); print('\n>0.15 只做多',' | '.join(st(r[(r.index>=p)&(r.index<=q+'-31')]) for p,q in per))
r,h=trade((abs(D.g)>.15)&D.a.notna()&(s<0),s,.75); print('>0.15 只做空',' | '.join(st(r[(r.index>=p)&(r.index<=q+'-31')]) for p,q in per))
# 隔夜：收盤 → 隔天開盤（同合約）
D['on']=(D.o/D.pc-1-.00025)/D.atrp; D['up']=D.up20
for nm,m in (('每天隔夜做多',D.on.notna()),('月線上隔夜做多',D.up20),('月線下隔夜做多',~D.up20)):
    x=pd.Series(D.on[m].values,index=D.date[m].values); print(nm,' | '.join(st(x[(x.index>=p)&(x.index<=q+'-31')]) for p,q in per))
D.to_pickle('old_daily.pkl')
