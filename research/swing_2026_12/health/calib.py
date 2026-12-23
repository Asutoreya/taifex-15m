"""把握度的校準：黃燈／紅燈的誤報和抓到的時間、和「交易 R 的 CUSUM」「帳戶回檔」在同一誤報率下比較、亮燈後怎麼做、平常倍數打折。
先跑 python health/seed.py <oldf> health/_cache/seed，再 python health/calib.py（約 2 分鐘，要 numba）。"""
from common import *
import json
from numba import njit
q=json.load(open(os.path.join(SEED,'_seed_full.json'))); D=q['nd']; n=len(D); env,sig,rule,FK,so=(np.array(q[k]) for k in('ne','ns','nr','fk','os')); par=rule-env-sig; ix={d:i for i,d in enumerate(D)}
@njit
def conf(x,p0,sr,h,rv,vmin=.0015,vn=60,clip=4.):
    m=sr/252**.5; lam=1-(1-h)**(1/252); rho=1-(1-rv)**(1/252); p=p0; o=np.empty(len(x))
    for i in range(len(x)):
        a=max(0,i-vn)
        if i-a>=20: z=min(clip,max(-clip,x[i]/max(vmin,x[a:i].std()))); p=p*(1-lam)+(1-p)*rho; e=np.exp(m*z-m*m/2); p=p*e/(p*e+1-p)
        o[i]=p
    return o
vol=np.array([sig[max(0,i-60):i].std() if i>20 else sig[:60].std() for i in range(n)]); std=np.array([np.clip(sig[i]/max(.0015,vol[i]),-4,4) for i in range(20,n)]); MZ=std.mean()*252**.5; SR=1.1
first=lambda x:(lambda w:w[0]+1 if len(w) else np.inf)(np.nonzero(x)[0])      # 第幾天第一次成立
def blocks(rng,H): return np.concatenate([(rng.integers(n)+np.arange(60))%n for _ in range(H//60+1)])[:H]
alive=lambda i,sr=SR:sig[i]-(MZ-sr)/252**.5*np.maximum(vol[i],.0015)      # 訊號還有效，但平均降到指定的夏普
FE=FK-env                                                               # 假訊號的「訊號那一塊」
def thresholds():
    rng=np.random.default_rng(7); H=1068; print('標準化後訊號的年化夏普 %.2f；有效設 1.1＝打 %.0f 折'%(MZ,SR/MZ*10))
    dead=lambda:FE[rng.integers(len(FE))][(rng.integers(n)+np.arange(H))%n]
    A=np.array([conf(alive(blocks(rng,H)),.9,1.1,.1,.1)[60:] for _ in range(6000)]); Q=np.array([conf(np.r_[alive(blocks(rng,120)),dead()[:H-120]],.9,1.1,.1,.1)[120:] for _ in range(6000)])
    for th,nm in((.6,'黃燈'),(.4,'紅燈')):
        d=np.array([first(x<th) for x in Q]); print(f'{nm} <{th}：誤報 1 年 {np.mean(A[:,:252].min(1)<th)*100:.0f}%、2 年 {np.mean(A[:,:504].min(1)<th)*100:.0f}%；失效後 1／2／3 年抓到 {np.mean(d<=252)*100:.0f}／{np.mean(d<=504)*100:.0f}／{np.mean(d<=756)*100:.0f}%，中位 {np.median(d)/21:.0f} 個月')
DS=[b['d'] for b in TX]; ATR0={DS[i]:TX[i-1]['atr'] for i in range(1,len(DS))}; CAL=[d for d in sorted(ZT) if d>='2018-08-01']
def tr(k):          # 真訊號（k=0）或錯開 k 天的交易 R（做多＋外資轉空後放空，1R＝2ATR），按出場日排
    z,o=(ZT,ZO) if not k else (shiftz({d:ZT[d] for d in CAL},CAL,k),shiftz({d:ZO[d] for d in CAL if d in ZO},CAL,k)); R_,_,_=bt('new',z,o)
    return [(t['exitDate'],t['R']) for t in R_['txL'][1]]+[(t['exitDate'],(t['entry']-t['exit'])/(2*ATR0[t['entryDate']])) for t in R_['runs'] if t['exitDate']]
def compare(TL):
    rng=np.random.default_rng(21); day=lambda tl:(lambda a:[a[ix[d]].append(r) for d,r in tl if d in ix] and a)([[] for _ in range(n)]); T0,TF=day(TL[0]),[day(t) for t in TL[1:]]
    allR=np.array([t for a in T0 for t in a]); mu,sd=allR.mean(),allR.std(); mf=np.mean([t for a in TF for b in a for t in b]); H=1008; k=SR/MZ; print('交易平均 R：真 %.2f、假 %.2f'%(mu,mf))
    def world(dead):
        i=blocks(rng,H+60); s=alive(i); r=env[i]+s+par[i]-par.mean(); t=[[mf+(x-mu)+k*(mu-mf) for x in T0[j]] for j in i]
        if dead: j=rng.integers(len(FK)); w=(rng.integers(n)+np.arange(H))%n; s=np.r_[s[:60],FE[j][w]]; r=np.r_[r[:60],FK[j][w]]; b=TF[rng.integers(len(TF))]; t=t[:60]+[b[x] for x in w]
        u=0.; cu=np.empty(H)
        for x in range(H):
            for y in t[60+x]: u=max(0.,u+(mu*mu/2-mu*y)/sd**2)
            cu[x]=u
        v=np.cumprod(1+r[60:]); return 1-conf(s,.9,1.1,.1,.1)[60:],cu,np.maximum.accumulate(1-v/np.maximum.accumulate(np.r_[1.,v])[1:])
    A=[world(False) for _ in range(4000)]; Q=[world(True) for _ in range(4000)]
    for j,nm in enumerate(('把握度','交易 R 的 CUSUM','帳戶回檔')):
        h=np.quantile([a[j][:504].max() for a in A],.9); f=np.array([first(x[j]>h) for x in Q]); print(f'2 年誤報 10%：{nm} 1／2／3 年抓到 {np.mean(f<=252)*100:.0f}／{np.mean(f<=504)*100:.0f}／{np.mean(f<=756)*100:.0f}%，中位 {np.median(f)/21:.0f} 個月')
def policy():
    rng=np.random.default_rng(7)
    def world(mu):
        H=1260; i=blocks(rng,H); T=int(rng.exponential(10)*252); j=rng.integers(len(FK)); w=(rng.integers(n)+np.arange(H))%n; dead=np.arange(H)>=T
        e=np.where(dead,env[w],env[i])-(env.mean()-mu/252); s=np.where(dead,FE[j][w],alive(i)); return s,e+s+np.where(dead,0,par[i]-par.mean())
    def go(s,r,kind):
        p=conf(np.r_[so[-60:],s],.9,1.1,.1,.1)[60:]; k=np.ones(len(r)); st_=1.
        for i in range(1,len(r)):
            if p[i-1]<.4: st_={'不管':1.,'紅燈停掉':0.,'紅燈減半':.5}[kind]
            elif p[i-1]>=.6: st_=1.
            k[i]=st_
        x=k*r; return np.cumprod(1+x)[-1],mdd(x)
    g=lambda v:(v**.2-1)*100
    for mu,nm in((env.mean()*252,'環境照 2018～2026'),(.06,'環境每年 6%')):
        W=[world(mu) for _ in range(1500)]
        for kind in('不管','紅燈停掉','紅燈減半'): x=np.array([go(s,r,kind) for s,r in W]); print(f'{nm} {kind}：年化中位 {g(np.median(x[:,0])):.0f}%、回檔中位 {np.median(x[:,1]):.0f}%、最差一成 {np.percentile(x[:,1],10):.0f}%')
        W=[world(mu)[1] for _ in range(3000)]
        for k in(1.,.8,.67,.5): x=np.array([(np.cumprod(1+k*r)[-1],mdd(k*r)) for r in W]); print(f'{nm} 倍數 ×{k}：年化中位 {g(np.median(x[:,0])):.0f}%、5 年內碰 −35% {np.mean(x[:,1]<=-35)*100:.0f}%')
if __name__=='__main__':
    thresholds()
    with Pool(2) as P: TL=P.map(tr,[0]+HL.shifts(len(CAL)))
    compare(TL); policy()
