"""連假前減碼、出清、延後進場：放進規則帳戶（理想部位），真的訊號兩段＋81 組鄰近參數＋假訊號 2000～2026。"""
from cal import *
import pickle
from multiprocessing import Pool
C2=.00025
def heq(tx,R_,es,start,hold=None,dele=None):
    """hold(i)→ 這個隔夜（第 i 天開盤前）期貨部位留幾成（1＝照舊）；dele(i)→ True：第 i 天進場的單延到下一個開盤才算（當天和隔夜都沒部位）。"""
    txL,runs=R_['txL'],R_['runs']; longs={t['entryDate']:t for t in txL[1]+([txL[0]] if txL[0] else [])}; shorts={r['entryDate']:r for r in runs}
    live0,S.LIVE_START=S.LIVE_START,start
    try: path=dict(S.sleeve_path(es,[(txL[0],txL[1]),(None,[r if r['exitDate'] else {**r,'exitDate':'9999','why':''} for r in runs])],tx)) if es else {}
    finally: S.LIVE_START=live0
    ea={b['d']:b['a'] for b in es or []}; ed=sorted(ea); eq,u,v,L,H,out=1.,0.,0.,None,None,{}; off=False
    for i in range(1,len(tx)):
        b,p=tx[i],tx[i-1]; d,o_,pc=b['d'],b['o'],p['c']
        if d<start: continue
        k=(0. if off else 1.)*(hold(i) if hold else 1.); off=False
        if H and H.get('exitDate')==d and H.get('why')=='夜盤緊急停損': eq-=v*k*(H['exit']-pc); H,v=None,0.
        eq+=(u-v)*k*(o_-pc)
        if k<1: eq-=(u+v)*pc*(1-k)*C2
        if L and L.get('exitDate')==d and '停損' not in L.get('why',''): L,u=None,0.
        if H and H.get('exitDate')==d and '停損' not in (H.get('why') or ''): H,v=None,0.
        new=False
        if not L and d in longs: L=longs[d]; u=eq*swing.size_lev(swing.lev_cap(o_,p['atr']),L.get('size',1.))/o_; new=True
        if L:
            for a in L.get('adds',[]):
                if a['date']==d: u=max(u,eq*a['to']/a['px'])
        if not H and d in shorts and p['atr']: H=shorts[d]; v=eq*swing.lev_cap(o_,p['atr'])*S.POST_K/o_; new=True
        z=0. if (new and dele and dele(i)) else 1.; off=z==0.
        if L and L.get('exitDate')==d: eq+=z*u*(L['exit']-o_); L,u=None,0.
        if H and H.get('exitDate')==d and '停損' in (H.get('why') or ''): eq-=z*v*(H['exit']-o_); H,v=None,0.
        eq+=z*(u-v)*(b['c']-o_)
        w=path.get(d,0.)
        if w and d in ea:
            j=bisect.bisect_left(ed,d)
            if j: eq*=1+w*(ea[d]/ea[ed[j-1]]-1)
        out[d]=eq
    return out
def gn(tx):
    D=[b['d'] for b in tx]; g=np.zeros(len(D)+1,int); n=np.zeros(len(D)+1,int)
    for i in range(1,len(D)): g[i],n[i],_,_=between(D[i-1],D[i])
    return g,n
def mods(tx):
    g,n=gn(tx); f=lambda c,h:(lambda i:h if c(i) else 1.)
    return {'照規則':{}, '連假≥4天 減半':dict(hold=f(lambda i:g[i]>=4,.5)),'連假≥4天 出清':dict(hold=f(lambda i:g[i]>=4,0.)),'連假≥6天 減半':dict(hold=f(lambda i:g[i]>=6,.5)),'連假≥6天 出清':dict(hold=f(lambda i:g[i]>=6,0.)),
        '美股多開≥2場 減半':dict(hold=f(lambda i:n[i]>=2,.5)),'美股多開≥2場 出清':dict(hold=f(lambda i:n[i]>=2,0.)),'週末以上 減半':dict(hold=f(lambda i:g[i]>=3,.5)),'週末以上 出清':dict(hold=f(lambda i:g[i]>=3,0.)),
        '連假前一天不進場':dict(dele=lambda i:g[i+1]>=4),'週五不進場':dict(dele=lambda i:g[i+1]>=3)}
def met(eq): 
    v=np.array([eq[d] for d in sorted(eq)]); r=np.diff(np.r_[1.,v])/np.r_[1.,v[:-1]]; return ((v[-1])**(252/len(v))-1)*100,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100,r.mean()/r.std()*252**.5
def one(a):
    seg,p=a
    if seg=='fake':
        rng=np.random.default_rng(p); CALz=[d for d in sorted(ZT) if d>=S0]; pick=[]
        while len(pick)<len(FN): s=rng.integers(0,len(CALz)-40); pick+=CALz[s:s+40]
        m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; tx,es,st0=TXS,ESL,'2000-01-04'; R_=HL.run(tx,g(ZT),g(ZO),FLL,g(DAY1),st0)
    else:
        q=(ZT,ZO) if p is None else zz(p); z=(DAYL,O0,O1) if seg=='old' else (DAY1,S0,END); tx=[b for b in T2 if b['d']<=z[2]]; es=ES; st0=z[1]; R_=HL.run(tx,(ZTL if p is None else q[0]) if seg=='old' else q[0],{} if seg=='old' else q[1],FL,z[0],st0)
    return seg,p,{k:met(heq(tx,R_,es,st0,**kw)) for k,kw in mods(tx).items()}
if __name__=='__main__':
    J=[('new',None),('old',None)]+[('new',p) for p in NB]+[('old',p) for p in NB]+[('fake',s) for s in range(100)]
    with Pool(2) as P: res=P.map(one,J,chunksize=4)
    pickle.dump(res,open(CA+'_h3.pkl','wb')); K=list(res[0][2])
    for seg,nm in (('new','真的訊號 2018/8～2026/12'),('old','真的訊號 2015/6～2018/8')):
        r=next(x for x in res if x[0]==seg and x[1] is None)[2]; Q=[x[2] for x in res if x[0]==seg and x[1] is not None]; print('\n',nm)
        for k in K: a=np.array([q[k] for q in Q]); b=np.array([q['照規則'] for q in Q]); print('  %-18s 年化%6.1f%% 回檔%6.1f%% 夏普%.2f ｜81組 年化中位%5.1f 回檔中位%6.1f 最差5%%%6.1f 夏普中位%.2f ｜比照規則好：夏普%3.0f%% 回檔%3.0f%%'%((k,)+r[k]+(np.median(a[:,0]),np.median(a[:,1]),np.percentile(a[:,1],5),np.median(a[:,2]),100*(a[:,2]>b[:,2]+1e-9).mean(),100*(a[:,1]>b[:,1]+1e-9).mean())))
    Q=[x[2] for x in res if x[0]=='fake']; b=np.array([q['照規則'] for q in Q]); print('\n 假訊號 2000～2026（100 份）')
    for k in K: a=np.array([q[k] for q in Q]); print('  %-18s 年化中位%5.1f 回檔中位%6.1f 夏普中位%.2f ｜平均差：年化%+.2f 回檔%+.2f 夏普%+.3f ｜夏普較好%3.0f%% 回檔較淺%3.0f%%'%(k,np.median(a[:,0]),np.median(a[:,1]),np.median(a[:,2]),*(a-b).mean(0),100*(a[:,2]>b[:,2]+1e-9).mean(),100*(a[:,1]>b[:,1]+1e-9).mean()))
