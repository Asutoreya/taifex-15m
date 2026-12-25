"""訊號庫：輸入一個標的的收盤（可有高低），輸出一堆「今天收盤決定、明天的部位」。全部只用當天以前的資料。"""
import numpy as np, numba as nb
@nb.njit(cache=True)
def sma(x,n):
    o=np.full(len(x),np.nan); s=0.
    for i in range(len(x)):
        s+=x[i]
        if i>=n: s-=x[i-n]
        if i>=n-1: o[i]=s/n
    return o
@nb.njit(cache=True)
def ema(x,n):
    a=2./(n+1); o=np.empty(len(x)); o[0]=x[0]
    for i in range(1,len(x)): o[i]=o[i-1]+a*(x[i]-o[i-1])
    return o
@nb.njit(cache=True)
def rsi(x,n):
    o=np.full(len(x),np.nan); u=d=0.
    for i in range(1,len(x)):
        c=x[i]-x[i-1]; p=c if c>0 else 0.; q=-c if c<0 else 0.
        if i<=n: u+=p/n; d+=q/n
        else: u=(u*(n-1)+p)/n; d=(d*(n-1)+q)/n
        if i>=n: o[i]=100. if d==0 else 100-100/(1+u/d)
    return o
@nb.njit(cache=True)
def rollmax(x,n):
    o=np.full(len(x),np.nan)
    for i in range(n-1,len(x)): o[i]=np.max(x[i-n+1:i+1])
    return o
@nb.njit(cache=True)
def rollmin(x,n):
    o=np.full(len(x),np.nan)
    for i in range(n-1,len(x)): o[i]=np.min(x[i-n+1:i+1])
    return o
@nb.njit(cache=True)
def donch(c,N,M):
    """收盤創 N 日新高做多、跌破 M 日低出場；反向同理。回傳 -1/0/1。"""
    p=np.zeros(len(c)); s=0
    for i in range(N,len(c)):
        hN=np.max(c[i-N:i]); lN=np.min(c[i-N:i]); hM=np.max(c[i-M:i]); lM=np.min(c[i-M:i])
        if s==1 and c[i]<lM: s=0
        if s==-1 and c[i]>hM: s=0
        if c[i]>hN: s=1
        elif c[i]<lN: s=-1
        p[i]=s
    return p
@nb.njit(cache=True)
def mr(ind,lo,ex,mh,flt):
    """ind<lo 買，ind>ex 或抱滿 mh 天賣。flt：可以進場。"""
    p=np.zeros(len(ind)); s=0; k=0
    for i in range(len(ind)):
        if s:
            k+=1
            if ind[i]>ex or k>=mh: s=0
        if not s and ind[i]<lo and flt[i]: s=1; k=0
        p[i]=s
    return p
@nb.njit(cache=True)
def hold(ev,h):
    p=np.zeros(len(ev)); k=0; s=0.
    for i in range(len(ev)):
        if ev[i]!=0: s=ev[i]; k=h
        if k>0: p[i]=s; k-=1
    return p
def library(c,vol):
    """c：收盤（連續、還原）。vol：日波動。回傳 [(名稱, 族, 參數群, 部位)]。"""
    n=len(c); out=[]; one=np.ones(n); T=np.ones(n,bool)
    def modes(nm,fam,s):
        s=np.nan_to_num(s); out.append((nm+'|L',fam,'L',np.maximum(s,0))); out.append((nm+'|S',fam,'S',np.minimum(s,0))); out.append((nm+'|LS',fam,'LS',s))
    out.append(('抱著|L','抱著','L',one)); out.append(('抱著|S','抱著','S',-one))
    M={k:sma(c,k) for k in(5,10,20,30,40,50,60,80,100,120,150,200,250)}
    for k in(10,20,30,40,50,60,80,100,120,150,200,250): modes(f'站上{k}日線','均線',np.where(np.isnan(M[k]),0,np.sign(c-M[k])))
    for a,b in((5,20),(10,30),(10,50),(20,60),(20,100),(50,200),(20,120),(60,120),(60,250)):
        m1=M.get(a) if a in M else sma(c,a); m2=M.get(b) if b in M else sma(c,b); modes(f'均線{a}/{b}','均線交叉',np.where(np.isnan(m2),0,np.sign(m1-m2)))
    for N in(10,20,40,55,80,100,150,200): modes(f'突破{N}日','突破',donch(c,N,max(N//2,5)))
    for k in(5,10,20,40,60,90,120,180,250):
        s=np.full(n,np.nan); s[k:]=np.sign(c[k:]/c[:-k]-1); modes(f'{k}日動能','動能',s)
    for f,sl in((8,32),(16,64),(32,128),(64,256)):       # 連續型趨勢（EWMAC，截在 ±1）
        s=(ema(c,f)-ema(c,sl))/(c*vol*np.sqrt(sl)); modes(f'EWMAC{f}/{sl}','連續趨勢',np.clip(np.nan_to_num(s)*2,-1,1))
    up200=np.nan_to_num(c>M[200]).astype(bool)&~np.isnan(M[200])
    for k in(2,3,5,14):
        R=rsi(c,k); R=np.where(np.isnan(R),50,R)
        for lo in((5,10,20,30) if k<14 else(30,35,40)):
            for ex in(50,70):
                for flt,fn in((T,''),(up200,'+200上')):
                    out.append((f'RSI{k}<{lo}出{ex}{fn}|L','超跌買','L',mr(R,lo,ex,10,flt)))
                out.append((f'RSI{k}>{100-lo}出{100-ex}|S','超漲空','S',-mr(100-R,lo,ex,10,T)))
                out.append((f'RSI{k}>{100-lo}出{100-ex}+200下|S','超漲空','S',-mr(100-R,lo,ex,10,~up200)))
    r=np.zeros(n); r[1:]=c[1:]/c[:-1]-1
    for k in(1,2,3,5,10):
        rk=np.zeros(n); rk[k:]=c[k:]/c[:-k]-1; z=rk/(vol*np.sqrt(k)); z=np.nan_to_num(z)
        for x in(1.,1.5,2.,2.5):
            for h in(1,3,5,10):
                dn=np.where(z<-x,1.,0.); u=np.where(z>x,1.,0.)
                out.append((f'{k}日跌{x}σ買{h}天|L','急跌買','L',hold(dn,h))); out.append((f'{k}日跌{x}σ空{h}天|S','急跌追空','S',-hold(dn,h)))
                out.append((f'{k}日漲{x}σ買{h}天|L','急漲追多','L',hold(u,h))); out.append((f'{k}日漲{x}σ空{h}天|S','急漲空','S',-hold(u,h)))
    for k in(20,60,120,250):                              # 離高點、離低點
        hi=rollmax(c,k); lo=rollmin(c,k)
        for x in(.05,.1,.2): out.append((f'離{k}日高{int(x*100)}%內|L','近高點','L',np.nan_to_num(c>=hi*(1-x)).astype(float)*~np.isnan(hi))); out.append((f'離{k}日高超過{int(x*100)}%|L','深跌抱','L',np.nan_to_num(c<hi*(1-x)).astype(float)))
    return out
