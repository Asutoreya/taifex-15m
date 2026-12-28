from a1 import *
R=pickle.load(open('/tmp/w/a2.pkl','rb')); H=1260
def hit(r,line,step=21):
    v=np.r_[1.,np.cumprod(1+r.astype(float))]; c=t=0
    for i in range(0,len(r)-H+1,step): w=v[i:i+H+1]; c+=(w/np.maximum.accumulate(w)-1).min()<=line; t+=1
    return c/t*100
if __name__=="__main__":
  pass
for kind,nm in(('alive','真實訊號'),('half','一半時間有效'),('q1','四分之一有效'),('dead','完全沒用')):
    W=[x for k,x in R if k==kind]; print('==',nm,len(W))
    k=.86
    V={'單看5天':lambda x:x[2],'單看5天×0.86':lambda x:x[2]*k,'三份456':lambda x:x[1:4].mean(0),'五份3-7':lambda x:x.mean(0),'單看4天':lambda x:x[1],'單看6天':lambda x:x[3],'三份×1.16':lambda x:x[1:4].mean(0)/k}
    o={n:np.array([[*S_(f(x)),hit(f(x),-.25),hit(f(x),-.35),hit(f(x),-.5)] for x in W]) for n,f in V.items()}
    for n,q in o.items(): print('  %-12s 年化中位%6.1f（最差一成%6.1f）夏普%.2f 全期回檔%6.1f｜5年掉25%% %.0f 35%% %.0f 50%% %.0f'%(n,np.median(q[:,0]),np.percentile(q[:,0],10),np.median(q[:,1]),np.median(q[:,2]),*q[:,3:].mean(0)))
    if len(W)>1: a=o['三份456']-o['單看5天']; print('   三份比單看5天：年化較高的世界 %.0f%%、夏普較高 %.0f%%、回檔較淺 %.0f%%'%tuple((a[:,:3]>0).mean(0)*100))
    e5=np.array([[np.prod(1+x[l][i:i+H].astype(float))**.2 for l in(1,2,3)]+[np.prod(1+x[1:4].mean(0)[i:i+H].astype(float))**.2] for x in W for i in range(0,x.shape[1]-H+1,63)]); print('   5年年化：單看5天 10%%/50%% %.0f/%.0f  三份 %.0f/%.0f；4/5/6 之間最好和最差差距中位 %.0f 點'%(*(np.percentile(e5[:,1],[10,50])-1).__mul__(100),*((np.percentile(e5[:,3],[10,50])-1)*100),np.median(np.ptp(e5[:,:3],axis=1))*100))
# 看 5 天是真的比較好，還是運氣？
D=pickle.load(open('/tmp/w/a1.pkl','rb')); rng=np.random.default_rng(3)
for seg in('old','new'):
    X={l:D[seg,l][0] for l in range(3,9)}; nb=(X[4]+X[6])/2; d=X[5]-nb; n=len(d); print(seg,'5天−(4+6)/2：年 %.1f 點 t=%.2f'%(d.mean()*25200,d.mean()/d.std()*n**.5))
    A=np.array([X[l] for l in range(3,8)]); b=[]
    for _ in range(4000):
        ix=(rng.integers(0,n,n//20+1)[:,None]+np.arange(20)).ravel()[:n]%n; q=A[:,ix]; b.append(np.argmax(q.mean(1)/q.std(1)))
    print('  重抽後夏普最高的天數 3～7 的比例',np.bincount(b,minlength=5)/len(b))
A={l:np.r_[D['old',l][0],D['new',l][0]] for l in range(3,8)}; ds=D['old',5][1]+D['new',5][1]; yr=np.array([d[:4] for d in ds]); wf=[];o5=[];o3=[];pk=[]
for y in map(str,range(2017,2027)):
    p=yr<y; m=yr==y; b=max(A,key=lambda l:S_(A[l][p])[1]); pk.append((y,b)); wf.append(A[b][m]); o5.append(A[5][m]); o3.append((A[4]+A[5]+A[6])[m]/3)
print('每年只用過去挑最好的天數',pk); [print('  ',n,f3(np.concatenate(v))) for n,v in(('逐年挑',wf),('固定5天',o5),('三份',o3))]
print('5 天在 3～7 天裡每年的名次',{y:int(1+sum(np.prod(1+A[l][yr==y])>np.prod(1+A[5][yr==y]) for l in A)) for y in sorted(set(yr))})
