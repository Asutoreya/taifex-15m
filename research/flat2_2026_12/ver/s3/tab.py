"""規格 1 從頭重寫：每一個夜盤（2017/5 起）算 G＝(美股開盤價−13:45)/ATR、Q[分]＝(開盤後 n 分的最後價−美股開盤價)/ATR，
和『在第 t 分鐘開盤價進場、方向 ±1、停損 x ATR、隔天 08:45 開盤出』的損益（ATR 單位，扣來回 0.025%）。輸出 s3/tab.pkl。"""
import sys,pickle,json
sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from base import *                       # shorts.py 的陣列＋overnight()
QM=[5,10,15,20,30,45,60,75,90,120]       # 看多久
EM=sorted(set(QM+[31,32,33,35,37,40,45,50,60]))   # 進場分鐘
SL=[.5,.75,1.0,9.]                       # 停損（9＝不設）
z=np.load(S+'w/tech/tx1m.npz',allow_pickle=True); fac=z['fac']; cn=z['cn']
nxt={}                                   # 官方日K：每天每個月份的日盤收盤（給結算日用）
for r in csv.DictReader(open(S+'w/tech/txd/fm_tx_daily.csv')):
    if r['trading_session']=='position' and len(r['contract_date'])==6 and float(r['close'])>0: nxt[(r['date'],int(r['contract_date']))]=float(r['close'])
nxt[('2026-12-16',202701)]=36915.
spx={(r.get('date') or r.get('time')) for r in csv.DictReader(open(S+'world/yahoo_us/y_us_spx.csv'))}; LASTUS=max(spx)
def one(a,b,e,s,sl,A,x8,cost=COST):
    """a..b 夜盤（含進場那一分鐘），進場價 e。回傳 (r, 停損?)"""
    if sl<8:
        p=e-s*sl*A; hit=(L[a:b]<=p) if s>0 else (H[a:b]>=p)
        k=int(hit.argmax()) if hit.any() else -1
        if k>=0:
            i=a+k; x=p if k==0 else (min(O[i],p) if s>0 else max(O[i],p)); return ((x/e-1)*s-cost)*e/A,1
    return ((x8/e-1)*s-cost)*e/A,0
def build():
    out=[]
    for i in range(1,N):
        d=dates[i]; p=prevT.get(i)
        if p is None: continue
        ev=dates[p]; na,nb=NGT[i]
        if nb-na<700 or not np.isfinite(atr[p]) or not np.isfinite(do[i]): continue
        A=atr[p]; k0=-150 if dst(ev) else -90; K=key[na:nb]
        a=np.searchsorted(K,k0,side='right')+na
        if a>=nb or key[a]>k0+3: continue
        C0=dc[p]; how='同合約'
        if p in sett:
            c=nxt.get((ev,int(cn[i]))); how='次月收盤' if c else '結算日缺'; C0=c*fac[i,0] if c else np.nan
        G=(O[a]-C0)/A; Gadj=(O[a]-dc[p])/A
        idx={m:np.searchsorted(K,k0+m,side='right')+na for m in EM}
        if max(idx.values())>=nb: continue
        q=[(C[idx[m]-1]-O[a])/A for m in QM]
        R=np.full((len(EM),2,len(SL)),np.nan); X=np.zeros((len(EM),2,len(SL)),int); E=[]
        for j,m in enumerate(EM):
            e=O[idx[m]]; E.append(e)
            for si,s in enumerate((1,-1)):
                for li,sl in enumerate(SL): R[j,si,li],X[j,si,li]=one(idx[m],nb,e,s,sl,A,do[i])
        st0,st1=(st.get(ev) or {}).get('state',''),(st.get(d) or {}).get('state','')
        why=overnight(ev,d) if d in st else '沒有狀態'
        cat='沒有狀態' if d not in st else '台指' if why else '空手' if st1!='0050' else '0050' if st0=='0050' else '明天才抱0050'
        gap=(dt.date.fromisoformat(d)-dt.date.fromisoformat(ev)).days
        us=ev in spx if ev<=LASTUS else dt.date.fromisoformat(ev).weekday()<5
        j30=EM.index(30); sc=lambda x:x
        out.append(dict(ev=ev,d=d,y=int(ev[:4]),G=G,Gadj=Gadj,how=how,q=q,R=R,X=X,E=E,A=A,v=A/dc[p],cat=cat,why=why,st0=st0,st1=st1,gap=gap,us=us,wd=dt.date.fromisoformat(ev).weekday(),
             w1=float((st.get(d) or {}).get('w0050') or 0),dst=dst(ev),i=i,p=p,lo=(L[idx[30]:nb].min()-O[idx[30]])/A,hi=(H[idx[30]:nb].max()-O[idx[30]])/A,c5=C[nb-1],o8=do[i],p0=O[a],C0=C0,
             up60=bool(np.isfinite(dc[max(0,p-59):p+1]).all() and dc[p]>=np.mean(dc[max(0,p-59):p+1]))))
    return out
if __name__=='__main__':
    T=build(); pickle.dump((T,QM,EM,SL),open(S+'ver/s3/tab.pkl','wb'))
    import collections
    print('夜盤數',len(T),T[0]['ev'],T[-1]['ev'],'美股沒開',sum(not t['us'] for t in T)); print(collections.Counter((t['cat'],t['gap']==1) for t in T if t['us'])); print('結算日處理',collections.Counter(t['how'] for t in T))
