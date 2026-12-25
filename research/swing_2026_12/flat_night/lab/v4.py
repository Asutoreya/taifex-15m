import pandas as pd,numpy as np,json
t=pd.read_csv('night_trades.csv'); x=np.sort(t.ATR.values)[::-1]; print('全部 %.3f；拿掉最好 3 筆 %.3f、5 筆 %.3f；拿掉最差 5 筆 %.3f；中位 %.3f'%(x.mean(),x[3:].mean(),x[5:].mean(),x[:-5].mean(),np.median(x)))
rng=np.random.default_rng(1); b=np.array([rng.choice(t.ATR.values,len(t)).mean() for _ in range(20000)]); print('重抽 5/50/95%%：%s，≤0 的機率 %.3f'%(np.percentile(b,[5,50,95]).round(3),(b<=0).mean()))
t['atrp']=(t.報酬/t.ATR); t['組']=pd.qcut(t.atrp,3,labels=['低波動','中','高波動']); print(t.groupby('組').ATR.agg(['count','mean',lambda v:(v>0).mean()]).round(3).to_string()); print(t.groupby('組').atrp.agg(['min','max']).round(4).to_string())
hi=t[t.atrp>.02]; print('ATR>2%% 的日子：%d 筆 %.3f 勝率%.0f%%；ATR>3%%：%d 筆 %.3f'%(len(hi),hi.ATR.mean(),(hi.ATR>0).mean()*100,(t.atrp>.03).sum(),t[t.atrp>.03].ATR.mean()))
for s,n in((1,'做多'),(-1,'做空')): q=t[t.向==s].ATR; print(n,len(q),round(q.mean(),3),'勝率%.0f%%'%((q>0).mean()*100))
S={}
for g in('old','new'): S.update(json.load(open(f'/home/claude/work/state_{g}.json')))
from datetime import date
ds=sorted(S); el=[d for i,d in enumerate(ds) if i and d>='2017-05-16' and S[d][0]=='flat' and not S[d][2] and S[ds[i-1]][0] not in('long','post','short') and (date.fromisoformat(d)-date.fromisoformat(ds[i-1])).days==1]; yrs=(date(2026,12,24)-date(2017,5,16)).days/365.25; print('可做的晚上 %d 天＝一年 %.0f 天，出手 %d 次＝一年 %.1f 次'%(len(el),len(el)/yrs,len(t),len(t)/yrs))
t['年']=t.日.str[:4]; eq=t.ATR.cumsum(); print('最大回落 %.2f ATR，最多連賠'%((eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min()),max(len(list(g)) for k,g in __import__('itertools').groupby(t.ATR>0) if not k))
