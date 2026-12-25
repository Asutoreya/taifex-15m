"""I3 隔夜漂移（Boyarchenko-Larsen-Whelan 2021：標普期貨在歐洲開盤前後、尤其前一天大跌之後會漲，因為造市商把收盤接到的貨倒掉）→ 台指夜盤 15:00～17:30（歐洲開盤）做多，特別是當天日盤跌、或前晚美股跌。
真的的話：①跌越多越明顯 ②標普／日經 CFD 同一時段也有（2005～2020）③季線下（波動大）更明顯。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import fx as F
KN=np.array([d>='2017-05-16' for d in DATES]); an=np.arange(ND); q=ok&KN; PF=np.r_[False,FLAT[:-1]]; P5=np.r_[False,(NOPOS&~FLAT)[:-1]]
pday=np.r_[np.nan,((day_c-day_o)/PA)[:-1]]*np.r_[np.nan,PA[:-1]]/PA; pc2=np.r_[np.nan,((day_c-PC)/PA)[:-1]]     # 昨天（＝這段夜盤之前那個日盤）的漲跌
T=[('15:00',nO[:,0])]+[(f'{15+m//60}:{m%60:02d}',nC[:,m-1]) for m in (30,60,90,120,150,180,240,300,360)]+[('美開',nO[an,u])]
ST=(('全部',q),('季線下',q&~UP),('空手晚上',q&PF),('抱0050晚上',q&P5))
print('台指：從 15:00（開盤）做多到各時點（毛利，ATR；成本約 .025）')
for lab,c in (('不分',q),('日盤收跌 <−.5ATR',pc2<-.5),('日盤收跌 <−1ATR',pc2<-1),('日盤收漲 >.5ATR',pc2>.5)):
    for n,p in T[2:]:
        if n in('16:00','16:30','17:00','17:30','18:00','21:00','美開'): print('  ',lab,'15:00→'+n,' ｜ '.join(a_+' '+f(((p-nO[:,0])/PA)[m&c]) for a_,m in ST))
print('每 30 分鐘的平均（全部晚上／季線下／空手，毛 ATR）：')
bl=[0]+[30*k for k in range(1,28)]+[839]
for i in range(len(bl)-1):
    x=((nC[:,min(bl[i+1]-1,839)] if bl[i+1]<839 else nC[:,-1])-nO[:,bl[i]])/PA; h=(15*60+bl[i])%1440; print('   %02d:%02d'%(h//60,h%60),' ｜ '.join(a_+' '+f(x[m]) for a_,m in ST[:3]))
print('外國 CFD（2005～2020/5）：台北 15:00→16:00／17:30，前一天美股跌 >1ATR、跌>.5、全部（毛 ATR）')
D=pd.date_range('2006-01-02','2020-05-15',freq='B')
for k in ('SPX500_USD','NAS100_USD','JP225_USD','AU200_AUD','UK100_GBP','FR40_EUR'):
    X_=F.fx(k); P=lambda h,tz,o=0:F.pat(X_,F.tmin(D,h,tz,o),stale=30); c0=pd.Series(P(1600,'America/New_York',-1)); r=c0.diff(); atr=r.abs().rolling(20,min_periods=15).mean().shift(1)*1.45; mv=(r/atr).values; o_=[]
    for h0,h1 in ((1400,1500),(1500,1600),(1500,1730)):
        y=((P(h1,'Asia/Taipei')-P(h0,'Asia/Taipei'))/atr.values); o_.append(f'{h0}→{h1} 全 '+f(y)+' 跌>.5 '+f(y[mv<-.5])+' 跌>1 '+f(y[mv<-1])+' 漲>.5 '+f(y[mv>.5]))
    print('  ',k,' ｜ '.join(o_))
