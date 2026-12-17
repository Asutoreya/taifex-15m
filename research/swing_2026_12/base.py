"""重現現行規則（Python 參考版，逐日、整數口數、逐日結算）。"""
import json, bisect, sys
import numpy as np
from data import *
T=tx_rows(); D=sorted(T); n=len(D); O,H,L,C=[np.array([T[d][k] for d in D]) for k in range(4)]
A=np.full(n,np.nan)
for i in range(20,n): A[i]=np.mean([max(H[k]-L[k],abs(H[k]-C[k-1]),abs(L[k]-C[k-1])) for k in range(i-19,i+1)])
MA=np.full(n,np.nan)
for i in range(59,n): MA[i]=C[i-59:i+1].mean()
E=etf_yahoo(); ED=sorted(E); ea=np.array([E[d][3] for d in ED])
EM={ED[i]:ea[i-59:i+1].mean() for i in range(59,len(ED))}
def filt(d):
    f=usmkt.risk_filter(SPX,SOX,d); return f
F={}
def run(start='2018-08-09',cap=400000.,us=True,top=True,cost=2.0,etfc=0.001,hold0050=True,post=True,lev=2.5,risk=.15,verbose=False,end='2026-12-15',zbase=1):
    s=bisect.bisect_left(D,start); eq=cap; out=[]; pos=None; ps=None; pend=None; trades=[]; etf=False; prevc=None
    def q_(eq,p,a,k=1.): return int(eq*min(lev,risk/(2*a/p))*k/(p*10))
    sigl=0
    for j in range(s,n):
        d=D[j]; y=D[j-1]
        if d>end: break
        zt=ZT.get(y); zo=ZO.get(y)
        ent=(zt is not None and zt>=1.5) or (zo is not None and zo>=1.5 and C[j-1]>MA[j-1])
        ext=zt is not None and zt<=-1.5
        # 隔夜
        if pos: eq+=pos['q']*10*(O[j]-C[j-1])
        if ps: eq-=ps['q']*10*(O[j]-C[j-1])
        # 開盤動作
        e1=E.get(d)
        want_long=None
        if pos and ext:
            eq-=pos['q']*10*cost; trades.append((pos['d'],D[j],'外資',pos['k'],(O[j]-pos['e'])/(2*pos['a']),pos['top']))
            pos=None
            if post:
                q=q_(eq,O[j],A[j-1]); ps={'q':q,'x':j+2,'e':O[j]}; eq-=q*10*cost
        elif pos and pos['tn']:
            f=q_(eq,O[j],A[j-1]) if top=='now' else int(pos['eq0']*pos['lev0']/(pos['e']*10))
            add=max(0,f-pos['q']); pos['q']+=add; eq-=add*10*cost; pos['top']=(d,O[j]); 
        if pos: pos['tn']=False
        if ps and (j>=ps['x'] or (ent and not pos and j>ps['x']-2)):
            go=True
            if j<ps['x'] and us and filt(y)['skip']: go=False
            if go: eq-=ps['q']*10*cost; trades.append((D[ps['x']-2],d,'放空',1,0,None)); ps=None
        newlong=False
        if not pos and ent and not ext and not ps:
            f=filt(y) if us else {'skip':False,'size':1.}
            if not f['skip']:
                k=f['size']; q=q_(eq,O[j],A[j-1],k); newlong=True
                newpos={'q':q,'e':O[j],'a':A[j-1],'st':O[j]-2*A[j-1],'hi':O[j],'d':d,'k':k,'eq0':eq,'lev0':min(lev,risk/(2*A[j-1]/O[j])),'tn':False,'top':None}
        # 0050：昨收在季線上且空手 → 今天開盤起抱
        ey=E.get(y); want=hold0050 and ey is not None and y in EM and ey[3]>EM[y] and not pos and not ps and not newlong
        if etf:   # 抱到今天開盤
            o=e1[0] if e1 and e1[0] else (e1[3] if e1 else prevc)
            eq*=o/prevc; prevc=o
            if not want: eq*=1-etfc; etf=False
        elif want and e1 and e1[0]:
            etf=True; prevc=e1[0]; eq*=1-etfc
        if newlong: 
            pos=newpos; pos['q']=q_(eq,O[j],A[j-1],pos['k']); eq-=pos['q']*10*cost
        # 盤中
        if pos:
            if L[j]<=pos['st']:
                px=min(pos['st'],O[j]); eq+=pos['q']*10*(px-O[j]); eq-=pos['q']*10*cost
                trades.append((pos['d'],d,'停損',pos['k'],(px-pos['e'])/(2*pos['a']),pos['top'])); pos=None
            else:
                eq+=pos['q']*10*(C[j]-O[j]); pos['hi']=max(pos['hi'],H[j]); pos['st']=max(pos['st'],pos['hi']-3*A[j])
                zz=ZT.get(d)
                if top and pos['k']<1 and not pos['top'] and pos['st']>=pos['e'] and C[j]-pos['e']>=2*pos['a'] and not(zz is not None and zz<=-1.5): pos['tn']=True
        if ps: eq-=ps['q']*10*(C[j]-O[j])
        if etf: eq*= (e1[3] if e1 else prevc)/prevc; prevc=e1[3] if e1 else prevc
        out.append((d,eq/cap,pos['q'] if pos else -ps['q'] if ps else 0,etf))
    return out,trades,pos
def stats(out):
    v=np.array([1.]+[x[1] for x in out]); r=v[1:]/v[:-1]-1; pk=np.maximum.accumulate(v)
    yrs=len(r)/252
    return dict(fin=round(v[-1]*40,0),cagr=round((v[-1]**(1/yrs)-1)*100,2),sh=round(r.mean()/r.std(ddof=1)*252**.5,3),dd=round((v/pk-1).min()*100,2))
if __name__=='__main__':
    for us,top in((False,False),(True,False),(True,True),(True,'now')):
        o,t,p=run(us=us,top=top); print(us,top,stats(o),len([x for x in t if x[2]!='放空']),len([x for x in t if x[2]=='放空']),sum(1 for x in t if x[5]))
    o,t,p=run()
    for x in t[-14:]: print(x)
    print(p)
