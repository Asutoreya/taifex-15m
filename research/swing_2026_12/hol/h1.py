from cal import *
P=100*(o[1:]/c[:-1]-1); a=at[:-1]; gA=(o[1:]-c[:-1])/a; dA=(c[1:]-o[1:])/a; ct=CT[1:]; yr=np.array([int(d[:4]) for d in D_[1:]])
def row(lab,m,x=gA):
    v=x[m&np.isfinite(x)]; q=P[m&np.isfinite(P)]; 
    if len(v)<4: return
    print('%-22s %5d次 平均%+.3f t%4.1f 標準差%.2f ｜|跳空|平均%.2f ATR 最差5%%%+.2f 最差1%%%+.2f 最差%+.2f ｜往下>1ATR %.1f%% 往下>3%% %.2f%% ｜當天開盤到收盤%+.3f t%4.1f'%(lab,len(v),v.mean(),t_(v),v.std(),abs(v).mean(),np.percentile(v,5),np.percentile(v,1),v.min(),100*(v<-1).mean(),100*(q<-3).mean(),dA[m&np.isfinite(dA)].mean(),t_(dA[m&np.isfinite(dA)])))
for nm,per in (('1998～2026',yr>0),('2011～2026',yr>=2011),('2018～2026',yr>=2018)):
    print('\n==',nm,'開盤跳空（昨收→今開，ATR20 為單位）')
    for k in ('平日','平日·美股提早收','平日·美股休市','週末','週末·美股提早收','週末·美股也休','平日放假·美股照開','平日放假·美股也休','長連假(4~5天)·美股照開','長連假(4~5天)·美股也有休','長連假(6天以上)·美股照開','長連假(6天以上)·美股也有休'): row(k,(ct==k)&per)
    row('≥4 天全部',(G[1:]>=4)&per); row('≥6 天全部',(G[1:]>=6)&per)
    row('美股沒開(n=0)',(NU[1:]==0)&per); row('美股多開(n≥2)',(NU[1:]>=2)&per)
# 和「美股開了幾場」的關係
print('\n跳空的標準差（ATR）依美股場數'); 
for n in range(0,9): m=NU[1:]==n; print(n,'場',m.sum(),'標準差 %.2f'%np.nanstd(gA[m]) if m.sum()>3 else '', '√場數比例 %.2f'%(np.nanstd(gA[m])/np.nanstd(gA[NU[1:]==1])) if m.sum()>3 else '')
