"""早盤單、夜盤單的每筆 ATR，依波動（ATR%、VIX）、季線、跳空大小分組；用全部日子（2011 起／2017 起）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
v=pd.read_csv('/home/user/taifex-15m/data/vix_1d.csv'); v=pd.Series(v.close.values,index=pd.to_datetime(v[v.columns[0]])); VX=v.reindex(pd.to_datetime(PREVD),method='ffill').values   # 台股前一個交易日那天的美股收盤（當天 08:45 前已知）
old=pd.read_csv(S+'world/yahoo_us/y_us_vix.csv',parse_dates=['date']).set_index('date').close; w=pd.concat([old[old.index<v.index[0]],v]); w=w[~w.index.duplicated()].sort_index(); VX=w.reindex(pd.to_datetime(PREVD),method='ffill').values
VN=pd.Series(VX).shift(0).values; AP=PA/PC*100
def grp(lab,r,x):
    ap,vx,bl=AP[r],VX[r],BELOW[r]; t=lambda m:'%4d %+.3f t%4.1f'%(m.sum(),x[m].mean(),tstat(x[m])) if m.sum()>4 else '  -'
    q=np.nanpercentile(ap,[33,67]); print(lab,'全部',t(np.ones(len(r),bool)),'｜季線下',t(bl),'｜季線上',t(~bl)); print('   ATR%% 低(<%.2f)'%q[0],t(ap<q[0]),'中',t((ap>=q[0])&(ap<q[1])),'高(≥%.2f)'%q[1],t(ap>=q[1]),'≥2%',t(ap>=2)); print('   VIX <15',t(vx<15),'15-20',t((vx>=15)&(vx<20)),'20-25',t((vx>=20)&(vx<25)),'≥25',t(vx>=25)); print('   季線下×高ATR',t(bl&(ap>=q[1])),'季線下×低中ATR',t(bl&(ap<q[1])),'季線上×高ATR',t(~bl&(ap>=q[1])))
for lab,m in (('早盤 2011起',ok),('早盤 2015/6起',ok&np.array([d>='2015-06-15' for d in DATES])),('早盤 無台指部位',NOPOS)): r,s,x,_=gap10(mask=m); grp(lab,r,x); 
r,s,x,_=gap10(mask=ok); gg=abs(g[r]); print('跳空大小 .2-.3 .3-.5 .5-.8 >.8：',[ '%d %+.3f t%.1f'%(m.sum(),x[m].mean(),tstat(x[m])) for m in ((gg<.3),(gg>=.3)&(gg<.5),(gg>=.5)&(gg<.8),gg>=.8)]); print('多空：',[ '%d %+.3f t%.1f'%(m.sum(),x[m].mean(),tstat(x[m])) for m in (s>0,s<0)])
for lab,m in (('夜盤 全部',None),('夜盤 空手',NF)): r,s,x,_=night(mask=m); grp(lab,r,x)
r,s,x,_=night(); print('多空：',[ '%d %+.3f t%.1f'%(m.sum(),x[m].mean(),tstat(x[m])) for m in (s>0,s<0)])
