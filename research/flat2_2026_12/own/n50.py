"""夜盤單放到『抱 0050 的晚上』：用線上的狀態判斷（隔天 08:45 沒有台指進場、隔天仍抱 0050），逐年、和 0050 隔夜損益的相關、疊上去的效果。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
f0=pd.read_csv(PK+'free.csv').set_index('date'); st=pd.read_csv(PK+'state.csv').set_index('date'); D=list(st.index); nx={}
M=np.zeros(ND,bool); W=np.zeros(ND)
for d,r in f0.iterrows():
    e=r.eve
    if d not in DIX or e not in st.index or d not in st.index: continue
    if st.state[e]=='0050' and st.state[d]=='0050' and r.nextcal and r.usopen: M[DIX[d]]=True; W[DIX[d]]=st.w0050[e]
g=lambda x:'%4d筆 勝%4.1f%% %+.3f t%4.1f 合計%+.1f 回落%.1f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x),x.sum(),(np.cumsum(x)-np.maximum.accumulate(np.r_[0,np.cumsum(x)])[1:]).min())
print('符合的晚上',M.sum())
for sl in (.75,.5):
    r,s,x,*_=night(mask=M,sl=sl); y=YR[r]; print('停損',sl,g(x),'｜做多',g(x[s>0]),'｜做空',g(x[s<0])); print('  逐年',{int(k):(len(v),round(v.sum(),1)) for k,v in pd.Series(x).groupby(y)})
for th in (.1,.15,.2,.25): print('門檻',th,' '.join('%d分 %s'%(mm,g(night(th=th,mm=mm,mask=M)[2])) for mm in (15,30,45,60)))
