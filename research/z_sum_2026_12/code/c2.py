"""c1 的補強種類：全部 24 批（約 3 萬種）都跑假訊號。用法 python c2.py 起 迄（40 份裡的第幾份），結果存 /tmp/w/c2_起.npy"""
from c1 import *
import sys
if __name__=='__main__':
    t=time.time(); a,b=int(sys.argv[1]),int(sys.argv[2]); s,z,zo=dat('new'); m=int((~np.isnan(z)).sum()); ks=[int(k) for k in np.linspace(60,m-60,40)][a:b]
    with Pool(4) as P: F=P.map(job,[('new',i,2500,k) for k in ks for i in range(24)],chunksize=2)
    np.save(f'/tmp/w/c2_{a}.npy',np.stack([np.concatenate(F[i:i+24]) for i in range(0,len(F),24)])); print(a,b,round(time.time()-t),'秒')
