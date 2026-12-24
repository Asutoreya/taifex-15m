"""共用：把一組訊號（進場索引、方向、最晚出場）跑成兩種結果：全部日子（2011～2026）、只在規則空手時做（規則一進場就強制出場）。"""
from fam2 import *
from fam2 import _kd,_super,_sar
BL=[(2011,2014),(2015,2018),(2019,2022),(2023,2026)]
NF=np.full(ND+1,ND)                                                     # 從第 x 天起（含）第一個「規則有部位」的日子
for x_ in range(ND-1,-1,-1): NF[x_]=x_ if (KNOWN[x_] and not FLAT[x_]) else NF[x_+1]
def force(i0,dl):
    """規則在第 x 天開盤進場 → 這筆最晚 x 天 08:46 出"""
    d=DAY[i0]; q=np.where(SES[i0]==1,d+1,d); x=NF[np.minimum(q,ND)]; lim=np.where(x<ND,D0[np.minimum(x,ND-1)],N); return np.where(lim>0,np.minimum(dl,lim),dl)
def trades(i0,sd,sl,tp,dl,flat=False,**k):
    """sl/tp 是昨天 ATR14 的倍數。回傳 DataFrame-like dict"""
    i0=np.asarray(i0,np.int64); sd=np.asarray(sd,np.int64); dl=np.asarray(dl,np.int64); ok=(i0>=0)&(sd!=0)&(dl>i0)&np.isfinite(A[DAY[np.maximum(i0,0)]]); i0,sd,dl=i0[ok],sd[ok],dl[ok]
    if flat: f,kn=flat_at(i0); m=f&kn; i0,sd,dl=i0[m],sd[m],dl[m]; dl=force(i0,dl)
    a=A[DAY[i0]]; R=run(i0,sd,sl*a,tp*a,dl,**k); return R
def xr(R,cost=COST): ii=R[:,0].astype(int); return ret(R,cost)/(A[DAY[ii]]/R[:,3])
def t_(v): return v.mean()/v.std(ddof=1)*len(v)**.5 if len(v)>5 and v.std()>0 else np.nan
def desc(R,bl=BL,cost=COST):
    if len(R)<8: return '%4d筆'%len(R)
    x=xr(R,cost); y=YR[DAY[R[:,0].astype(int)]]; eq=np.cumsum(x); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min(); w=x[x>0]; q=x[x<=0]
    return '%4d筆 勝%4.1f%% 每筆%+.3f t%4.1f 賺賠%.2f 回檔%5.1f 停損%2.0f%% 停利%2.0f%% | %s'%(len(x),100*(x>0).mean(),x.mean(),t_(x),w.mean()/-q.mean() if len(q) and len(w) else np.nan,dd,100*(R[:,5]==1).mean(),100*(R[:,5]==2).mean(),' '.join('%+.3f'%x[(y>=p)&(y<=q_)].mean() if ((y>=p)&(y<=q_)).sum()>4 else '  -   ' for p,q_ in bl))
def both(nm,i0,sd,sl,tp,dl,**k):
    print('%-26s'%nm,'全',desc(trades(i0,sd,sl,tp,dl,False,**k))); print('%-26s'%'','空',desc(trades(i0,sd,sl,tp,dl,True,**k),BL[1:]))
B60=Bars(60,'all'); K60,D60=_kd(B60.h,B60.l,B60.c,9)
def kdsig(hi=80,lo=20,b=B60,K=K60,h=1):
    s=np.where((K>hi)&(lag(K)<=hi),1,np.where((K<lo)&(lag(K)>=lo),-1,0)); j=np.flatnonzero(s!=0); j=j[(j>250)]; j=j[b.i1[j]+1<N]; i0=b.i1[j]+1; d=DAY[i0]; e=END[np.minimum(d+h,ND-1)]; ok=(e>i0); return i0[ok],s[j][ok],e[ok],j[ok]
