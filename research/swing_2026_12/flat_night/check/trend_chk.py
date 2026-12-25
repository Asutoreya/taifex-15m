"""tools/spread.py 的避險三腳（殖利率版）和研究（10 年債期貨版）比對：全期績效、最近的方向和權重。"""
import sys,numpy as np,pandas as pd,math
sys.path.insert(0,'/home/claude/taifex-15m/tools'); sys.path.insert(0,'/home/claude/taifex-15m'); import spread
W='/home/claude/work/world/yahoo_us/'; rd=lambda f:pd.read_csv(W+f,parse_dates=['date']).set_index('date')
g,x,t=rd('y_us_gld.csv'),rd('y_fx_dxy.csv'),rd('y_us_tnx.csv'); 
def pos(c,inv):
    ma=c.rolling(100).mean(); ch=c.diff() if inv else c.pct_change(); sd=ch.ewm(span=40,min_periods=30).std(); on=(c<ma) if inv else (c>ma); w=(.10/3**.5)/(sd*252**.5); w=w if inv else w.clip(upper=3.); return (on*w).shift(1),ch,sd
R=[]
for c,inv,cost in((g.close,False,2e-4),(x.close,False,1e-4),(t.close,True,0)):
    p,ch,sd=pos(c.dropna(),inv); r=p*(-ch if inv else ch); r-=p.diff().abs().fillna(0)*(cost if not inv else .01*sd.mean()*0+.005); 
    if inv: r+=p.shift(0)*0      # 殖利率期貨沒有利差收入
    R.append(r)
D=pd.concat(R,axis=1).fillna(0)['2000':]; s=D.sum(axis=1); st=lambda r:'年化%.1f 夏普%.2f 回檔%.1f'%(((1+r).prod()**(252/len(r))-1)*100,r.mean()/r.std()*252**.5,((1+r).cumprod()/(1+r).cumprod().cummax()-1).min()*100)
print('三腳（殖利率期貨版）',st(s),'2005 起',st(s['2005':]),'2018/8 起',st(s['2018-08':])); print('各腳夏普',[round(D[c].mean()/D[c].std()*252**.5,2) for c in D],'只算殖利率',st(D.iloc[:,2]))
rows=lambda df:{d.strftime('%Y-%m-%d'):[a.open,a.high,a.low,a.close] for d,a in df.dropna(subset=['close']).iterrows()}
T=spread.trend({'gld':rows(g),'dxy':rows(x),'tnx':rows(t),'eur':{'2026-12-11':[1.15]*4}},33.0); print(T); print('100 萬各做',[spread.lots(l,1e6) for l in T['legs']],'200 萬',[spread.lots(l,2e6) for l in T['legs']])
p,ch,sd=pos(g.close.dropna(),False); print('黃金 pandas',p.iloc[-1],float(((.10/3**.5)/(sd*252**.5)).iloc[-1]))
i=rd('y_us_irx.csv').close.reindex(t.index).ffill(); y=t.close; p,ch,sd=pos(y.dropna(),True)
for dur in(8.,):
    car=((y-i)/dur/252).reindex(p.index); r=p*(-ch+car.shift(1))-p.diff().abs().fillna(0)*.005; print('美債腳加上持有利差（10年−3個月）÷久期：',st(r['2000':].fillna(0)))
    D2=D.copy(); D2.iloc[:,2]=r.reindex(D2.index).fillna(0); s2=D2.sum(axis=1); print('三腳',st(s2),'2005 起',st(s2['2005':]),'2018/8 起',st(s2['2018-08':]))
