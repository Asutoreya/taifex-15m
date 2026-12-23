"""逆風環境（外資期貨淨多 >2 萬口、ATR<1.1% 且 VIX<16、離 200 日線 3% 內）成立幾項 → 訊號那一塊剩多少；拿來減碼有沒有用（81 組、兩段，約 3 分鐘）。"""
from common import *
import json, live_backtest as LB
TT={b['d']:b for b in S.add_ma([dict(b) for b in TX],200,'ma200')}; vd=sorted(VIX); f0=LB.filt; idx=[b['d'] for b in TX]; pv={idx[i]:idx[i-1] for i in range(1,len(idx))}
def cnt(d):
    b=TT.get(d)
    if not b or not b['ma200'] or not b['atr']: return 0
    k=bisect.bisect_left(vd,d)-1; return sum(x['on'] for x in HL.weak_env(OLD[d]['net'] if d in OLD else None,b['atr']/b['c'],VIX[vd[k]][3],b['c']/b['ma200']-1))
def mk(n,k):
    def f(d):
        x=f0(d)
        if x['skip'] or cnt(d)<n: return x
        return dict(x,skip=True,size=0.) if k==0 else dict(x,size=x['size']*k,half=True,boost=False)
    return f
VS={'現行':f0,'≥1 項減半':mk(1,.5),'≥2 項減半':mk(2,.5),'≥2 項不做':mk(2,0),'3 項不做':mk(3,0)}
def go(a): p,v,seg=a; z,o=zz(p) if p else (None,None); s=st(acc(seg,z,o,VS[v])); return a,(s['cagr'],s['sh'],s['dd'])
if __name__=='__main__':
    q=json.load(open(os.path.join(SEED,'_seed_full.json'))); m=dict(zip(q['od']+q['nd'],q['os']+q['ns']))
    for nm,D_ in(('2015/6～2018/8',q['od']),('2018/8～2021',[d for d in q['nd'] if d<'2022']),('2022～2026',[d for d in q['nd'] if d>='2022'])):
        g={}
        for d in D_: g.setdefault(cnt(pv[d]),[]).append(m[d])
        print(nm,'成立幾項：（天數, 訊號每年%）',{k:(len(v),round(float(np.mean(v))*25200,1)) for k,v in sorted(g.items())})
    with Pool(2) as P: r=dict(P.map(go,[(p,v,s) for s in('old','new') for v in VS for p in [None]+NB],chunksize=8))
    for s in('old','new'):
        B=np.array([r[(p,'現行',s)] for p in NB])
        for v in VS: x=r[(None,v,s)]; X=np.array([r[(p,v,s)] for p in NB]); print(f'{s} {v}：現行參數 {x[0]:.1f}%／{x[1]:.2f}／{x[2]:.1f}%；81 組中位 {np.median(X[:,0]):.1f}%／{np.median(X[:,1]):.2f}／{np.median(X[:,2]):.1f}%；夏普變好 {np.mean(X[:,1]>B[:,1]+1e-9)*100:.0f}%')
