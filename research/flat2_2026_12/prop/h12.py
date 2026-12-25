"""H12 把『發現的那一步』也算進隨機檢定：夜盤所有時段 × 日盤所有時段（順勢或逆勢都算），整個搜尋重做。
做法：夜盤整晚的資料往後平移 k 天再和日盤配對（保留夜盤內、日盤內的結構，只打斷『昨晚→今早』的關係），每次重算所有配對的最大 |t|。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
KN=np.array([d>='2017-05-16' for d in DATES]); an=np.arange(ND)
NN=[('13:45昨收',PC),('15:00',nO[:,0]),('17:30',nO[:,150]),('美開',nO[an,u])]+[(f'美開+{k}',nC[an,u+k-1]) for k in (30,60,90,120,150,180,240)]+[('05:00',nC[:,-1])]
DN=[('08:45',day_o)]+[(l,dC[:,e]) for l,e in (('09:00',14),('09:15',29),('09:30',44),('09:45',59),('10:00',74),('10:30',104),('11:00',134),('11:30',164),('12:45',239))]+[('13:44',dC[an,ENDC])]
NS=[(i,j) for i in range(len(NN)) for j in range(i+1,len(NN))]; DS=[(i,j) for i in range(len(DN)) for j in range(i+1,len(DN))]
w=lambda x:np.clip(x,-2,2)
A=np.array([w((NN[j][1]-NN[i][1])/PA) for i,j in NS]); B=np.array([w((DN[j][1]-DN[i][1])/PA) for i,j in DS]); good=ok&KN&np.isfinite(A).all(0)&np.isfinite(B).all(0)
print('夜盤時段 %d × 日盤時段 %d = %d 對；每對看 相關 t、門檻 .2/.3/.4/.5 的單子 t'%(len(NS),len(DS),len(NS)*len(DS)))
def ct(a_,b_):   # 相關係數 t（列＝夜盤時段、欄＝日盤時段）
    x=a_-a_.mean(1,keepdims=True); y=b_-b_.mean(1,keepdims=True); n=x.shape[1]; r=(x@y.T)/np.sqrt((x**2).sum(1)[:,None]*(y**2).sum(1)[None]); return r*np.sqrt((n-2)/(1-r**2))
def tt(a_,b_,th):
    s=np.where(abs(a_)>th,np.sign(a_),0.); n=(s!=0).sum(1)[:,None]; m=(s@b_.T)/np.maximum(n,1); q=((s!=0).astype(float)@(b_**2).T)/np.maximum(n,1)-m*m; return np.where(n>=30,m/np.sqrt(np.maximum(q,1e-9)/np.maximum(n-1,1)),0)
iN=[k for k,(i,j) in enumerate(NS) if NN[i][0]=='美開+90' and NN[j][0]=='05:00'][0]; iD=[k for k,(i,j) in enumerate(DS) if DN[i][0]=='08:45' and DN[j][0]=='10:00'][0]
RG=np.random.default_rng(5)
for lab,M in (('全部',good),('季線下',good&~UP),('沒台指',good&NOPOS),('空手',good&FLAT)):
    ix=np.flatnonzero(M); a_,b_=A[:,ix],B[:,ix]; n=len(ix); ob=ct(a_,b_); ot={th:tt(a_,b_,th) for th in (.2,.3,.4,.5)}; al=np.stack([ot[t] for t in ot]); K=RG.permutation(np.arange(5,n-5))[:600]; mc=[];mt=[];md=[]
    for k in K:
        z=np.roll(a_,k,axis=1); c=ct(z,b_); t=np.stack([tt(z,b_,th) for th in ot]); mc.append((abs(c).max(),abs(c[iN,iD]))); mt.append((abs(t).max(),abs(t[:,iN,iD]).max())); md.append(np.sort(abs(c).ravel())[-20])
    mc=np.array(mc); mt=np.array(mt); o1,o2=ob[iN,iD],al[:,iN,iD]
    print('%s n%d：早盤修正這一對 相關 t %.2f、單子 t(.2/.3/.4/.5) %s ｜整個搜尋的 p：相關 %.3f、單子 %.3f（單獨這一對 %.4f、%.4f）｜全部最強 |t| %.2f（p %.3f）'%(lab,n,o1,np.round(o2,2).tolist(),(mc[:,0]>=abs(o1)).mean(),(mt[:,0]>=abs(o2).max()).mean(),(mc[:,1]>=abs(o1)).mean(),(mt[:,1]>=abs(o2).max()).mean(),abs(ob).max(),(mc[:,0]>=abs(ob).max()).mean()))
    k=np.dstack(np.unravel_index(np.argsort(-abs(ob).ravel())[:10],ob.shape))[0]; print('    最強 10 對：',' ｜ '.join(f'{NN[NS[i][0]][0]}→{NN[NS[i][1]][0]} 對 {DN[DS[j][0]][0]}→{DN[DS[j][1]][0]} t{ob[i,j]:.1f}' for i,j in k)); print('    虛無的最大 |t| 中位 %.2f、95 分位 %.2f'%(np.median(mc[:,0]),np.percentile(mc[:,0],95)))
