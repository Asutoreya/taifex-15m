"""加權第一筆跳空（X1）搬到 2011～2018（沒看過的資料）。加權日K 開盤價＝Yahoo ^TWII（YTWII 指到 json），先和 1 分K 第一筆比對；10:00 的加權用期貨漲幅推估（昨收 × 期貨 10:00÷昨天 13:30 的期貨），先看 2019～2026 推估訊號和真訊號差多少。"""
from base9 import *
import datetime as dt
r=json.load(open(os.environ['YTWII']))['chart']['result'][0]; q=r['indicators']['quote'][0]; Y={dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d'):(o,c) for t,o,c in zip(r['timestamp'],q['open'],q['close']) if o and c}
YO=np.array([Y.get(d,(np.nan,))[0] for d in DATES],float); YC=np.array([Y.get(d,(0,np.nan))[1] for d in DATES],float); YP=np.r_[np.nan,YC[:-1]]
m=ok&np.isfinite(IO)&np.isfinite(YO); e=abs(YO/IO-1); print('Yahoo 有的日子（2011 起）%d/%d'%(np.isfinite(YO[ok]).sum(),ok.sum()),'｜和 1 分K 第一筆差 <0.02%% 的比例 %.1f%%，中位差 %.4f%%'%(100*np.mean(e[m]<2e-4),100*np.median(e[m])))
for y in range(2011,2027): w=ok&(YR==y)&np.isfinite(YO)&np.isfinite(YP); print(y,w.sum(),'開盤＝昨收的比例 %.2f'%np.mean(abs(YO[w]/YP[w]-1)<1e-6),'對期貨 09:00 漲跌的斜率 %.2f'%np.polyfit((P900/PC-1)[w],(YO/YP-1)[w],1)[0],end='｜')
print(); P10=px(600); u=ap*IP; I10=IC('10:00'); c1330=px(810); p1330=np.r_[np.nan,c1330[:-1]]; DV=np.array([0.]*ND)
# 換月那天昨天的期貨價已經按比例調整（eng 的價格是連續合約），直接相除就好
EST=YP*P10/p1330; a0=gapc(P845,REF,P10,.2); uy=ap*YP; new=ok&(a0==0)
print('推估的 10:00 加權和真的差 中位 %.3f%%'%(100*np.nanmedian(abs(EST/I10-1)[m])))
f=lambda s,mk:(lambda r:one(r[0],r[2]))(go(s,mask=mk)); old=YR<=2018
for t in (.1,.15,.2,.3):
    real=gapc(IO,IP,I10,t,u); x=gapc(YO,YP,EST,t,uy); print('θ%.2f'%t,'2019+ 同方向 %.0f%%'%(100*np.mean(x[m&(real!=0)]==real[m&(real!=0)])),'\n   2019+ 新的 真 %s｜推估 %s‖空手 真 %s｜推估 %s'%(f(real,new),f(x,new&~old&m),f(real,new&NOPOS),f(x,new&NOPOS&~old&m)),'\n   2011-18 新的 推估 %s｜空手（2015/6 起）%s｜不分新舊 %s'%(f(x,new&old),f(x,new&old&NOPOS),f(x,ok&old)))
