from final1 import *
import us_grid as UG
z=np.load('nas26.npz'); ud=pd.DatetimeIndex(pd.read_pickle('nas26_d.pkl')); P=z['P']; r_,x=UG.sim(P,z['Op'],z['atr'],z['good'],30,.15,.75,0.,387,.00015); a=np.asarray(ud)<np.datetime64('2020-06-01')
def tt(x): x=x[np.isfinite(x)]; return '%+.3f/%2.0f%%/t%.1f/n%d'%(x.mean(),(x>0).mean()*100,x.mean()/x.std()*len(x)**.5,len(x))
print('那斯達克 30 分 0.15：季線下 16-20/5',tt(x[(z['tu']==0)&a]),'20/6後',tt(x[(z['tu']==0)&~a]),'｜季線上 20/6後',tt(x[(z['tu']==1)&~a]),'｜完全空手 全',tt(x[z['fl']]),'20/6後',tt(x[z['fl']&~a]),'抱0050',tt(x[z['et']]),'有台指',tt(x[z['fu']]))
dN,xN,rN,RN=nt(.75); dN5,xN5,rN5,RN5=nt(.5); dA,RA=gap_trades(NF); xA=ret(RA)/AP[dA]; dA5,RA5=gap_trades(NF,sl=.5); xA5=ret(RA5)/AP[dA5]
g,_=daily_tr(dA,RA,.02); n_,_=daily_tr(dN,RN,.02); Y=pd.DataFrame({'早盤':g,'夜盤':n_}).groupby(ix.year).sum()['2015':].mul(100).round(1) if False else pd.DataFrame({'早盤':g,'夜盤':n_}); Y=Y[Y.index>='2015-06-15']; T=Y.groupby(Y.index.year).sum().mul(100).round(1); T['合計']=T.sum(axis=1); print(T.T.to_string())
f=F[dA]; print('早盤 完全空手',tt(xA[f]),'抱0050',tt(xA[~f]),'全部',tt(xA),'｜0.5 停損 全部',tt(xA5)); print('夜盤 .75',tt(xN),'.5',tt(xN5))
c=(Y.早盤+Y.夜盤); v=np.cumprod(1+c); print('兩招合計單獨：年%.1f%% 夏普%.2f 回檔%.1f%%；最差一天%.1f%%；同一天兩招都停損 %d 次'%(c.mean()*25200,c.mean()/c.std()*252**.5,(v/v.cummax()-1).min()*100,c.min()*100,((Y.早盤<-.015)&(Y.夜盤<-.015)).sum()),'最差月%.1f%%'%(c.groupby(c.index.to_period('M')).sum().min()*100))
print('賺錢的年份 早盤',(T.早盤>0).sum(),'/',len(T),'夜盤',(T.夜盤>0).sum(),'合計',(T.合計>0).sum())
yrs=(pd.Timestamp('2026-12-24')-pd.Timestamp('2015-06-15')).days/365.25; print('早盤 一年 %.1f 次、其中完全空手 %.1f 次；夜盤 %.1f 次'%(len(dA)/yrs,f.sum()/yrs,len(dN)/((pd.Timestamp('2026-12-24')-pd.Timestamp('2017-05-16')).days/365.25)))
s=ST; print('天數',int(s.flat.sum()),int(s.etf.sum()),int(s.fut.sum()),len(s))
