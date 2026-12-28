from a1 import *
def hit(r,line,step=21,H=1260):
    v=np.r_[1.,np.cumprod(1+r.astype(float))]; a=[(lambda w:(w/np.maximum.accumulate(w)-1).min()<=line)(v[i:i+H+1]) for i in range(0,len(r)-H+1,step)]; return np.mean(a)*100
R=pickle.load(open('/tmp/w/a2.pkl','rb'))
for kind in('alive','half','q1','dead'):
    W=[x for k,x in R if k==kind]
    for nm,f in(('隨便挑一個 4/5/6',lambda x:[x[1],x[2],x[3]]),('同上×0.86',lambda x:[.86*x[1],.86*x[2],.86*x[3]]),('只有5天',lambda x:[x[2]]),('三份',lambda x:[x[1:4].mean(0)]),('三份×0.8',lambda x:[.8*x[1:4].mean(0)]),('5天×0.7',lambda x:[.7*x[2]])):
        q=np.array([[*S_(y),hit(y,-.25),hit(y,-.35)] for x in W for y in f(x)]); print(kind,nm,'年化%.0f 夏普%.2f 回檔%.0f 5年-25%%:%.0f -35%%:%.0f'%(*np.median(q[:,:3],0),*q[:,3:].mean(0)))
