"""頁面文字裡寫死的回測數字（弱點、規則說明），規則改了就重跑，再改 page/body.html、page/app.js。"""
from live_backtest import *
import live_backtest as LB, itertools, usmkt
from zvar import zc
from multiprocessing import Pool
M=10*36915/10700; fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
NB=list(itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)))
f0=LB.filt
def noma(d): return usmkt.risk_filter(SPX,SOX,d,VIX,True,LO200.get(d))                     # VIX 加大不看季線
def no200(d): return usmkt.risk_filter(SPX,SOX,d,VIX,(lambda b:bool(b and b['ma'] and b['c']>b['ma']))(TXI.get(d)),None)   # 不看 200 日線
def nobig(d): return dict(f0(d),skip=True) if '2026-03-10'<=d<='2026-03-16' else f0(d)      # 拿掉 2026/3/17 那筆加大的單
def noboost(d): x=f0(d); return dict(x,size=1.,boost=False) if x.get('boost') else x
FS={'現在的規則':f0,'VIX 加大不看季線':noma,'不看 200 日線':no200,'拿掉 2026/3 那筆加大':nobig,'沒有美股濾網':NOF}
def job(a):
    p,n=a
    if p: l,w,x,y=p; sc=lambda z:{d:(v*1.5/x if v>0 else v*1.5/-y) for d,v in z.items()}; Z=(sc(zc(fr,l,w)),sc(zc(orr,l,w)))
    else: Z=(ZT,ZO)
    Q,t2,_=rules(f=FS[n],ZT=Z[0],ZO=Z[1]); v=account(Q,t2,mult=M); s=st(v); return a,(s['cagr'],s['sh'],s['dd'],sum(t['size']>1 for t in Q['txL'][1]),any('2026-03-10'<=t['entryDate']<='2026-03-31' for t in Q['txL'][1]))
if __name__=='__main__':
    with Pool(2) as P: r=dict(P.imap_unordered(job,[(p,n) for n in FS for p in [None]+NB]))
    for n in FS:
        m=r[(None,n)]; x=np.array([r[(p,n)][:3] for p in NB]); print(f"{n:16s} 主參數 {m[0]:.1f}% {m[1]:.2f} {m[2]:.1f}% 加大 {m[3]} 筆 三月有單 {m[4]}｜81 組 年化中位 {np.median(x[:,0]):.1f} Sharpe 中位 {np.median(x[:,1]):.2f} 回檔中位 {np.median(x[:,2]):.1f} 最差5% {np.percentile(x[:,2],5):.1f}｜碰 −25%／−35% {np.sum(x[:,2]<=-25)}／{np.sum(x[:,2]<=-35)} 組，最差 {x[:,2].min():.1f}")
    R_,tx,sx=rules(); R3=S.run_rules
    def trk(ts):
        c=pk=dd=0.; k=m=0
        for x in ts: w=x.get('wR',x['R']); c+=w; pk=max(pk,c); dd=min(dd,c-pk); k=k+1 if x['R']<0 else 0; m=max(m,k)
        return dict(n=len(ts),avg=round(c/len(ts),3),dd=round(dd,2),streak=m,win=round(np.mean([x['R']>0 for x in ts])*100,1))
    yrs=(len([b for b in tx if b['d']>='2018-08-09']))/252
    a=R_['txL'][1]; b=R_['soxL'][1]; print('台指多',trk(a),'每年',round(len(a)/yrs,1)); print('費半',trk(b),'每年',round(len(b)/yrs,1))
    Q,_,_=rules(start='2011-06-01'); print('散戶空 2011 起',trk(Q['txS'][1]))
    g=[x['gapA'] for x in a]; print('跳空',len(g),round(np.mean(g),3),round(np.std(g,ddof=1),3))
    big=sorted([(x['pct'],x['entryDate'],x['wR'],x['size']) for x in a if x['size']>1]); print('加大的單',big)
