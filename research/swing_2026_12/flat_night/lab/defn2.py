"""現有『抱 0050／完全空手』的切法好不好：沒有台指部位的日子，用不同均線天數切，看切上面和切下面的台指報酬（前一天收盤決定、開盤到開盤）。"""
import json,numpy as np,pandas as pd,csv
from masks import tw_ma
z=np.load('/home/claude/work/tech/tx1m.npz',allow_pickle=True); dates=[str(x) for x in z['dates']]; df=pd.DataFrame({k:z[k] for k in('day','ses','o','c')}); D=df[df.ses==1].groupby('day').agg(o=('o','first'),c=('c','last')); D.index=pd.to_datetime([dates[i] for i in D.index])
S={}
for g in('old','new'): S.update(json.load(open(f'/home/claude/work/state_{g}.json')))
oo=(D.o.shift(-1)/D.o-1); nf=pd.Series({pd.Timestamp(d):(s[0] in('flat','0050') and not s[2]) for d,s in S.items()}).reindex(D.index).fillna(False).astype(bool); cl=D.c
sh=lambda x:x.mean()/x.std()*252**.5 if len(x)>20 else np.nan
rows=[]
for n in(10,20,40,50,60,80,100,120,150,200,250):
    up=(cl>cl.rolling(n).mean()).shift(1).fillna(False).astype(bool); R=[n]
    for a,b in(('2015-06-15','2018-08-08'),('2018-08-09','2026-12-24'),('2015-06-15','2026-12-24')):
        m=nf&(D.index>=a)&(D.index<=b); u=oo[m&up].dropna(); v=oo[m&~up].dropna(); R+=[len(u),u.mean()*25200,sh(u),v.mean()*25200,sh(v)]
    m=(D.index<'2015-06-15'); u=oo[m&up].dropna(); v=oo[m&~up].dropna(); R+=[sh(u),sh(v)]; rows.append(R)
c=['均線']+[f'{p}{q}' for p in('15-18 ','18-26 ','全期 ') for q in('上天數','上年%','上夏普','下年%','下夏普')]+['11-15上夏普(全部日子)','11-15下夏普']; pd.set_option('display.width',250); pd.set_option('display.unicode.east_asian_width',True); print(pd.DataFrame(rows,columns=c).round(2).to_string())
# 長期：1998～2015（加權，全部日子）
t,_=tw_ma(60); r=t.pct_change().shift(-1); 
for n in(20,40,60,80,100,120,200):
    up=(t>t.rolling(n).mean()); o=[]
    for a,b in(('1998','2004'),('2005','2010'),('2011','2018-08'),('2018-08','2026')): m=(t.index>=a)&(t.index<=b); o.append('%s-%s 上%.2f 下%.2f'%(a,b,sh(r[m&up].dropna()),sh(r[m&~up].dropna())))
    print(n,'日線',' ｜'.join(o))
