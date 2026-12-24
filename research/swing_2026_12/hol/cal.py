"""週五／連假／美股休市：共用的日曆分類。每個台股交易日 d（前一個交易日 p）：
g＝隔幾天（1 平日、3 週末、≥4 連假）；nus＝p 收盤後到 d 開盤前，美股開了幾場（正常 1 場）；early＝其中有沒有提早收盤（13:00）；
exp＝這段期間的平日數（台美都沒放假時的場數）。gn／usn＝d 收盤後到下一個交易日的同樣資料（買進當天看這個）。"""
import sys, os, datetime as dt; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','regime'))
from base import *
CA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','_cache','')
DT=lambda s: dt.date.fromisoformat(s)
_spx=[r['date'] for r in csv.DictReader(open(W+'yahoo_us/y_us_spx.csv'))] if os.path.exists(W+'yahoo_us/y_us_spx.csv') else []
USD_=sorted(set(_spx)|set(SPX)); USS=set(USD_)
def early_closes():
    """NYSE 13:00 提早收盤：感恩節隔天、7/3（7/4 在週二～週五）、12/24（12/25 在週二～週五）。"""
    out=set()
    for y in range(1998,2028):
        nov=dt.date(y,11,1); th=nov+dt.timedelta((3-nov.weekday())%7+21); out.add((th+dt.timedelta(1)).isoformat())
        if dt.date(y,7,4).weekday() in (1,2,3,4): out.add(f'{y}-07-03')
        if dt.date(y,12,25).weekday() in (1,2,3,4): out.add(f'{y}-12-24')
    return {d for d in out if d in USS or d>max(USD_)}
EC=early_closes()
def between(p,d):
    """美股日期 u：p ≤ u ≤ d−1（u 那場在台北 u 晚上到 u+1 清晨）。"""
    a,b=DT(p),DT(d); ds=[(a+dt.timedelta(k)).isoformat() for k in range((b-a).days)]; wk=[x for x in ds if DT(x).weekday()<5]; return (b-a).days,sum(x in USS for x in ds),any(x in EC for x in ds),len(wk)
D_=[b['d'] for b in TXS]; IX={d:i for i,d in enumerate(D_)}; G=np.zeros(len(D_),int); NU=np.zeros(len(D_),int); EA=np.zeros(len(D_),bool); EXP=np.zeros(len(D_),int)
for i in range(1,len(D_)): G[i],NU[i],EA[i],EXP[i]=between(D_[i-1],D_[i])
def cat(i):
    """第 i 天開盤前那段的分類。"""
    g,n,e=G[i],NU[i],EXP[i]
    if g==1: return '平日' if n==1 and not EA[i] else '平日·美股提早收' if n==1 else '平日·美股休市'
    if g==3 and e==1: return '週末' if n==1 and not EA[i] else '週末·美股提早收' if n==1 else '週末·美股也休'
    if g==2 or g==3: return '平日放假·美股照開' if n>=e else '平日放假·美股也休'
    return ('長連假(4~5天)' if g<=5 else '長連假(6天以上)')+('·美股照開' if n>=e else '·美股也有休')
CT=np.array(['']+[cat(i) for i in range(1,len(D_))])
o,h,l,c=(np.array([b[k] for b in TXS],float) for k in 'ohlc'); at=np.array([b['atr'] or np.nan for b in TXS],float); WD=np.array([DT(d).weekday() for d in D_])
t_=lambda v:v.mean()/v.std(ddof=1)*len(v)**.5 if len(v)>3 else np.nan
if __name__=='__main__':
    print(D_[0],D_[-1],len(D_),'美股',USD_[0],USD_[-1]); from collections import Counter; print(Counter(CT))
    print('最近的提早收盤',sorted(EC)[-8:])
