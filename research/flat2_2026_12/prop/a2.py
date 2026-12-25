"""A2 個股期貨：跳空（08:45 第一筆 vs 昨收）＋10:00 確認，順勢到 13:44。單檔、同一天多檔的一籃子、扣掉大盤後。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a1 import *
import glob,re
sp=pd.read_pickle(CA+'spread.pkl'); sp=sp[sp.ses=='d'].copy(); sp['pc']=sp.rev_mean/sp.px; sp['y']=sp.date.str[:4].astype(int); SPR=sp.groupby(['prod','y']).pc.median()
IDXP='TX MTX TE TF XIF T5F GTF ZEF ZFF UDF SPF UNF UKF TJF GDF TGF BRF RTF RHF XEF XJF XBF XAF SOF SHF BTF E4F F1F NYF OAF'.split()
SSF=[k for k in sorted(re.search(r'p_(\w+)\.npz',f).group(1) for f in glob.glob(PK+'p_*.npz')) if k not in IDXP]
def cst(k,y):
    v=[SPR.get((k,q)) for q in (y,y-1,y+1)]; v=[a for a in v if a is not None and np.isfinite(a)]; return (v[0] if v else .003)+.0002
def ssf(th=.2,j=74,sl=.75,tp=1.5,minv=300,conf=True,cost=True):
    rows=[]
    for k in SSF:
        q=prod(k); A=q.PAp*q.PC0; g=(q.OP-q.PC0)/A; p=q.dC[:,j].astype(float); vol=pd.Series(np.nansum(np.nan_to_num(q.dV),axis=1)); av=vol.where(vol>0).rolling(20,min_periods=5).mean().shift(1).values
        s=np.where((abs(g)>th)&(q.OPJ<=20),np.sign(g),0)
        if conf: s=np.where(np.sign(p-q.OP)==np.sign(g),s,0)
        m=(s!=0)&np.isfinite(A)&(av>=minv)&~SYN&(abs(g)<6); r=np.flatnonzero(m)
        if len(r)<5: continue
        R=walk2(q.dO,q.dH,q.dL,q.dC,np.nan_to_num(q.dV),r,np.full(len(r),j+1),ENDC[r],s[r].astype(np.int64),sl*A[r],tp*A[r]); c=np.array([cst(k,YR[i]) for i in r])*(1 if cost else 0)
        x=R[:,0]/A[r]-c*R[:,3]/A[r]; ok=np.isfinite(x)&(R[:,4]<=j+16)
        for a,b,y,gg in zip(r[ok],s[r][ok],x[ok],g[r][ok]): rows.append((k,a,int(b),y,gg,q.PAp[a]))
    return pd.DataFrame(rows,columns=['k','d','s','x','g','atr'])
if __name__=='__main__':
    print(len(SSF),'檔')
    for cost in (True,False):
        D=ssf(cost=cost); f=lambda q:desc(q.x.values)
        B=D.groupby('d').agg(x=('x','mean'),n=('x','size'),s=('s','mean'))
        print('含成本' if cost else '無成本','單檔全部',f(D),'｜一籃子（同天平均）',desc(B.x.values),'｜每天≥3 檔',desc(B.x[B.n>=3].values),'｜空手日',desc(B.x[FLAT[B.index]].values),'｜季線下',desc(B.x[~UPTX[B.index]].values))
        print('  逐年（籃子）',by(B.x.values,YR[B.index.values]))
        # 扣掉當天台指同方向的同段走勢（beta 1，% 報酬）
        txm=(dC[np.arange(ND),ENDC]/dO[:,75]-1); D['ret']=D.x*D.atr; D['al']=D.ret-D.s*txm[D.d.values]; D['alA']=D['al']/D.atr; Q=D.groupby('d').alA.mean(); print('  扣大盤後（ATR）單檔',desc(D.alA.values),'一籃子',desc(Q.values))
        z=D.groupby('k').x.agg(['size','mean']); print('  單檔平均>0 的比例 %.0f%%（%d 檔）'%((z['mean']>0).mean()*100,len(z)),z.sort_values('size',ascending=False).head(12).round(3).T.to_string())
