"""停用線會不會自己默默解除：用線上 gap10.stats() 逐筆算。"""
import sys,pickle,numpy as np; sys.dont_write_bytecode=True
S='/tmp/claude-0/s/639170154110/scratchpad/'; sys.path[:0]=[S+'ver/repo',S+'ver/repo/tools']
import gap10
mk=lambda x:[{'d':'2027-%02d-%02d'%(i//28+1,i%28+1),'r':v} for i,v in enumerate(x)]
x=[-.77]*7+[.6,-.77,.9]
print('一筆一筆：',[(round(sum(x[:k+1]),2),gap10.stats(mk(x[:k+1]))['stop']) for k in range(len(x))])
G,T=pickle.load(open(S+'ver/tmp/shorts.pkl','rb')); g=np.array([t['r'] for t in G if t['busy']==0 and t['d']>='2015-06-15']); rng=np.random.default_rng(2)
for lab,q in (('優勢消失',g-g.mean()),('反向 −0.05',g-g.mean()-.05)):
    res=[];fl=[]
    for _ in range(4000):
        y=q[rng.integers(0,len(q),400)]; c=np.cumsum(y); d=c-np.maximum.accumulate(np.r_[0,c])[1:]; s=d<=-5
        if not s.any(): continue
        k=s.argmax(); z=s[k:]; r=np.flatnonzero(~z); res.append(r[0] if len(r) else 999); fl.append((np.diff(z.astype(int))!=0).sum())
    res=np.array(res); print(lab,'碰到停用線後，幾筆內就自己恢復推播：中位',np.median(res),'｜3 筆內',round((res<=3).mean()*100),'%｜10 筆內',round((res<=10).mean()*100),'%｜之後開開關關次數 中位',np.median(fl))
