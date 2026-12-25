"""60 分K KD 突破順勢（B）原封不動放到其他期交所商品（日盤 60 分K、換月用同合約前一天收盤接起來）。
和 TX 同期、同樣只用日盤 60 分K 的版本對照；再看扣掉大盤之後個股期有沒有。成本：指數期 0.04%、個股期 0.12%（來回）。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
CO={'TE':.0004,'TF':.0004,'MTX':.0003,'TX':.00025,'XIF':.0010,'T5F':.0010,'GTF':.0010,'ZEF':.0004,'ZFF':.0004}
def bars(q):
    """日盤 5 根 60 分K：以累積調整後的價格；回傳 (nd,5) 的 h l c 與調整倍數 adj（每天一個）"""
    O,H,L,C,V=(q.dO,q.dH,q.dL,q.dC,np.nan_to_num(q.dV)); n=O.shape[0]; h=np.full((n,5),np.nan); l=h.copy(); c=h.copy()
    HH=np.where(V>0,H,np.nan); LL=np.where(V>0,L,np.nan); CC=np.where(V>0,C,np.nan)
    for b in range(5): s=slice(b*60,b*60+60); h[:,b]=np.nanmax(HH[:,s],1); l[:,b]=np.nanmin(LL[:,s],1); x=CC[:,s]; k=59-np.argmax(np.isfinite(x)[:,::-1],1); c[:,b]=np.where(np.isfinite(x).any(1),x[np.arange(n),k],np.nan)
    adj=np.ones(n); a=1.; last=np.nan
    for i in range(n):
        if not np.isfinite(q.CL[i]): adj[i]=a; continue
        if np.isfinite(last) and np.isfinite(q.PC0[i]) and q.PC0[i]>0: a*=last/q.PC0[i]   # 換月：讓新合約昨收＝舊合約昨收
        adj[i]=a; last=q.CL[i]
    return h,l,c,adj
def kdtr(q,hi=80,lo=20,sl=.75,tp=.5,cap=None,h_=1):
    h,l,c,adj=bars(q); n=len(adj); A=adj[:,None]; hh,ll,cc=(h*A).ravel(),(l*A).ravel(),(c*A).ravel(); ok=np.flatnonzero(np.isfinite(cc)); H_,L_,C_=hh[ok],ll[ok],cc[ok]; K=np.full(len(ok),50.)
    for i in range(8,len(ok)): a,b=H_[i-8:i+1].max(),L_[i-8:i+1].min(); K[i]=K[i-1]*2/3+(100*(C_[i]-b)/(a-b) if a>b else 50.)/3
    s=np.zeros(len(ok)); s[1:]=np.where((K[1:]>hi)&(K[:-1]<=hi),1,np.where((K[1:]<lo)&(K[:-1]>=lo),-1,0)); s[:50]=0
    day,b=ok//5,ok%5; m=(s!=0)&(b<4); r,ent,sd=day[m],(b[m]+1)*60,s[m].astype(int); out=[]; busy=(-1,-1)
    O,H,L,C,V=q.dO,q.dH,q.dL,q.dC,np.nan_to_num(q.dV); has=np.flatnonzero(np.isfinite(q.CL)); nx=dict(zip(has[:-1],has[1:]))
    for i,j,side in zip(r,ent,sd):
        if (i,j)<=busy or not np.isfinite(q.PAp[i]) or q.PAp[i]<=0: continue
        j0=j
        while j<=298 and not V[i,j]>0: j+=1
        if j>298: continue
        e=O[i,j]; a=q.PAp[i]*e; st,tg=e-side*sl*a,e+side*tp*a; ex=None; d2=i; f=1.; jj=j
        for leg in range(h_+1):
            end=min(LASTD[d2],298)
            for t in range(jj,end+1):
                if not V[d2,t]>0: continue
                op,hx,lx,cx=O[d2,t]*f,H[d2,t]*f,L[d2,t]*f,C[d2,t]*f; last=cx
                if not (leg==0 and t==j):
                    if side*(op-st)<=0: ex=op; break
                    if side*(op-tg)>0: ex=op; break
                if side*((lx if side>0 else hx)-st)<=0: ex=st; break
                if side*((hx if side>0 else lx)-tg)>3e-5*e: ex=tg; break
            if ex is not None: break
            if d2 not in nx or leg==h_: break
            pcl=q.CL[d2]*f; d2=nx[d2]; jj=0
            if not (np.isfinite(q.PC0[d2]) and q.PC0[d2]>0): break
            f=pcl/q.PC0[d2]                                       # 換月時換成同一個基準
        if ex is None: ex=last; t=end
        busy=(d2,t); out.append((i,j,side,side*(ex/e-1)/q.PAp[i],q.PAp[i]))
    return np.array(out,float).reshape(-1,5)
def show(nm,R,cost,mk=None):
    x=R[:,3]-cost/R[:,4]; y=YR[R[:,0].astype(int)]; s=STATE[R[:,0].astype(int)]; b=BELOW[R[:,0].astype(int)]; g=lambda m:'%4d筆 %+.3f t%4.1f'%(m.sum(),x[m].mean(),tstat(x[m])) if m.sum()>5 else '%d'%m.sum()
    print('%-5s 全部 %s 勝%4.1f%% ｜毛利 %+.3f ｜11-14 %s ｜15-18 %s ｜19-23 %s ｜季線下 %s ｜空手 %s'%(nm,g(np.ones(len(x),bool)),100*(x>0).mean(),R[:,3].mean(),g(y<=2014),g((y>=2015)&(y<=2018)),g(y>=2019),g(b),g(s=='flat')))
if __name__=='__main__':
    for k in ('TX','MTX','TE','TF','XIF','T5F','GTF'):
        try: q=prod(k); show(k,kdtr(q),CO.get(k,.0012))
        except Exception as e: print(k,'ERR',repr(e)[:150])
