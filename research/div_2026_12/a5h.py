from a1 import *
def hit(r,line,step=21,H=1260):
    v=np.r_[1.,np.cumprod(1+r.astype(float))]; a=[(lambda w:(w/np.maximum.accumulate(w)-1).min()<=line)(v[i:i+H+1]) for i in range(0,len(r)-H+1,step)]; return np.mean(a)*100
