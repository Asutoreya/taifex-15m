"""帳戶回檔當「行情差」的標準：好世界花多少、壞世界擋多少；歷史上哪幾天會切換；門檻敏感度。"""
from r1 import *
sys.path.insert(0,os.path.join(os.path.dirname(CACHE),'..','lev8'))
OPTS=[(.1,.0),(.1,.05),(.12,.05),(.15,.0),(.15,.05),(.15,.1),(.18,.05),(.2,.0),(.2,.05),(.2,.1),(.25,.1)]
def when(x,q,back):
    e=pk=1.; bad=False; out=[]
    for d,r in zip(x['d'],x['r10']):
        e*=1+r; pk=max(pk,e); u=e/pk-1; n=True if u<=-q else False if u>=-back else bad
        if n!=bad: out.append((d,'開始' if n else '恢復',round(u*100,1))); bad=n
    return out,round((e/pk-1)*100,1)
def sims(mu,N=4000,H=1260,seed=7,alive=True):
    """5 年模擬（和 lev8_sim 相同：訊號只剩夏普 1.1、每年 10% 失效、參數那塊不再多賺），同一批抽樣比較切換。部位用原本每筆的編號，換塊＝新的一筆。"""
    from lev8_sim import deco,blocks_
    X={k:deco(k)[1] for k in(1.,.8)}; setk(1.); rng=np.random.default_rng(seed); b=X[1.]; n=len(b['env']); T=[a//10 for a in range(H)]      # 模擬的每天報酬是很多種訊號的平均，天天都有部位 → 當作每 10 天有新的一筆，那時才決定要不要打折
    vol=np.array([b['sig'][max(0,i-60):i].std() if i>20 else b['sig'][:60].std() for i in range(n)]); std=np.array([np.clip(b['sig'][i]/max(.0015,vol[i]),-4,4) for i in range(20,n)]); MZ=std.mean()*252**.5; res={}
    for _ in range(N):
        i=blocks_(rng,n,H); t=int(rng.exponential(10)*252); j=rng.integers(len(b['fk'])); w=(rng.integers(n)+np.arange(H))%n; dead=np.arange(H)>=t; r={}
        for k in(1.,.8):
            y=X[k]; cut=(MZ-1.1)/252**.5*np.maximum(vol,.0015)*k; par=y['rule']-y['env']-y['sig']; r[k]=np.where(dead,y['env'][w],y['env'][i])-(b['env'].mean()-mu/252)*k+np.where(dead,(y['fk'][j]-y['env'])[w],(y['sig']-cut)[i])+np.where(dead,0,par[i]-par.mean())
        z={'h':T,'r10':r[1.],'r8':r[.8]}
        for lab,v in [('不打折',r[1.]),('一律 8 折',r[.8])]+[(o,dd_switch(z,*o)) for o in ((.1,.05),(.15,.05),(.2,.05))]: c=np.cumprod(1+v); res.setdefault(lab,[]).append((c[-1]**.2-1,mdd(v),np.mean(np.abs(v-r[1.])>1e-12)))
    return {k:np.array(v) for k,v in res.items()}
if __name__=='__main__':
    for q,bk in((.1,.05),(.15,.05),(.2,.05)):
        for nm,x in(('2018/8～2026/12',N),('2015/6～2018/8',O)): print(f'{q:.0%}→{bk:.0%}',nm,*when(x,q,bk))
    print('真實訊號與長期假訊號（年化｜回檔）')
    f=lambda g,X:[(cagr(g(x)),mdd(g(x))) for x in X]
    for lab,g in [('不打折',lambda x:x['r10']),('一律 8 折',lambda x:x['r8'])]+[(o,lambda x,o=o:dd_switch(x,*o)) for o in OPTS]:
        a,b=np.array(f(g,NBN)),np.array(f(g,NBO)); l=[g(x) for x in F]; print(f"{str(lab):14s} 新 {cagr(g(N)):5.1f} {mdd(g(N)):5.1f}｜81組新 {np.median(a[:,0]):5.1f} 回檔中位 {np.median(a[:,1]):5.1f} 最差5% {np.percentile(a[:,1],5):5.1f}｜81組舊 {np.median(b[:,0]):4.1f} {np.median(b[:,1]):5.1f}｜假訊號 26 年 {np.median([cagr(v) for v in l]):4.1f} {np.median([mdd(v) for v in l]):5.1f}、5 年碰 −35 {np.mean([hit(v) for v in l])*100:2.0f}%")
    q0=np.mean(json.load(open(os.path.join(SEED,'_seed_full.json')))['ne'])*252
    for mu,nm in((q0,'環境照 2018～2026'),(.06,'環境每年 6%')):
        R=sims(mu); print(nm)
        for k,v in R.items(): print(f"   {str(k):14s} 年化中位 {np.median(v[:,0])*100:4.1f}% 最差一成 {np.percentile(v[:,0],10)*100:4.1f}%  碰 −25% {np.mean(v[:,1]<=-25)*100:2.0f}%  碰 −35% {np.mean(v[:,1]<=-35)*100:2.0f}%")
