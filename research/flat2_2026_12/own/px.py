"""共用：台指 1 分K 攤成 [交易日, 分鐘] 矩陣，快速測日內／隔夜單。
DAY session：分鐘 526～825 → 欄 0～299；NIGHT：−539～300 → 欄 0～839（0＝15:00~15:01 那一分鐘）。沒有成交的分鐘＝前一分鐘收盤（o=h=l=c）。
價格是往回調整後的（同一合約內等比例，所以報酬率和 ATR 比都對）。"""
import numpy as np, pandas as pd, os
from numba import njit
S='/tmp/claude-0/s/639170154110/scratchpad/'; PK=S+'w/pack/'
_c=S+'w/px_tx.npz'
def _dense(day,key,o,h,l,c,v,nd,k0,n):
    O=np.full((nd,n),np.nan); H=O.copy(); L=O.copy(); C=O.copy(); V=np.zeros((nd,n)); j=key-k0; O[day,j]=o; H[day,j]=h; L[day,j]=l; C[day,j]=c; V[day,j]=v; F=C.copy()
    F=pd.DataFrame(F).ffill(axis=1).values; m=np.isnan(C)
    prev=np.c_[np.full(nd,np.nan),F[:,:-1]]
    for A in (O,H,L): A[m]=prev[m]
    return O,H,L,F,V
def load():
    if os.path.exists(_c): z=np.load(_c,allow_pickle=False); return {k:z[k] for k in z.files}
    z=np.load(PK+'tx1m.npz',allow_pickle=False); day,ses,key=z['day'].astype(int),z['ses'],z['key'].astype(int); nd=len(z['dates']); out={'dates':z['dates'],'sett':z['sett'],'syn':z['syn']}
    for nm,s,k0,n in (('d',1,526,300),('n',0,-539,840)):
        m=(ses==s)&(key>=k0)&(key<k0+n); a=_dense(day[m],key[m],z['o'][m],z['h'][m],z['l'][m],z['c'][m],z['v'][m],nd,k0,n)
        for q,x in zip('ohlcv',a): out[nm+q]=x
    np.savez(_c,**out); return out
X=load(); DATES=[str(d) for d in X['dates']]; ND=len(DATES); DIX={d:i for i,d in enumerate(DATES)}
dO,dH,dL,dC,dV=(X['d'+k] for k in 'ohlcv'); nO,nH,nL,nC,nV=(X['n'+k] for k in 'ohlcv')
SETT=np.zeros(ND,bool); SETT[X['sett']]=True; SYN=np.zeros(ND,bool); SYN[X['syn']]=True
LASTD=np.where(SETT,284,299)       # 日盤最後一根的欄（結算日 13:30）
day_o=dO[:,0]; day_c=np.array([dC[i,LASTD[i]] if np.isfinite(dC[i,0]) else np.nan for i in range(ND)])
with np.errstate(all='ignore'): day_h=np.nanmax(dH,axis=1); day_l=np.nanmin(dL,axis=1)
HASN=np.isfinite(nC[:,-1])&np.isfinite(nO[:,0]); NGT_C=np.where(HASN,nC[:,-1],np.nan)
def lag(x,k=1): r=np.full(len(x),np.nan); r[k:]=x[:-k]; return r
def sma(x,n): return pd.Series(x).rolling(n).mean().values
_pc=pd.Series(day_c).ffill().values; TR=np.maximum(day_h-day_l,np.maximum(abs(day_h-lag(_pc)),abs(day_l-lag(_pc))))
ATR=pd.Series(TR).rolling(20,min_periods=20).mean().values; PA=lag(ATR); PC=lag(_pc)
MA60=lag(sma(_pc,60)); MA200=lag(sma(_pc,200)); BELOW=PC<MA60
st=pd.read_csv(PK+'state.csv'); STATE=np.array(['']*ND,dtype=object); BUSY=np.ones(ND,int)
for d,s,b in zip(st.date,st.state,st.busy):
    if d in DIX: STATE[DIX[d]]=s; BUSY[DIX[d]]=b
FLAT=(STATE=='flat')&(BUSY==0); NOPOS=np.isin(STATE,['flat','0050'])&(BUSY==0); YR=np.array([int(d[:4]) for d in DATES])
def dst(d):
    x=pd.Timestamp(d); a=pd.Timestamp(x.year,3,8); a+=pd.Timedelta(days=(6-a.weekday())%7); b=pd.Timestamp(x.year,11,1); b+=pd.Timedelta(days=(6-b.weekday())%7); return a<=x<b
PREVD=[DATES[i-1] if i else DATES[0] for i in range(ND)]   # 夜盤屬於下一個交易日：美股那天的日期＝前一個交易日
DST=np.array([dst(d) for d in PREVD])
@njit(cache=True)
def walk(O,H,L,C,row,ent,end,side,sl,tp):
    """逐分鐘走：row＝第幾天、ent＝進場欄（用開盤價）、end＝最後出場欄（用收盤價）。sl／tp＝價格距離（tp<=0 沒有）。回傳 (損益/價格單位, 原因, 出場欄, 最大不利)。同一分鐘都碰到算停損；跳空用開盤價；停利要穿過。"""
    n=len(row); R=np.full((n,4),np.nan)
    for k in range(n):
        r=row[k]; i=ent[k]; s=side[k]; e=O[r,i]
        if not np.isfinite(e) or end[k]<i: continue
        st=e-s*sl[k]; tg=e+s*tp[k]; out=np.nan; why=0; worst=0.; j=i
        while j<=end[k]:
            if j>i:
                if s*(O[r,j]-st)<=0: out=O[r,j]; why=1; break
                if tp[k]>0 and s*(O[r,j]-tg)>0: out=O[r,j]; why=2; break
            lo=L[r,j] if s>0 else H[r,j]; hi=H[r,j] if s>0 else L[r,j]
            worst=min(worst,s*(lo-e))
            if s*(lo-st)<=0: out=st; why=1; break
            if tp[k]>0 and s*(hi-tg)>=.00003*e: out=tg; why=2; break
            j+=1
        if why==0: j=end[k]; out=C[r,j]
        R[k,0]=s*(out-e); R[k,1]=why; R[k,2]=j; R[k,3]=worst
    return R
COST=.00025
def tstat(x): x=x[np.isfinite(x)]; return x.mean()/x.std(ddof=1)*len(x)**.5 if len(x)>2 else np.nan
def desc(x,lab=''):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    if len(x)<3: return f'{lab} n={len(x)}'
    e=np.cumsum(x); dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); return f'{lab}{len(x):5d}筆 勝{(x>0).mean()*100:5.1f}% 平均{x.mean():+.3f} t{tstat(x):5.2f} 合計{x.sum():+6.1f} 回落{dd:6.1f}'
