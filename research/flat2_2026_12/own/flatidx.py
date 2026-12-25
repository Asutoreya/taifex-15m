"""空手的那些天如果改成抱大盤會怎樣：不同起訖算法（收盤→收盤、開盤→開盤、含不含進出場那天的跳空），台指期與加權指數，兩段分開。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
s=pd.read_csv(PK+'state.csv'); L='/home/user/taifex-15m/data/'; W='/tmp/claude-0/s/639170154110/scratchpad/world/yahoo_tw/y_twii.csv'
t=pd.read_csv(W,parse_dates=['date']).set_index('date').close.dropna(); live=pd.read_csv(L+'twii_1d.csv',parse_dates=['time']).set_index('time').close; t=pd.concat([t[t.index<live.index[0]],live]); t=t[~t.index.duplicated()]
F=[d for d,x,b in zip(s.date,s.state,s.busy) if x=='flat' and b==0]; i=np.array([DIX[d] for d in F]); i=i[(i>0)&(i<ND-1)]
dts=np.array(DATES); cc=dC[i,298]/dC[i-1,298]-1; oo=day_o[i+1]/day_o[i]-1; r=t.pct_change(); tw=r.reindex(pd.to_datetime(dts[i])).values; oc=dC[i,298]/day_o[i]-1
def f(x): x=np.asarray(x,float); x=x[np.isfinite(x)]; return '%4d天 合計%+6.1f%% 夏普%+.2f'%(len(x),x.sum()*100,x.mean()/x.std()*245**.5)
new=dts[i]>='2018-08-09'
for n,x in (('台指 收→收',cc),('台指 開→隔天開（規則真的能做到的）',oo),('台指 只有日盤',oc),('加權 收→收',tw)): print(n,f(x),'｜2018/8 前',f(x[~new]),'｜後',f(x[new]))
