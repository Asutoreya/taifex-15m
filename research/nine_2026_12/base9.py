"""共用：1 分K（flat_tech 的 eng.py）＋加權 1 分K，取出每天 05:00、08:45、09:00、10:00 的價格。TECHW＝tx1m.npz 的資料夾、KLINE＝tw-kline-data、RS＝研究分支工作樹。"""
import os,sys,json; os.environ['ATRN']='20'
sys.path.insert(0,os.environ['RS']+'/research/swing_2026_12/flat_tech')
from eng import *
import pandas as pd
A=PA; SYN=set(z['syn'].tolist()); ALL=np.arange(ND)
full=np.array([D0[d]>=0 and D1[d]-D0[d]>240 and d not in SYN for d in ALL]); hasn=np.array([N0[d]>=0 and N1[d]-N0[d]>500 for d in ALL])
sett=np.isin(ALL,list(SETT)); END=np.where(full,np.where(sett,at(ALL,1,809),at(ALL,1,824)),-1)
def px(k,what='c'):                      # 分鐘結束＝k 那一分鐘的收盤（what='o' 開盤）
    i=at(ALL,1,k); v=(C if what=='c' else O)[np.maximum(i,0)]; return np.where(full&(i>=0),v,np.nan)
P845=np.where(full,O[np.maximum(D0,0)],np.nan); P900=px(541,'o')          # 08:45:00、09:00:00 之後的第一筆
nC=np.where(hasn,C[np.maximum(N1,0)],np.nan); REF=np.where(np.isfinite(nC),nC,PC)
BUSY=json.load(open(W+'busy_live.json')); NOPOS=np.array([d in BUSY and not BUSY[d] for d in DATES])
T=pd.read_csv(os.environ['KLINE']+'/data/shioaji/TSE001/TSE001_1m.csv.gz'); T['d']=T.datetime.str[:10]; T['t']=T.datetime.str[11:16]
_c=T.pivot(index='d',columns='t',values='close'); _o=T.groupby('d').open.first(); _f=T.groupby('d').t.first(); _l=T.groupby('d').close.last()
_ok=_f=='09:01'
def tse(s): return s.where(_ok.reindex(s.index)).reindex(DATES).to_numpy(float)
IO,I1,I5=tse(_o),tse(_c['09:01']),tse(_c['09:05']); IC=lambda t:tse(_c[t]); IP=_l.shift().reindex(DATES).to_numpy(float)
ok=full&np.isfinite(A)&(ALL>=65)&(END>=0); ap=A/PC           # ap：ATR 佔指數比例（加權的門檻用它換）
hhmm=lambda k:'%02d:%02d'%divmod(k,60)
def go(sd,k=600,sl=.75,tp=1.5,delay=0,cost=COST,mask=None,end=None):
    """sd：每天的方向（ND 長）；k 分鐘收完的下一分鐘進場。回傳 (交易日, 方向, ATR 單位損益, R)"""
    i=at(ALL,1,k+1+delay); m=ok&(sd!=0)&np.isfinite(sd)&(i>=0)&(END>i); m=m if mask is None else m&mask; d=np.flatnonzero(m)
    R=run(i[d],sd[d].astype(int),sl*A[d],tp*A[d],(END if end is None else end)[d]); x=ret(R,cost)/(A[d]/R[:,3]); return d,sd[d],x,R
def ts(x): return x.mean()/x.std(ddof=1)*len(x)**.5 if len(x)>5 else np.nan
def one(d,x): return '%4d筆 %4.1f%% %+.3f t%5.1f'%(len(x),100*(x>0).mean(),x.mean(),ts(x)) if len(x)>5 else '%4d筆      -          '%len(x)
S9=lambda a,b:np.where((abs(a)>0)&np.isfinite(a)&np.isfinite(b),b,0)
def gapc(open_,ref,p,th,unit=None):       # 跳空 >th 而且還在開盤價同一側
    u=A if unit is None else unit; g=(open_-ref)/u; return np.where((abs(g)>th)&(np.sign(p-open_)==np.sign(g)),np.sign(g),0)
def mom(p,ref,th,unit=None): u=A if unit is None else unit; g=(p-ref)/u; return np.where(abs(g)>th,np.sign(g),0)
