"""帳戶：快速翻轉的單加大，和「每一筆都用同樣平均倍數」比（贏不過後者＝不是挑對時機，只是槓桿變大）。
用法：python acct.py base｜nb new｜nb old｜rand｜fake"""
from lib import *
CASE=(('放空（多單抱 ≤5 天被翻）','kp',1),('放空（z 離 ≥1.5 ≤5 天）','kp',2),('做多（z 離 ≤−1.5 ≤5 天）','kl',0))
def pair(R_,tx,s0,tg,kw,k):
    ids=[t['entryDate'] for t in R_['txL'][1]] if kw=='kl' else [r['entryDate'] for r in R_['runs']]
    f=lambda d:k if tg.get(d,99)<=FAST else 1.; m=np.mean([f(d) for d in ids]) if ids else 1.; return s4(A(R_,tx,s0,**{kw:f})),s4(A(R_,tx,s0,**{kw:lambda d:m})),m
def both(R_,tx,s0,t,k):
    fl=lambda d:k if t[0].get(d,99)<=FAST else 1.; fp=lambda d:k if t[1].get(d,99)<=FAST else 1.; ml=np.mean([fl(x['entryDate']) for x in R_['txL'][1]]); mp=np.mean([fp(x['entryDate']) for x in R_['runs']]) if R_['runs'] else 1.
    return s4(A(R_,tx,s0,fl,fp)),s4(A(R_,tx,s0,lambda d:ml,lambda d:mp))
def nb(a):
    seg,p=a; z,o=zz(p); R_,tx,s0=run(seg,z,o); t=tags(R_,tx,z); return [s4(A(R_,tx,s0))]+[np.subtract(*pair(R_,tx,s0,t[i],kw,k)[:2]) for _,kw,i in CASE for k in (1.5,.5)]+[np.subtract(*both(R_,tx,s0,t,1.5)),both(R_,tx,s0,t,1.5)[0]-s4(A(R_,tx,s0))]
def rnd(a):
    kw,i,seed=a; R_,tx,s0=C_; ids=[t['entryDate'] for t in R_['txL'][1]] if kw=='kl' else [r['entryDate'] for r in R_['runs']]
    p=set(np.random.default_rng(seed).choice(ids,sum(T_[i][d]<=FAST for d in ids),replace=False)); return s4(A(R_,tx,s0,**{kw:lambda d:1.5 if d in p else 1.}))
def dif(src,tg): a=[v for d,v in src.items() if tg[d]<=FAST]; b=[v for d,v in src.items() if tg[d]>FAST]; return np.mean(a)-np.mean(b) if a and b else np.nan
def fk(a):
    seg,k=a; lo,hi=(S0,END_) if seg=='new' else (O0,O1); dz=[b['d'] for b in TXP if lo<=b['d']<=hi]; z=shiftz(ZP,dz,k); R_,tx,s0=run(seg,z,shiftz(ZOP,dz,k) if seg=='new' else {}); t=tags(R_,tx,z); return dif(lR(R_),t[0]),dif(ppct(R_),t[1]),dif(ppct(R_),t[2])
if __name__=='__main__':
    m=sys.argv[1]
    if m=='base':
        for seg in ('new','old'):
            R_,tx,s0=run(seg); a,b=account(R_,tx,cap=4e9,mult=10.,start=s0),A(R_,tx,s0); assert max(abs(x[1]-y[1]) for x,y in zip(a,b))<1e-9; t=tags(R_,tx,ZP); print(seg,'基準 年化 %.1f 夏普 %.2f 回檔 %.1f'%tuple(s4(b)))
            for nm,kw,i in CASE:
                for k in (1.25,1.5,.5): x,y,mm=pair(R_,tx,s0,t[i],kw,k); print(f'  {nm} ×{k}：{x[0]:.1f}／{x[1]:.3f}／{x[2]:.1f}｜每筆 ×{mm:.2f}：{y[0]:.1f}／{y[1]:.3f}／{y[2]:.1f}')
            for k in (1.25,1.5): x,y=both(R_,tx,s0,t,k); print(f'  兩個方向都 ×{k}：{x[0]:.1f}／{x[1]:.3f}／{x[2]:.1f}｜同平均：{y[0]:.1f}／{y[1]:.3f}／{y[2]:.1f}')
    if m=='nb':
        seg=sys.argv[2]
        with Pool(2) as P: M=np.array(P.map(nb,[(seg,p) for p in NB],chunksize=3))
        print(seg,'81 組基準中位 年化 %.1f 夏普 %.2f 回檔 %.1f'%tuple(np.median(M[:,0],0)))
        for j,l in enumerate([f'{nm} ×{k} 比同平均' for nm,_,_ in CASE for k in (1.5,.5)]+['兩個方向都 ×1.5 比同平均','兩個方向都 ×1.5 比不加大']): d=M[:,j+1]; print(f'  {l}：年化 {np.median(d[:,0]):+.1f}（{np.mean(d[:,0]>0)*100:.0f}% 較好） 夏普 {np.median(d[:,1]):+.3f}（{np.mean(d[:,1]>0)*100:.0f}%） 回檔 {np.median(d[:,2]):+.1f}（{np.mean(d[:,2]>0)*100:.0f}%）')
    if m=='rand':
        C_=run('new'); T_=tags(C_[0],C_[1],ZP)
        with Pool(2) as P:
            for nm,kw,i in (CASE[0],CASE[2]): x=pair(*C_,T_[i],kw,1.5)[0]; q=np.array(P.map(rnd,[(kw,i,s) for s in range(400)],chunksize=20)); print(f'{nm} ×1.5 真的 {x[0]:.1f}／{x[1]:.3f}；隨機挑同樣筆數 400 次 中位 {np.median(q[:,0]):.1f}／{np.median(q[:,1]):.3f}，年化贏過真的 {np.mean(q[:,0]>=x[0])*100:.0f}%、夏普 {np.mean(q[:,1]>=x[1])*100:.0f}%')
    if m=='fake':
        with Pool(2) as P:
            for seg,ks in (('new',range(20,1980,40)),('old',range(15,765,15))):
                q=np.array(P.map(fk,[(seg,k) for k in ks],chunksize=5)); R_,tx,s0=run(seg); t=tags(R_,tx,ZP)
                for j,(l,v) in enumerate((('多單 R 快−慢',dif(lR(R_),t[0])),('放空 % 快−慢（抱幾天）',dif(ppct(R_),t[1])),('放空 % 快−慢（z 離幾天）',dif(ppct(R_),t[2])))): w=q[:,j]; w=w[~np.isnan(w)]; print(seg,l,f'真的 {v:+.2f}；錯開日期 {len(w)} 份 5～95% {np.percentile(w,5):+.2f}～{np.percentile(w,95):+.2f}，≥ 真的 {np.mean(w>=v)*100:.0f}%')
