"""建議的那一檔（低於 100 萬 ×1.5、總槓桿最多 3.75 倍；100 萬以上照規則）的完整數字：四種世界、起始 30／50／80 萬、5 年；和到 100 萬以前最多賠多少。"""
import c2, pickle
from c2 import *
X=pickle.load(open(CA+'_x4.pkl','rb')); A,Bv='現行','×1.5 上限3.75'; c2.X={0:X[A],1:X[Bv]}; c2.B=X[A]; c2.KS=[0,1]
def small(D,W0,i,lim=100,add=ADD):
    Z=D[i]; N,H=Z.shape; M=H//DM; W=np.full(N,float(W0)); pk=np.zeros(N); pl=np.zeros(N); worst=np.zeros(N); mon=np.full(N,M+1); on=np.ones(N,bool)
    for m in range(M):
        if m: W=W+add
        g=np.maximum(Z[:,m*DM:(m+1)*DM].astype(float),-.98); c=np.cumprod(1+g,1); q=pl[:,None]+W[:,None]*(c-1); p2=np.maximum.accumulate(np.maximum(q,pk[:,None]),1); w=(q-p2).min(1); worst=np.where(on,np.minimum(worst,w),worst); pk=p2[:,-1]; pl=q[:,-1]; W=W*c[:,-1]; hit=on&(W>=lim); mon[hit]=m+1; on&=~hit
    return worst,mon
if __name__=='__main__':
    for w,nm in (('A','照回測'),('B','中間：訊號剩六成、每年 10% 失效'),('C','保守：同上，環境每年只有 6%'),('D','最差：訊號沒用，環境每年 6%')):
        D=c2.world(w,6000,1260,ks=[0,1])
        for W0 in (30,50,80):
            o=[]
            for lab,f in (('照規則',lambda W:np.zeros(len(W),int)),('<100萬 ×1.5',lambda W:np.where(W<100,1,0))):
                W,dd,bd,put=simulate(D,W0,f); i=0 if lab=='照規則' else 1; ws,mo=small(D,W0,i)
                print('%s 起始%3d萬 %-10s 5年後 一成%5.0f 中位%5.0f 九成%6.0f（投入 %d）少於投入%5.1f%% ｜餘額從高點掉 35%% 以上 %2.0f%%、50%% 以上 %2.0f%% ｜到 100 萬以前最多賠 中位%4.0f、最差一成%4.0f 萬；到 100 萬要 %.0f 個月'%(w,W0,lab,*np.percentile(W,[10,50,90]),put,100*(W<put).mean(),100*(bd<=-.35).mean(),100*(bd<=-.5).mean(),np.median(ws),np.percentile(ws,10),np.median(mo)))
