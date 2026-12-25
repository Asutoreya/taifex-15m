"""突破順勢的報酬從哪一段來：進場→當天收盤、收盤→隔天開盤、隔天開盤→隔天收盤（不放停損停利）。個股期 77 檔以天為單位平均；台指、電子、金融分開。
同時換掉 KD：n 根新高／新低（Donchian）與『離 9 根區間高低點的位置』，看是不是同一件事。"""
from kdx import *
import glob
ix={'TX','MTX','TE','TF','XIF','T5F','GTF','ZEF','ZFF','UDF','SPF','UNF','UKF','TJF','GDF','TGF','BRF','RTF','RHF','XEF','XJF','XBF','XAF','SHF','SOF','BTF','E4F','F1F','NYF','OAF'}
ks=[os.path.basename(f)[2:-4] for f in sorted(glob.glob(PK+'p_*.npz'))]; ks=[k for k in ks if k not in ix]
def sig(q,typ,n=9):
    h,l,c,adj=bars(q); A=adj[:,None]; hh,ll,cc=(h*A).ravel(),(l*A).ravel(),(c*A).ravel(); ok=np.flatnonzero(np.isfinite(cc)); H_,L_,C_=hh[ok],ll[ok],cc[ok]; m=len(ok)
    if typ=='KD':
        K=np.full(m,50.)
        for i in range(8,m): a,b=H_[i-8:i+1].max(),L_[i-8:i+1].min(); K[i]=K[i-1]*2/3+(100*(C_[i]-b)/(a-b) if a>b else 50.)/3
        up,dn=K>80,K<20
    else:
        ph=pd.Series(H_).rolling(n).max().shift(1).values; pl=pd.Series(L_).rolling(n).min().shift(1).values; up,dn=C_>ph,C_<pl
    s=np.zeros(m); s[1:]=np.where(up[1:]&~up[:-1],1,np.where(dn[1:]&~dn[:-1],-1,0)); s[:60]=0; return ok//5,ok%5,s.astype(int)
def fwd(q,day,b,s):
    m=(s!=0)&(b<4); r,ent,sd=day[m],(b[m]+1)*60,s[m]; J=q.dJ[r,ent]; g=(J>=0)&(J<=298)&np.isfinite(q.PAp[r]); r,ent,sd,J=r[g],ent[g],sd[g],J[g]; e=q.dO[r,J]; a=q.PAp[r]*e
    has=np.flatnonzero(np.isfinite(q.CL)); nx=np.full(ND+1,-1); nx[has[:-1]]=has[1:]; d2=nx[r]; g=d2>=0; r,sd,e,a,d2=r[g],sd[g],e[g],a[g],d2[g]
    x1=sd*(q.CL[r]-e)/a; f=np.where(np.isfinite(q.PC0[d2]),q.CL[r]/q.PC0[d2],np.nan); x2=sd*(q.OP[d2]*f-q.CL[r])/a; x3=sd*(q.CL[d2]-q.OP[d2])*f/a; return r,sd,x1,x2,x3
def rep(lab,R):
    d=R[0].astype(int); g=pd.DataFrame(dict(d=d,a=R[2],b=R[3],c=R[4])).dropna().groupby('d').mean(); i=g.index.values; t=lambda v:'%+.3f(t%4.1f)'%(v.mean(),tstat(v)); f=lambda m:' '.join(t(g[k].values[m]) for k in 'abc')
    print('%-14s %5d天｜全部 當天%s ｜季線下 %s ｜空手 %s ｜19年後 %s'%(lab,len(g),f(np.ones(len(g),bool)),f(BELOW[i]),f(STATE[i]=='flat'),f(YR[i]>=2019)))
if __name__=='__main__':
    print('欄位：進場→當天收 ／ 當天收→隔天開 ／ 隔天開→隔天收（ATR，毛）')
    for typ,n in (('KD',9),('DON',5),('DON',10),('DON',20),('DON',40)):
        A=[fwd(q,*sig(q,typ,n)) for q in map(prod,ks) if np.isfinite(q.CL).sum()>300]; rep('個股 %s%d'%(typ,n),[np.concatenate(z) for z in zip(*A)])
        for k in ('TX','TE','TF'): q=prod(k); rep('%s %s%d'%(k,typ,n),fwd(q,*sig(q,typ,n)))
