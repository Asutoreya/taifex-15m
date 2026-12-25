"""公開申購抽籤：一個人（一個身分證）每檔申購一次的真實期望值。
每筆 EV＝中籤率 ×〔(賣價−承銷價)×股數 − 50 元 − 賣出稅費 0.3%＋0.1425%〕− 20 元。賣價先用申購截止日市價，再打折（撥券日通常晚 5～8 個交易日）。"""
import sys,pandas as pd,numpy as np
d=pd.read_csv(sys.argv[1],encoding='utf-8-sig',dtype=str); n=lambda s: pd.to_numeric(s.astype(str).str.replace(',',''),errors='coerce'); ce=lambda s: pd.to_datetime((s.str[:3].astype(int)+1911).astype(str)+s.str[3:],errors='coerce')
d['draw']=ce(d['抽籤日期']); d['end']=ce(d['申購結束日']); d['give']=ce(d['撥券日期(上市、上櫃日期)']); d['p']=n(d['中籤率(%)'])/100; d['off']=n(d['實際承銷價(元)']); d['sh']=n(d['申購股數']); d['px']=n(d['申購結束日市價']); d['app']=n(d['總合格件']); d['y']=d.draw.dt.year
x=d[(d.p>0)&(d.app>0)&d.off.notna()&d.px.notna()&d['取消公開抽籤'].isna()].copy(); print('全部',len(d),'可用',len(x),'期間',x.draw.min().date(),x.draw.max().date(),'｜截止到撥券日 中位 %d 天'%(x.give-x.end).dt.days.median())
x['prem']=x.px/x.off-1; x['cap']=x.off*x.sh
def ev(z,h): P=z.px*(1-h); return z.p*((P-z.off)*z.sh-50-P*z.sh*.004425)-20
print('溢價 中位 %.1f%%、中籤率 中位 %.2f%%、每件要的本金 中位 %.0f、90%% 分位 %.0f'%(100*x.prem.median(),100*x.p.median(),x.cap.median(),x.cap.quantile(.9)))
yrs=(x.draw.max()-x.draw.min()).days/365.25; print('年數 %.2f'%yrs)
for lo in (0,.05,.1,.2,.3,.5):
    z=x[x.prem>=lo]; print('溢價≥%3.0f%%：每年 %3.0f 檔、每年期望中 %.2f 張｜每年期望值（元）'%(lo*100,len(z)/yrs,z.p.sum()/yrs),' '.join('市價打 %3.0f%%：%6.0f'%(100-h*100,ev(z,h).sum()/yrs) for h in (0,.05,.1,.2)),'｜手續費每年 %.0f'%(20*len(z)/yrs))
z=x[x.prem>=.1]; print('\n逐年（溢價≥10%，市價打 90%）'); 
for y,g in z.groupby('y'): print(int(y),len(g),'檔 期望中 %.2f 張 EV %6.0f 元、平均溢價 %.0f%%、中籤率平均 %.2f%%'%(g.p.sum(),ev(g,.1).sum(),100*g.prem.mean(),100*g.p.mean()))
# 本金上限 & 同時占用
for cap in (50000,100000,200000,400000):
    g=z[z.cap<=cap]; print('每件本金 ≤%6d：每年 %3.0f 檔 EV %6.0f 元（打 90%%）'%(cap,len(g)/yrs,ev(g,.1).sum()/yrs))
# 本金占用：扣款日＝截止日次一營業日，退款＝抽籤後約 1～2 營業日 → 用 end+1 ～ draw+2 天
days=pd.date_range(z.end.min(),z.draw.max()); occ=np.zeros(len(days)); i0=days.get_indexer(z.end+pd.Timedelta(days=1)); i1=days.get_indexer(z.draw+pd.Timedelta(days=2)); 
for a,b,c in zip(i0,i1,z.cap): occ[a:(b if b>0 else len(days))+1]+=c
print('同時占用本金：平均 %.0f、95%% 分位 %.0f、最大 %.0f'%(occ.mean(),np.quantile(occ,.95),occ.max()))
rng=np.random.default_rng(0); sim=[]
g=z.copy(); P=g.px*.9; pay=((P-g.off)*g.sh-50-P*g.sh*.004425).values; W=rng.random((20000,len(g)))<g.p.values; tot=(W*pay).sum(1)-20*len(g); wins=W.sum(1)
print('6.7 年一個人的模擬：總賺 中位 %.0f、5%% %.0f、95%% %.0f；換成每年 中位 %.0f；賠錢機率 %.0f%%；中籤張數中位 %d'%(np.median(tot),np.quantile(tot,.05),np.quantile(tot,.95),np.median(tot)/yrs,100*(tot<0).mean(),np.median(wins)))
one=[]; 
for y,gg in g.groupby('y'):
    k=g.y.values==y; one.append((W[:,k]*pay[k]).sum(1)-20*k.sum())
one=np.array(one[:-1]); print('單一年：賠錢的機率 %.0f%%、中位 %.0f、平均 %.0f'%(100*(one<0).mean(),np.median(one),one.mean()))
x['ev90']=ev(x,.1); print(x.sort_values('ev90',ascending=False)[['抽籤日期','證券名稱','發行市場','off','px','sh','p','cap','ev90']].head(12).to_string(index=False))
# 中籤率 vs 溢價
q=pd.cut(x.prem,[-1,0,.1,.2,.3,.5,1,9]); print(x.groupby(q).agg(n=('p','size'),p=('p','mean'),ev=('ev90','mean'),cap=('cap','median')).round(4).to_string())
