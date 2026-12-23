"""③ 油價放進規則：進場那天油價狀態 → 多單不做／減半／8 折；抱著的時候油價急漲就先避開；只有油價和股市反著走時才用。
每種都和「同樣少的部位、但不分時機」比，再和 200 份錯開日期的油價比（整套挑最好的）。"""
from oil import *
def feats(o,days,txc):
    """訊號日看得到的油價狀態（o＝油價指數）。"""
    r1=np.log(o).diff(); out={}
    for n,qs in((1,(.03,.05)),(5,(.05,.08,.12)),(20,(.1,.15,.2)),(60,(.15,.25,.35))):
        x=al(lambda s:s/s.shift(n)-1,days,o)
        for q in qs: out[f'油 {n} 天漲 ≥{q:.0%}']=x>=q; out[f'油 {n} 天跌 ≥{q:.0%}']=x<=-q
    for n in(60,200): z=al(lambda s:s/s.rolling(n).mean()-1,days,o); out[f'油在 {n} 日線上']=z>0; out[f'油在 {n} 日線下']=z<0; out[f'油高於 {n} 日線 15%']=z>.15
    v=al(lambda s:np.log(s).diff().rolling(20).std()*252**.5,days,o)
    for q in(.4,.5,.6): out[f'油波動 ≥{q:.0%}']=v>=q
    # 油價和標普近 60 天同一天報酬的相關：負的＝油漲股跌（供給衝擊）
    sp=pd.Series({d:v_[3] for d,v_ in SPX.items()}).sort_index(); j=pd.DataFrame({'o':o,'s':sp}).dropna(); jr=np.log(j).diff(); c=jr.o.rolling(60).corr(jr.s); cc=al(lambda s:c.reindex(s.index).ffill(),days,o)
    for q in(-.2,-.3): out[f'油股反向（相關 <{q}）']=cc<q
    for n,q in((5,.05),(5,.08),(20,.1),(20,.15)): x=al(lambda s:s/s.shift(n)-1,days,o); out[f'反向時油 {n} 天漲 ≥{q:.0%}']=(cc<-.2)&(x>=q)
    return {k:v_.fillna(False).values for k,v_ in out.items()}
def pack(X):
    """→ 每天：報酬、訊號日的位置、是不是多單、前一天的位置（day-level）。"""
    P=[]
    for x in X:
        ix={d:i for i,d in enumerate(x['d'])}; L={t[1] for t in x['tr'] if t[3]=='L'}; P.append((x['r10'],np.array([ix.get(s,-1) if s else -1 for s in x['h']]),np.array([s in L if s else False for s in x['h']])))
    return x['d'],P
def score(P,m,mode):
    """回傳每條路徑：夏普差（打折版 − 同樣少的部位不分時機）、年化、回檔。"""
    out=[]
    for r,s,L in P:
        on=np.r_[False,m[:-1]] if mode=='avoid' else (m[np.maximum(s,0)]&(s>=0)); b=on&L; k={'half':.5,'k8':.8}.get(mode,0.); y=np.where(b,r*k,r); a=np.abs(r)*L; w=1-(1-k)*a[b].sum()/max(1e-12,a.sum()); u=np.where(L,r*w,r); out.append((sh(y)-sh(u),sh(y)-sh(r),cagr(y),mdd(y),b.sum()/max(1,L.sum())))
    return np.array(out)
def grid(o,sets,modes=('skip','half','avoid')):
    res={}
    for nm,(d,P,c) in sets.items():
        f=feats(o,d,c)
        for k,m in f.items():
            for md in modes: res.setdefault((k,md),{})[nm]=score(P,m,md)
    return res
def summ(v): return np.array([v[n][:,0].mean() for n in v])
if __name__=='__main__':
    sets={}
    for nm,X in(('new',[N]),('nbn',NBN[::3]),('nbo',NBO[::3]),('long',F[::4])): d,P=pack(X); sets[nm]=(d,P,None)
    G=grid(OIL,sets); base=(cagr(N['r10']),sh(N['r10']),mdd(N['r10']))
    print('現行 新段 年化 %.1f 夏普 %.2f 回檔 %.1f'%base); rows=[]
    for k,v in G.items():
        n=v['new'][0]; rows.append((min(v['nbn'][:,0].mean(),v['nbo'][:,0].mean(),v['long'][:,0].mean()),k,n,v))
    rows.sort(key=lambda t:-t[0]); print('三組資料裡最差的那組夏普差，由好到壞；｜新段 81 組、舊段 81 組、長期假訊號的夏普差（勝率）')
    for a,k,n,v in rows[:14]+rows[-4:]: print(f"{k[0]:24s} {k[1]:5s} 最差 {a:+.3f}｜新段主參數 年化 {n[2]:5.1f} 回檔 {n[3]:5.1f} 夏普 {n[1]:+.2f}（影響 {n[4]*100:.0f}% 的多單日）｜{v['nbn'][:,0].mean():+.3f}（{np.mean(v['nbn'][:,0]>0)*100:.0f}%） {v['nbo'][:,0].mean():+.3f}（{np.mean(v['nbo'][:,0]>0)*100:.0f}%） {v['long'][:,0].mean():+.3f}（{np.mean(v['long'][:,0]>0)*100:.0f}%）")
    # 錯開日期的油價：整套一樣挑最好的
    rng=np.random.default_rng(3); lo=np.log(OIL).diff().dropna(); nn=len(lo); A=[t[0] for t in rows]; obs=(max(A),np.sum(np.array(A)>0),max(v['nbn'][:,0].mean() for _,_,_,v in rows)); best=[]
    def one(s):
        o=np.exp(pd.Series(np.roll(lo.values,s),lo.index).cumsum())*20; g=grid(o,sets); a=[min(v['nbn'][:,0].mean(),v['nbo'][:,0].mean(),v['long'][:,0].mean()) for v in g.values()]; return max(a),np.sum(np.array(a)>0),max(v['nbn'][:,0].mean() for v in g.values())
    import __main__; __main__.one=one
    with Pool(2) as Q: best=np.array(Q.map(one,[int(x) for x in rng.integers(300,nn-300,200)],chunksize=5))
    print(f'寫法 {len(A)} 種。真油價：三組都變好的有 {obs[1]} 種、最好的 {obs[0]:+.3f}；錯開日期的油價：中位 {np.median(best[:,1]):.0f} 種、最好的中位 {np.median(best[:,0]):+.3f}；贏過真油價的比例：種數 {np.mean(best[:,1]>=obs[1])*100:.0f}%、最好那種 {np.mean(best[:,0]>=obs[0])*100:.0f}%；只看 2018 後最好那種 {obs[2]:+.3f}，{np.mean(best[:,2]>=obs[2])*100:.0f}% 的假油價也做得到')
