"""E：用台幣 5 天漲跌調台指做多的口數，81 組鄰近參數、兩段（約 3 分鐘）。
升 >0.3% 減半：夏普多半變好、回檔淺約 1 個百分點、報酬幾乎不變 → 先觀察；貶的時候加大只是多冒險。"""
from common import *
import live_backtest as LB
from fxdata import MID
_b=MID.values; _i=MID.index.strftime('%Y-%m-%d').tolist(); f0=LB.filt
def c5(d,n=5): k=bisect.bisect_right(_i,d)-1; return (_b[k]/_b[k-n]-1)*100 if k>=n else 0.       # 訊號日台北收盤就知道
def mk(kind,th):
    def f(d):
        x=f0(d); w=c5(d)
        if x['skip']: return x
        if kind=='dn' and w<-th: return dict(x,size=x['size']*.5,half=True)
        if kind=='up' and w>th: return dict(x,size=max(x['size'],1.)*1.25,half=False)
        return x
    return f
VS={'現行':f0,'升 >0.3% 減半':mk('dn',.3),'貶 >0.3% 不減半再 ×1.25':mk('up',.3)}
def go(a): p,v,seg=a; z,o=zz(p) if p else (None,None); s=st(acc(seg,z,o,VS[v])); return a,(s['cagr'],s['sh'],s['dd'])
if __name__=='__main__':
    with Pool(2) as P: r=dict(P.map(go,[(p,v,s) for s in('old','new') for v in VS for p in [None]+NB],chunksize=8))
    for s,nm in(('old','2015/6～2018/8'),('new','2018/8～2026/12')):
        B=np.array([r[(p,'現行',s)] for p in NB])
        for v in VS: m=r[(None,v,s)]; X=np.array([r[(p,v,s)] for p in NB]); print(f'{nm} {v}：現行參數 {m[0]:.1f}%／{m[1]:.2f}／{m[2]:.1f}%；81 組中位 {np.median(X[:,0]):.1f}%／{np.median(X[:,1]):.2f}／{np.median(X[:,2]):.1f}%、最差 5% 回檔 {np.percentile(X[:,2],5):.1f}%；夏普變好 {np.mean(X[:,1]>B[:,1]+1e-9)*100:.0f}%')
