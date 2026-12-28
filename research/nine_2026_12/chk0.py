from base9 import *
r=lambda a,b:(a-b)/A
m=ok&np.isfinite(IO)&np.isfinite(P900)&(np.array(DATES)>='2020-03-02')
u=ap*IP
q=lambda x:'中位 %.3f 平均 %.3f 90%% %.3f'%(np.nanmedian(abs(x[m])),np.nanmean(abs(x[m])),np.nanpercentile(abs(x[m]),90))
print(DATES[np.flatnonzero(m)[0]],DATES[np.flatnonzero(m)[-1]],m.sum())
print('|08:45−05:00|',q(r(P845,REF))); print('|09:00−08:45|',q(r(P900,P845))); print('|10:00−09:00|',q(r(px(600),P900)))
print('|加權開盤−昨收|',q((IO-IP)/u),'｜09:01',q((I1-IP)/u)); f=(P900-PC)/PC; g=IO/IP-1; g1=I1/IP-1
print('加權第一筆反映了期貨 09:00 漲跌（對昨天日盤收盤）的幾成：斜率',np.polyfit(f[m],g[m],1)[0].round(2),'09:01',np.polyfit(f[m],g1[m],1)[0].round(2))
from collections import Counter
b=Counter(np.where(abs(r(P845,REF)[m])<=.2,'08:45 沒跳','有跳')); print(b); i=m&(abs(r(P845,REF))<=.2); print('08:45 沒跳的日子裡，09:00 離 05:00 超過 0.2 ATR 的比例',np.mean(abs(r(P900,REF)[i])>.2).round(3),'；加權 09:01 對昨收 >0.2 ATR',np.nanmean(abs((I1-IP)/u)[i]>.2).round(3))
print(ok.sum(),NOPOS[ok].sum())
