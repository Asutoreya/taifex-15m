"""平常的倍數打折會怎樣（2026-12-23）：全倉 min(2.5, 15%÷(2ATR÷價格))、總槓桿最多 3 倍、放空 ×1.25 一起乘 k；0050 不變。
python lev8/lev8.py（約 2 分鐘；要 health/_cache/oldf，見 health/common.py）"""
import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','health'))
from common import *
END='2026-12-23'; PX=TX[-1]['c']; M=10*36915/10700      # 和頁面同口徑：今天的指數級距
def setk(cap=2.5,risk=.15,mx=3.):
    swing.lev_cap.__defaults__=(cap,risk); swing.open_lev.__defaults__=(cap,risk); swing.MAX_LEV=mx
VAR={'現行':(2.5,.15,3.,1.25),'×0.9':(2.25,.135,2.7,1.25),'×0.8':(2.,.12,2.4,1.25),'×0.7':(1.75,.105,2.1,1.25),'×0.6':(1.5,.09,1.8,1.25),'×0.5':(1.25,.075,1.5,1.25),'只把上限 2.5 改 2':(2.,.15,3.,1.25),'只有多單 ×0.8':(2.,.12,2.4,1.25/.8)}
def curve(v,seg,z=None,o=None,cap=4e9,mult=10.):
    c,r,m,pk=VAR[v]; setk(c,r,m); R_,tx,s0=bt(seg,z,o); return R_,account(R_,tx,cap=cap,mult=mult,start=s0,post_k=pk)
def full(v,seg,cap=4e9,mult=10.):
    R_,A=curve(v,seg,cap=cap,mult=mult); d=[x[0] for x in A]; r=daily(A); w=np.cumprod(1+r); D=w/np.maximum.accumulate(np.r_[1.,w])[1:]-1; s=st(A); i=int(D.argmin()); pk=int(np.r_[1.,w][:i+1].argmax()); u=mx=0
    for x in D: u=u+1 if x<0 else 0; mx=max(mx,u)
    ep=0; on=False
    for x in D:
        if x<=-.15 and not on: ep+=1; on=True
        if x>-.001: on=False
    yr={}
    for a,b in zip(d,r): yr[a[:4]]=yr.get(a[:4],1)*(1+b)
    return dict(fin=s['fin'],cagr=s['cagr'],sh=s['sh'],dd=s['dd'],ddat=(d[max(0,pk-1)],d[i]),worst=(r.min()*100,d[int(r.argmin())]),under=mx,ep15=ep,yr={k:round((v-1)*100) for k,v in yr.items()},lev=[t['lev'] for t in R_['txL'][1]])
def nbj(a): v,seg,p=a; z,o=zz(p); s=st(curve(v,seg,z,o)[1]); return a,(s['cagr'],s['sh'],s['dd'])
if __name__=='__main__':
    for seg,nm in(('new','2018/8～2026/12'),('old','2015/6～2018/8')):
        print('==',nm,'理想部位')
        for v in VAR: q=full(v,seg); print(f"{v:14s} 年化 {q['cagr']:6.1f}% Sh {q['sh']:.2f} 回檔 {q['dd']:.1f}% {q['ddat']} 最差一天 {q['worst'][0]:.1f}% {q['worst'][1]} 最長水下 {q['under']} 天 ≥15% 回檔 {q['ep15']} 次 報酬/回檔 {q['cagr']/-q['dd']:.1f}",q['yr'])
    print('== 40 萬、今天的指數級距（頁面口徑）')
    for v in VAR: q=full(v,'new',4e5,M); print(f"{v:14s} {q['fin']:.0f} 萬 年化 {q['cagr']:.1f}% Sh {q['sh']:.2f} 回檔 {q['dd']:.1f}%")
    setk(); at=[(b['atr'],b['c']) for b in TX if b['d']>='2018-08-09']; L=np.array([.15/(2*a/c) for a,c in at]); print('上限 2.5 有碰到的日子 %.0f%%；上限 2 會碰到 %.0f%%；現在 %.2f 倍（ATR %.2f%%）'%(np.mean(L>2.5)*100,np.mean(L>2)*100,L[-1],at[-1][0]/at[-1][1]*100))
    J=[(v,s,p) for v in('現行','×0.8','只把上限 2.5 改 2') for s in('new','old') for p in NB]
    with Pool(2) as P: r=dict(P.map(nbj,J,chunksize=9))
    for s in('new','old'):
        for v in('現行','×0.8','只把上限 2.5 改 2'): x=np.array([r[(v,s,p)] for p in NB]); print(s,v,'81 組 年化 中位 %.1f（25%% %.1f／75%% %.1f） Sh %.2f 回檔中位 %.1f 最差5%% %.1f 最差 %.1f；≤−25%% %d 組、≤−35%% %d 組'%(np.median(x[:,0]),*np.percentile(x[:,0],[25,75]),np.median(x[:,1]),np.median(x[:,2]),np.percentile(x[:,2],5),x[:,2].min(),(x[:,2]<=-25).sum(),(x[:,2]<=-35).sum()))
