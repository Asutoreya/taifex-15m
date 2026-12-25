"""D1 市場中性：電子期 − 金融期（TE−TF）的日內延續（相對跳空＋10:00 確認），以及日線的動能／反轉。2011～2023/3。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a1 import *
TE,TF,TXq,XI=prod('TE'),prod('TF'),prod('TX'),prod('XIF'); a=np.arange(ND); UP=PC>MA60
def rf(q): return np.where(np.isfinite(q.NC)&q.HN,q.NC,q.PC0)
def intr(A,B,cA,cB,th=.2,k=74,conf=True,lab=''):
    ga=A.OP/A.PC0-1; gb=B.OP/B.PC0-1; g=ga-gb; pa=A.dC[:,k]/A.OP-1; pb=B.dC[:,k]/B.OP-1; q=pa-pb
    ya=A.dC[a,ENDC]/A.dB[:,k+1]-1; yb=B.dC[a,ENDC]/B.dB[:,k+1]-1; y=ya-yb; rr=A.RC-B.RC; sd=pd.Series(rr).rolling(20,min_periods=15).std().shift(1).values   # 價差的 20 日波動
    s=np.where(abs(g/sd)>th,np.sign(g),0); 
    if conf: s=np.where(np.sign(q)==np.sign(g),s,0)
    m=(s!=0)&np.isfinite(y)&np.isfinite(sd)&~SYN; z=(s*y)[m]/sd[m]; c=((cA+cB)/sd)[m]; r=np.flatnonzero(m); f=lambda w:'%d %+.3f t%.1f'%(w.sum(),z[w].mean(),tstat(z[w])); print(lab,'門檻',th,'確認' if conf else '不確認','毛利',f(np.ones(len(z),bool)),'季線下',f(~UP[r]),'空手',f(FLAT[r]),'｜成本 %.3f'%c.mean(),'淨 %+.3f'%(z-c).mean()); return r,z,c
for th in (.2,.5,1.):
    intr(TE,TF,.0004,.00045,th,lab='TE-TF 日內'); intr(TE,XI,.0004,.0007,th,lab='TE-XIF 日內')
intr(TE,TF,.0004,.00045,.2,conf=False,lab='TE-TF 日內'); 
# 日線：TE/TF 比值的動能與反轉
D=pd.DataFrame(dict(te=TE.RC,tf=TF.RC,xi=XI.RC,tx=TXq.RC),index=pd.to_datetime(DATES)); D=D[D.te.notna()&D.tf.notna()]; fl=pd.Series(FLAT,index=pd.to_datetime(DATES)).reindex(D.index); dn=pd.Series(~UP,index=pd.to_datetime(DATES)).reindex(D.index)
def ts(p,r,cost,lab):
    p=p.shift(1); y=(p*r-p.diff().abs().fillna(0)*cost).dropna(); f=lambda m:'夏普%+.2f'%(y[m].mean()/y[m].std()*252**.5); print(lab.ljust(30),'全部',f(y==y),'11-16',f(y.index<'2017'),'17-23',f(y.index>='2017'),'季線下',f(dn.reindex(y.index)),'空手',f(fl.reindex(y.index)&(y.index>='2015-06-15')),'換手 %.0f/年'%(p.diff().abs().sum()/len(p)*252))
sp=D.te-D.tf; cs=sp.cumsum()
for n in (5,10,20,40,60,120,250): ts(np.sign(sp.rolling(n).sum()),sp,.0009,f'TE-TF 動能 {n}日')
for n in (1,2,3,5): ts(-np.sign(sp.rolling(n).sum()),sp,.0009,f'TE-TF 反轉 {n}日')
for n in (20,60,120): ts(-((cs-cs.rolling(n).mean())/cs.rolling(n).std()).clip(-2,2)/2,sp,.0009,f'TE-TF 均值回歸 z{n}')
