"""日盤：開盤到 t 的走勢，和 t 到收盤的走勢，相關多少？依規則狀態、年代。"""
from noise2 import *
P,Vw,ref,prev,atr,atrp,ok,LF,FL,Y=tx_panel('day'); M=states(Y); cl=P[:,298]; pc=np.r_[np.nan,cl[:-1]]
ok&=np.isfinite(cl)&np.isfinite(pc)
def tt(x,y,m):
    q=m&ok&np.isfinite(x)&np.isfinite(y); x,y=x[q],y[q]; x=np.clip(x,-3,3); y=np.clip(y,-3,3); r=np.corrcoef(x,y)[0,1]; return '%+.2f(%+.1f)'%(r,r*np.sqrt((len(x)-2)/(1-r*r)))
cols=['舊季線下','舊季線上','空手_15to18','空手_18to22','空手_22to26','空手','抱0050','有部位','季線下全部','季線上全部']
rows={}
for k,t in((29,'09:15'),(44,'09:30'),(74,'10:00'),(104,'10:30'),(134,'11:00'),(194,'12:00'),(254,'13:00')):
    p=P[:,k]; y=(cl-p)/atr
    rows[f'{t} 開盤到此→收盤']=[tt((p-ref)/atr,y,M[c]) for c in cols]
    rows[f'{t} 夜收到此→收盤']=[tt((p-prev)/atr,y,M[c]) for c in cols]
    rows[f'{t} 昨日盤收到此→收盤']=[tt((p-pc)/atr,y,M[c]) for c in cols]
rows['跳空(夜收→開)→收盤']=[tt((ref-prev)/atr,(cl-ref)/atr,M[c]) for c in cols]
rows['夜盤(昨收→夜收)→日盤']=[tt((prev-pc)/atr,(cl-ref)/atr,M[c]) for c in cols]
rows['昨天日盤→今天日盤']=[tt(np.r_[np.nan,((cl-ref)/atr)[:-1]],(cl-ref)/atr,M[c]) for c in cols]
print('相關係數(t值)'); print(pd.DataFrame(rows,index=cols).T.to_string()); print({c:int((M[c]&ok).sum()) for c in cols})
