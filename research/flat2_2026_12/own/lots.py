"""小帳戶整數口：指數 38,300 點、歷史上每筆交易當天的 ATR%，2% 上限時實際冒的險是多少；無條件捨去 vs 四捨五入（上限 3%）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
AP=PA/PC; G75,G50=gap10(mask=NOPOS,sl=.75),gap10(mask=NOPOS,sl=.5); N75,N50=night(mask=NF,sl=.75),night(mask=NF,sl=.5); IDX=38300.; yrs=11.53
def sim(cap,mode,lim=.02,hi=None):
    tot=0; rk=[]; n=0; sk=0; pl=[]
    for A,B in ((G75,G50),(N75,N50)):
        for r,x75,x50 in zip(A[0],A[2],B[2]):
            atr=AP[r]*IDX*10; L=cap*(hi if hi and AP[r]>=.015 else lim)
            if mode=='floor': q=int(L/(.75*atr)); sl,x=(.75,x75) if q>=1 else (.5,x50); q=q or int(L/(.5*atr))
            else: q=int(L/(.75*atr)+.5); sl,x=.75,x75; 
            if mode!='floor' and q*sl*atr>1.5*L: q=0
            if q<1: sk+=1; continue
            rk.append(q*sl*atr/cap); pl.append((r,q*x*atr/cap))
    p=pd.Series([v for _,v in pl],index=[a for a,_ in pl]).groupby(level=0).sum().sort_index(); e=p.cumsum(); dd=(e-np.maximum.accumulate(np.r_[0,e.values])[1:]).min()
    return '平均冒險 %.2f%% 沒做到 %3d 筆 每年 %+.1f%%（約 %+.1f 萬）回檔 %.1f%%'%(np.mean(rk)*100,sk,p.sum()/yrs*100,p.sum()/yrs*cap/1e4,dd*100)
for cap in (3e5,4e5,5e5,6e5,8e5,1e6,1.5e6): print('%3d 萬'%(cap/1e4),'現在(捨去 2%)',sim(cap,'floor'),'｜四捨五入 2%',sim(cap,'round'),'｜捨去 3%',sim(cap,'floor',.03),'｜高波動3%、其他1.5% 四捨五入',sim(cap,'round',.015,.03))
