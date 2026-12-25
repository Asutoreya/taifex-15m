"""空手期投資組合：現金、早盤單、夜盤單、避險三腳（波動 10%）單獨和合併：只算完全空手的日子。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *; import hedge1 as h1
sd=st.set_index('date'); f=(sd.state=='flat')&(sd.busy==0); FD=[d for d in sd.index[f]]; I=np.array([DIX[d] for d in FD]); yrs=11.53
def ser(kind,k=.02,sl=.75,hair=0.):
    y=np.zeros(ND)
    if kind=='g': r,s,x,_=gap10(mask=FLAT,sl=sl)
    else: r,s,x,_=night(mask=NF,sl=sl)
    y[r]+=k*(x-hair*x.mean())/sl; return y
hd=h1.sleeve()['2015':].sum(axis=1); hd=hd.reindex(pd.to_datetime(FD)).fillna(0).values
def s(y): v=np.cumprod(1+y); n=np.count_nonzero(y); return '每年%+5.2f%% 夏普(日曆年)%5.2f 夏普(只算空手日)%5.2f 回檔%6.1f%% 最差一天%5.1f%%'%(y.sum()/yrs*100,y.sum()/yrs/(y.std()*(len(y)/yrs)**.5),y.mean()/y.std()*245**.5,(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100,y.min()*100)
# 夜盤單的損益記在「隔天」，隔天可能不是空手日，所以整條序列一起算再只留有交易的日子
G=ser('g'); N=ser('n'); allI=np.array([DIX[d] for d in sd.index if d in DIX]); flatlike=np.zeros(ND,bool); flatlike[I]=True; flatlike|=(N!=0); J=np.flatnonzero(flatlike); HD=np.zeros(ND); HD[I]=hd
print('空手日',len(I),'含夜盤隔天',len(J))
for lab,y in (('早盤單 2%',G),('夜盤單 2%',N),('兩個短單',G+N),('避險三腳 波動10%',HD),('兩短單＋三腳',G+N+HD),('兩短單 3%',1.5*(G+N)),('兩短單 3%＋三腳',1.5*(G+N)+HD)): print(lab.ljust(14,'　'),s(y[J]))
Yr=pd.DataFrame({'早盤':G[allI],'夜盤':N[allI],'三腳':HD[allI]},index=[DATES[i][:4] for i in allI]).groupby(level=0).sum()*100; Yr['合計']=Yr.sum(axis=1); print(Yr.round(1).T.to_string())
print('相關',np.corrcoef([G[J],N[J],HD[J]]).round(2).tolist())
