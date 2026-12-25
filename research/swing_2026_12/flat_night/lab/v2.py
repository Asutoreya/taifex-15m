"""獨立重算：夜盤單。時間用 America/New_York 時區換算；停損逐分鐘用 K 棒高低，跳空過停損用開盤價。"""
import numpy as np, pandas as pd, json
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
TPE,NY=ZoneInfo('Asia/Taipei'),ZoneInfo('America/New_York')
z=np.load('/home/claude/work/tech/tx1m.npz',allow_pickle=True); dates=[str(x) for x in z['dates']]
df=pd.DataFrame({k:z[k] for k in('day','ses','key','o','h','l','c')})
D=df[df.ses==1].groupby('day').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')).reindex(range(len(dates)))
pc=D.c.shift(1); tr=np.maximum(D.h,pc)-np.minimum(D.l,pc); atr=tr.rolling(20).mean().shift(1)
S={}
for g in('old','new'): S.update(json.load(open(f'/home/claude/work/state_{g}.json')))
nights={k:g.reset_index(drop=True) for k,g in df[df.ses==0].groupby('day')}; days={k:g for k,g in df[df.ses==1].groupby('day')}
def usopen_key(d0):
    """d0＝夜盤開始那天（日曆日）；回傳美股開盤在夜盤 key（0＝半夜 12 點，負數＝前一晚）"""
    t=datetime(d0.year,d0.month,d0.day,9,30,tzinfo=NY).astimezone(TPE); base=datetime(d0.year,d0.month,d0.day,tzinfo=TPE)+timedelta(days=1); return int((t-base).total_seconds()//60)
T=[]
for i in range(1,len(dates)):
    d=dates[i]; s=S.get(d); p=S.get(dates[i-1])
    if s is None or s[0]!='flat' or s[2] or i not in nights or not np.isfinite(atr[i]): continue
    if p is not None and p[0] in('long','post','short'): continue      # 前一晚還抱著
    a=date.fromisoformat(dates[i-1]); 
    if (date.fromisoformat(d)-a).days!=1: continue                      # 只做隔天有開盤的（週一～四晚上）
    k0=usopen_key(a); n=nights[i]; q=n[n.key>=k0+1]; 
    if q.empty: continue
    o0=q.o.iloc[0]; w=n[n.key>=k0+30]
    if w.empty: continue
    c30=w.c.iloc[0]; x=(c30-o0)/atr[i]
    if abs(x)<=.15: continue
    j=w.index[0]+1; 
    if j>=len(n): continue
    sd=1 if x>0 else -1; e=n.o[j]; st=e-sd*.75*atr[i]; out=None
    path=[(n.o[m],n.h[m],n.l[m]) for m in range(j,len(n))]; first=True
    for o,h,l in path:
        if not first and (o-st)*sd<=0: out=o; break
        if ((l if sd>0 else h)-st)*sd<=0: out=st; break
        first=False
    why='停損'
    if out is None: b=days[i].iloc[0]; out=b.c if 1 else b.o; why='08:45'      # 08:45～08:46 這根的收盤（保守）
    r=sd*(out/e-1)-.00025; T.append((d,sd,e,out,why,r,r*e/atr[i],b.o if why!='停損' else np.nan))
t=pd.DataFrame(T,columns=['日','向','進','出','因','報酬','ATR','開盤價']); t['ATR開']=np.where(t.因=='停損',t.ATR,(t.向*(t.開盤價/t.進-1)-.00025)*t.進/np.array([atr[dates.index(d)] for d in t.日]))
x=t.ATR; print('筆',len(t),'每筆 %.3f 勝率 %.1f%% t %.2f 停損 %.0f%%'%(x.mean(),(x>0).mean()*100,x.mean()/x.std()*len(x)**.5,(t.因=='停損').mean()*100),'｜改用 08:45 開盤價出：%.3f'%t.ATR開.mean()); print(t.groupby(t.日.str[:4]).ATR.agg(['sum','count']).round(2).T.to_string()); t.to_csv('night_trades.csv',index=False)
print(t.tail(12).round(4).to_string())
