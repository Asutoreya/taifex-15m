"""多條件隨機組合：進場、出場、停損、放空、0050、加大一起隨機搭配（含不同加總法、兩個條件同時成立）。
R＝完全置換（只用總和），S＝補強（現行規則用真 z，總和加在上面）。"""
from a1 import *
import time,pickle
HOWS=('sum','w','big','cnt'); NL=(2,3,4,5,6,8,10,12,15,20); CX=CN[1:]; ST5=((2.,3.),(3.,4.),(1.5,2.5),(2.,4.),(3.,3.))
def gen(n,seed):
    r=np.random.default_rng(seed); P=[]; ch=lambda L:L[r.integers(len(L))]
    for i in range(n):
        R=r.random()<.5
        P.append(dict(R=R,src=ch(SR),how=ch(HOWS),N=ch(NL),a=ch(AS),en=ch(('換',) if R else ('不變','或','且')),c1=ch(CX) if r.random()<.6 else None,c2=ch(CX) if r.random()<.35 else None,
          ex=ch(('總和','總和或漲不動') if R else('不變','或','且')),N2=ch(NL),b=ch((0.,.3,.5,.75,1.,1.25,1.5,1.75)),st=ch(ST5) if r.random()<.4 else (2.,3.),
          sh=r.random()<.35,N3=ch(NL),b3=ch((.5,.75,1.,1.25,1.5,1.75)),sc=ch(('不限','月線下','季線下','季線上','200日線下')),h=ch((2,5,10,20,0)),post=r.random()<.8,
          et=r.random()<.35,N4=ch(NL),b4=ch((0.,.3,.5,.75,1.,1.25)),bo=r.random()<.25,N5=ch(NL),a5=ch((.5,.75,1.,1.25,1.5,2.)),bm=ch((1.25,1.5))))
    return P
class Ev:
    def __init__(e,s,z,zo,zS,oS,seg):
        e.s,e.z,e.zo=s,z,zo; e.zS,e.oS=zS,oS; e.b=s.base(z,zo); e.c={}; e.old=seg=='old'; m20=pd.Series(s.c).rolling(20).mean().values
        e.SC={'不限':np.ones(s.n,bool),'月線下':s.c<m20,'季線下':~s.up,'季線上':s.up,'200日線下':np.nan_to_num(s.c/s.ma200)<1}
    def S(e,src,N,how):
        k=(src,N,how)
        if k not in e.c:
            f=lambda:zroll(e.zS,N,how)/N; g=lambda:zroll(e.oS,N,how)/N
            x=f() if src=='期貨' or e.old else g() if src=='選擇權' else (f()+g())/2; e.c[k]=(np.nan_to_num(x,nan=0.),~np.isnan(x))
        return e.c[k]
    def C(e,src,N):
        k=('c',src,N)
        if k not in e.c: e.c[k]=conds(e.s,e.zS if src!='選擇權' or e.old else e.oS,N,e.S(src,N,'sum')[0])
        return e.c[k]
    def run(e,p,**kk):
        s=e.s; T,ok=e.S(p['src'],p['N'],p['how']); en=ok&(T>=p['a']); C=e.C(p['src'],p['N'])
        for c in(p['c1'],p['c2']):
            if c: en=en&C[c]
        U,ok2=e.S(p['src'],p['N2'],p['how']); xo=ok2&(U<=-p['b']); e0,x0=e.b
        if p['R']:
            if p['ex']=='總和或漲不動': xo=xo|(ok&(T<=0)&(s.c<np.r_[np.full(10,np.inf),s.c[:-10]]))
            ent,ext=en,xo
        else:
            ent={'不變':e0,'或':e0|en,'且':e0&en}[p['en']]; ext={'不變':x0,'或':x0|xo,'且':x0&xo}[p['ex']]
        kw=dict(k0=p['st'][0],tr=p['st'][1],poston=1. if p['post'] else 0.)
        if p['sh']:
            V,ok3=e.S(p['src'],p['N3'],p['how']); se=ok3&(V<=-p['b3'])&e.SC[p['sc']]&~ent; kw.update(sent=se,shold=p['h'],strl=3. if p['h'] in(0,20) else 0.,sext=(V>=0) if p['h']==0 else None)
        if p['et']: W_,ok4=e.S(p['src'],p['N4'],p['how']); kw.update(em=np.where(ok4&(W_<=-p['b4']),0.,1.))
        if p['bo']: B5,ok5=e.S(p['src'],p['N5'],p['how']); kw.update(bst=ok5&(B5>=p['a5']),bmul=p['bm'])
        return s.run(ent&~ext,ext,**kw,**kk)
_S={}
def dat(seg):
    if seg not in _S: _S[seg]=data(seg)
    return _S[seg]
def job(a):
    seg,seed,n,k=a; s,z,zo=dat(seg); zS,oS=(z,zo) if not k else (shift(s,z,k),shift(s,zo,k)); E=Ev(s,z,zo,zS,oS,seg); P=gen(n,seed)
    if k: P=[p for p in P if not p['R']]
    return np.array([E.run(p) for p in P],np.float32)
def shift(s,x,k):
    I=np.flatnonzero(~np.isnan(x)); o=x.copy(); o[I]=np.roll(x[I],k); return o
if __name__=='__main__':
    t=time.time(); M,CH=60000,24; n=M//CH; s,z,zo=dat('new'); B=bline(s,z,zo); so,zp,nn=dat('old'); Bo=bline(so,zp,nn)
    with Pool(4) as P:
        A=np.concatenate(P.map(job,[('new',i,n,0) for i in range(CH)],chunksize=1)); O=np.concatenate(P.map(job,[('old',i,n,0) for i in range(CH)],chunksize=1)); print(M,'種',round(time.time()-t),'秒')
        m=int((~np.isnan(z)).sum()); F=P.map(job,[('new',i,n,int(k)) for k in np.linspace(60,m-60,40) for i in range(4)],chunksize=2)
    PP=sum((gen(n,i) for i in range(CH)),[]); R=np.array([p['R'] for p in PP]); pickle.dump((PP,A,O),open('/tmp/w/c1.pkl','wb')); D=A-B; Do=O-Bo; print('現行',B.round(2),'舊',Bo.round(2),round(time.time()-t),'秒')
    f=lambda p:' '.join(f'{k}={v}' for k,v in p.items() if v not in(None,False) and not(k in('N3','b3','sc','h') and not p['sh']) and not(k in('N4','b4') and not p['et']) and not(k in('N5','a5','bm') and not p['bo']))
    for nm,g in(('完全置換',R),('補強',~R)):
        c1=g&(D[:,1]>=.03)&(D[:,0]>=0); c2=c1&(D[:,4]>=0)&(D[:,6]>=0); c3=c2&(Do[:,1]>=0); w=g&(D[:,1]>0)&(D[:,0]>0)
        print(f'## {nm} {g.sum()} 種：中位 {np.median(A[g,0]):.0f}%/{np.median(A[g,1]):.2f}/{np.median(A[g,2]):.0f}；年化、夏普都贏 {w.sum()}（{w.sum()/g.sum():.2%}）；夏普+0.03 {c1.sum()}；兩段都不差 {c2.sum()}；舊段也不差 {c3.sum()}')
        for i in sorted(np.flatnonzero(g),key=lambda i:-A[i,1])[:3]: print('   夏普最好',A[i].round(2),'舊',O[i,:3].round(2),f(PP[i]))
        for i in sorted(np.flatnonzero(c3),key=lambda i:-A[i,1])[:6]: print('   過前四關',A[i].round(2),'舊',O[i,:3].round(2),f(PP[i]))
    # 補強：假訊號（前 4 批 1 萬種）
    PQ=[p for i in range(4) for p in gen(n,i)]; g=np.array([not p['R'] for p in PQ]); a=A[:4*n][g]-B; F=[np.concatenate(F[i:i+4])-B for i in range(0,len(F),4)]
    sc=lambda d:((d[:,1]>=.03)&(d[:,0]>=0)&(d[:,4]>=0)&(d[:,6]>=0)); bs=lambda d:np.where(sc(d),d[:,1],-9).max()
    fb=np.array([bs(x) for x in F]); fc=np.array([sc(x).sum() for x in F]); print(f'補強 {g.sum()} 種的假訊號 {len(F)} 份：真的最好 {bs(a):+.3f} 假的最好中位 {np.median(fb):+.3f}，追上 {np.mean(fb>=bs(a)):.0%}；過前三關 真的 {sc(a).sum()} 假的中位 {np.median(fc):.0f}，追上 {np.mean(fc>=sc(a).sum()):.0%}',round(time.time()-t),'秒')
