"""c 的補充：①『扣成本後還賺』的 p（隨機那邊不扣成本）②逐年往前走（濾網、門檻、分鐘、停損都只用過去挑）③扣掉 0050 本來就有的隔夜漂移 ④三種晚上的差距是不是同一個數字。"""
import sys,warnings; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3'); warnings.simplefilter('ignore')
from q1c import *
U,G,Q,R,K=load(); yr=np.array([t['y'] for t in U]); n=len(U)
cst=np.array([[COST*t['E'][EM.index(m)]/t['A'] for m in MM] for t in U]); o=block(grid(G,Q,R,K)); R0=R+cst[:,:,None,None]; rng=np.random.default_rng(8); A=[];
for s in rng.integers(20,n-20,800): A.append(block(grid(np.roll(G,s),np.roll(Q,s,0),R0,K))[1])
A=np.array(A); x=o[1][1,0]; print(f'① 扣成本後還賺（隨機那邊當成不用成本）：抱 0050 同向 中位 t {x:.2f}：只看這塊 p {np.mean(A[:,1,0]>=x):.3f}、12 塊取最大 p {np.mean(np.nanmax(A.reshape(800,-1),1)>=x):.3f}；不分 0050 中位 t {o[1][0,0]:.2f} 單塊 p {np.mean(A[:,0,0]>=o[1][0,0]):.3f}')
# ② 往前走
def cells(mask):
    K2=K*mask[:,None]; return grid(G,Q,R,K2,minn=8)
def take(f,c,mi,si,gi,qi,mask):
    q=Q[:,mi]; ok=(abs(q)>QT[qi])&K[:,c].astype(bool)&mask
    if f: ok&=(abs(G)>GT[gi])&((G*q>0) if f==1 else (G*q<0))
    i=np.flatnonzero(ok); return R[i,mi,np.where(q[i]>0,0,1),si]
def wf(fs,csel,start=2019,ctr=0):
    out=[]; pk=[]
    for y in range(start,2027):
        t=cells(yr<y)[2][fs][:,csel]; j=np.unravel_index(np.nanargmax(np.where(np.isnan(t),-9,t)),t.shape); f=fs[j[0]]; out+=list(take(f,ctr,*j[1:],yr==y)); pk.append((['不分','同向','反向'][f],MM[j[1]],SS[j[2]],GT[j[3]],QT[j[4]]))
    return np.array(out),pk
for nm,fs,cs in(('同向固定、用抱 0050 的晚上挑',[1],0),('同向固定、用全部晚上挑',[1],3),('濾網也用過去挑、抱 0050 的晚上挑',[0,1,2],0),('濾網也用過去挑、全部晚上挑',[0,1,2],3)):
    a,pk=wf(fs,cs); print('② 往前走 2019 起',nm,st(a),pk[-3:])
# ③ 漂移
j=MM.index(30); s=SS.index(.75); z=K[:,0]>0; print('③ 抱 0050 的晚上，每晚 22:00/23:00 都做多到 08:45（不扣成本、停損 .75）平均',np.round(R0[z,j,0,s].mean(),3),'；都放空',np.round(R0[z,j,1,s].mean(),3),'；全部晚上做多',np.round(R0[:,j,0,s].mean(),3),'空手晚上做多',np.round(R0[K[:,1]>0,j,0,s].mean(),3))
m=z&(abs(Q[:,j])>.15)&(G*Q[:,j]>0); L_=m&(Q[:,j]>0); H_=m&(Q[:,j]<0); print('   同向做多',L_.sum(),round(R[L_,j,0,s].mean(),3),'扣掉漂移後',round(R[L_,j,0,s].mean()-R0[z,j,0,s].mean(),3),'｜同向放空',H_.sum(),round(R[H_,j,1,s].mean(),3),'加回漂移後',round(R[H_,j,1,s].mean()-R0[z,j,1,s].mean(),3))
# ④ 同質性
d=[];v=[]
for c in range(3):
    q=Q[:,j]; k=(K[:,c]>0)&(abs(q)>.15); a=R[np.flatnonzero(k&(G*q>0)),j,np.where(q[k&(G*q>0)]>0,0,1),s]; b=R[np.flatnonzero(k&(G*q<0)),j,np.where(q[k&(G*q<0)]>0,0,1),s]; d.append(a.mean()-b.mean()); v.append(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
d,v=np.array(d),np.array(v); w=1/v; m0=(w*d).sum()/w.sum(); from scipy.stats import chi2; print('④ 三種晚上 同向−反向',np.round(d,3),'標準誤',np.round(v**.5,3),'合併',round(m0,3),'±',round(w.sum()**-.5,3),'是不是同一個數字的 p',round(chi2.sf((w*(d-m0)**2).sum(),2),2))
