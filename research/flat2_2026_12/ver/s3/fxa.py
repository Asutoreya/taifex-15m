"""外國指數：同向 − 反向。t 用『同一週整塊重抽』（指數之間高度相關）。TW 季線用 TX 近月日盤收盤（1998 起）對自己 60 日均。"""
import numpy as np,csv,sys,datetime as dt,collections,bisect
S='/tmp/claude-0/s/639170154110/scratchpad/'; IX=['AU200_AUD','JP225_USD','FR40_EUR','NL25_EUR','UK100_GBP','SPX500_USD','NAS100_USD','US2000_USD']; QM=[5,10,15,20,30,45,60,75,90]; SL=[.5,.75,1.0,99.]
near={}
for r in csv.DictReader(open(S+'w/tech/txd/fm_tx_daily.csv')):
    if r['trading_session']=='position' and len(r['contract_date'])==6 and float(r['close'])>0 and r['date']>='2004-06':
        if r['date'] not in near or r['contract_date']<near[r['date']][0]: near[r['date']]=(r['contract_date'],float(r['close']))
td=sorted(near); tc=np.array([near[d][1] for d in td]); to=np.array([dt.date.fromisoformat(d).toordinal() for d in td]); ma=np.convolve(tc,np.ones(60)/60,'full')[:len(tc)]; up=np.where(np.arange(len(tc))>=59,tc>=ma,False)
Z={k:dict(np.load(S+f'ver/s3/fxn_{k}.npz')) for k in IX}
for k in IX:
    j=np.searchsorted(to,Z[k]['D'],side='right')-1; Z[k]['tw']=up[j]; Z[k]['yr']=np.array([dt.date.fromordinal(int(d)).year for d in Z[k]['D']]); Z[k]['wk']=Z[k]['D']//7
def get(ks,tab,qm=30,qt=.15,gt=0.,sl=.75,f=None):
    """回傳 (r, side, 週, 指數)"""
    o=[]
    for n,k in enumerate(ks):
        z=Z[k]; m=QM.index(qm); w=0 if tab=='clk' else 1; g=z['Gc'] if tab=='clk' else z['Go']; q=z['Q'][:,m]; ok=(abs(q)>qt)&np.isfinite(g)&(abs(g)>gt)&(g!=0)
        if f is not None: ok&=f(z,w)
        i=np.flatnonzero(ok); r=z['R'][i,w,m,np.where(q[i]>0,0,1),SL.index(sl)]; o.append(np.c_[r,np.where(g[i]*q[i]>0,1,-1),z['wk'][i],np.full(len(i),n)])
    o=np.vstack(o); return o[np.isfinite(o[:,0])]
def bs(o,n=600,seed=1):
    rng=np.random.default_rng(seed); uw,iv=np.unique(o[:,2],return_inverse=True); s=o[:,1]>0; W=len(uw)
    A=np.c_[np.bincount(iv,o[:,0]*s,W),np.bincount(iv,s*1.,W),np.bincount(iv,o[:,0]*~s,W),np.bincount(iv,~s*1.,W)]
    P=rng.multinomial(W,np.full(W,1/W),n)@A; a,b=P[:,0]/P[:,1],P[:,2]/P[:,3]; al=(P[:,0]+P[:,2])/(P[:,1]+P[:,3]); return a.std(),b.std(),(a-b).std(),al.std()
def line(nm,o):
    if len(o)<40: print(f'{nm:26s} 沒有資料',len(o)); return
    s=o[:,1]>0; a,b=o[s,0].mean(),o[~s,0].mean(); e=bs(o); print(f'{nm:26s} 同向 {s.sum():5d} {a:+.3f} (t {a/e[0]:4.1f})  反向 {(~s).sum():5d} {b:+.3f} (t {b/e[1]:4.1f})  差 {a-b:+.3f} (t {(a-b)/e[2]:4.1f})  合起來 {o[:,0].mean():+.3f} (t {o[:,0].mean()/e[3]:4.1f})')
US=IX[5:]; AS=IX[:2]; EU=IX[2:5]
if __name__=='__main__':
    n1=lambda z,w:(z['gc'] if w==0 else z['go'])==1; fr=lambda z,w:~n1(z,w)
    for tab,nm in(('clk','和台指一樣的時鐘（13:45 台北→美股開盤→+30 分→08:45 台北）'),('own','自己的收盤→美股開盤→+30 分→自己的隔天開盤')):
        print('\n=====',nm)
        for f,lab in((n1,'隔天就開盤'),(fr,'隔天沒開（週五等）')):
            print('--',lab)
            for k in IX: line(k,get([k],tab,f=f))
            line('美股 3 個',get(US,tab,f=f)); line('亞洲 2 個',get(AS,tab,f=f)); line('歐洲 3 個',get(EU,tab,f=f)); line('8 個全部',get(IX,tab,f=f))
