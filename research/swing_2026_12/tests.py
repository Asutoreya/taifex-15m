from grid import *
from scipy.stats import norm, skew, kurtosis
R=np.load('R.npy'); names=[tuple(x) for x in json.load(open('names.json'))]; N,T_=R.shape; DT=np.array(D[S0:S1])
ib=names.index(BASE); ip=names.index(PK); I1=names.index(('補0.1','全額')+BASE[2:]); I2=names.index(('不補','波動0.01')+BASE[2:])
sr=lambda x:x.mean(-1)/x.std(-1,ddof=1)*252**.5
# ---------- CSCV / PBO
def cscv(R,S=16,metric='sh'):
    m=R.shape[1]//S*S; B=R[:,:m].astype(np.float64).reshape(len(R),S,-1); n_=B.shape[2]
    s1=B.sum(2); s2=(B**2).sum(2); lg=np.log1p(B).sum(2)
    cs=np.array(list(itertools.combinations(range(S),S//2))); M=np.zeros((len(cs),S)); M[np.arange(len(cs))[:,None],cs]=1
    lam=[];beat=[];oos=[];obase=[];sel=[];pk=[]
    for a in range(0,len(cs),200):
        m1=M[a:a+200]; h=n_*S//2
        def mt(w):
            if metric=='log': return w@lg.T
            mu=w@s1.T/h; va=w@s2.T/h-mu**2; return mu/np.sqrt(va)*252**.5
        I=mt(m1); O_=mt(1-m1); b=I.argmax(1); r=np.arange(len(b))
        ov=O_[r,b]; rk=(O_<ov[:,None]).mean(1); lam+=list(rk); beat+=list(ov>O_[:,ib]); oos+=list(ov); obase+=list(O_[:,ib]); sel+=list(b); pk+=list(O_[:,ip])
    return dict(pbo=np.mean(np.array(lam)<.5),lose=1-np.mean(beat),oos=np.mean(oos),base=np.mean(obase),pk=np.mean(pk),pk_lose=np.mean(np.array(pk)<np.array(obase)),sel=np.array(sel))
for met in('sh','log'):
    for S in(10,16) :
        r=cscv(R if S==16 else R,S,met); from collections import Counter
        print(f"CSCV S={S} 指標{met}: PBO {r['pbo']:.3f}｜挑最好的在另一半輸給現行 {r['lose']:.3f}｜另一半平均 最佳{r['oos']:.3f} 現行{r['base']:.3f} 建議{r['pk']:.3f}（輸現行的機率 {r['pk_lose']:.3f}）")
    c=Counter(names[i][1] for i in r['sel']); print('   被選中的 0050 作法',c.most_common(4)); print('   補槓桿',Counter(names[i][0] for i in r['sel']).most_common(4))
# ---------- DSR
def dsr(x,ntr,vsr):
    T=len(x); s=x.mean()/x.std(ddof=1); g=.5772156649; e0=np.sqrt(vsr)*((1-g)*norm.ppf(1-1/ntr)+g*norm.ppf(1-1/(ntr*np.e)))
    return norm.cdf((s-e0)*np.sqrt(T-1)/np.sqrt(1-skew(x)*s+(kurtosis(x,fisher=False)-1)/4*s*s)), e0*252**.5
vg=(sr(R)/252**.5).var()
for lab,i in(('現行',ib),('建議',ip)):
    x=R[i].astype(float)
    print(lab,'Sharpe',round(sr(x),3),'DSR(只算這次 38,880 組, 標準差',round(vg**.5*252**.5,3),')',[round(float(q),4) for q in dsr(x,N,vg)],' DSR(連同前一輪約 24 萬次、訊號參數 Sharpe 標準差 0.35)',[round(float(q),4) for q in dsr(x,240000+N,(.35/252**.5)**2)],' 標準差 0.45',[round(float(q),4) for q in dsr(x,240000+N,(.45/252**.5)**2)])
# 差額（建議−現行，同波動）的 DSR
def diff(i):
    a=R[i].astype(float); b=R[ib].astype(float); return a*(b.std()/a.std())-b
DS=np.array([sr(diff(i)) if i!=ib else 0. for i in range(0,N,7)]); vd=(DS/252**.5).var()
for lab,i in(('補槓桿',I1),('0050 波動',I2),('兩個都加',ip)):
    d=diff(i); raw=R[i].astype(float)-R[ib]; print(lab,'同波動差額 Sharpe',round(sr(d),3),'t',round(d.mean()/d.std(ddof=1)*T_**.5,2),'DSR',[round(float(q),3) for q in dsr(d,N,vd)],'｜不調波動的差額 t',round(raw.mean()/raw.std(ddof=1)*T_**.5,2))
# ---------- 前後半、各年
h=T_//2
for lab,i in(('現行',ib),('補槓桿',I1),('0050 波動',I2),('兩個都加',ip)):
    x=R[i].astype(float); w=lambda z:(np.prod(1+z)**(252/len(z))-1)*100
    def dd(z): e=np.cumprod(np.append(1,1+z)); return (e/np.maximum.accumulate(e)-1).min()*100
    yrs=[y for y in sorted(set(s[:4] for s in DT))]; ym=np.array([s[:4] for s in DT])
    print(f'{lab:8s} 前半 Sh{sr(x[:h]):.2f} 年化{w(x[:h]):.0f}% DD{dd(x[:h]):.1f} ｜後半 Sh{sr(x[h:]):.2f} 年化{w(x[h:]):.0f}% DD{dd(x[h:]):.1f}｜各年',{y[2:]:(round((np.prod(1+x[ym==y])-1)*100),round(dd(x[ym==y]),1)) for y in yrs})
