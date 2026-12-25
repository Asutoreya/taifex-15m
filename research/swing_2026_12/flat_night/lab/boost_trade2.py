"""逐筆切換＋每月投入：60 個假世界（訊號沒用，2000～2026）裡每季開一個帳戶，五年。倍數在每筆單的訊號日決定（帳戶大小、規則帳戶回檔狀態），抱到出場不換。"""
import pickle,sys,numpy as np
import numba as nb
F,new,old=pickle.load(open('boost_trade.pkl','rb'))
@nb.njit(cache=True)
def sim(R15,R12,R10,R08,hid,sd,start,H,pol,W0,add,lim):
    """hid：每天部位的訊號日索引（−1＝沒有台指部位）；sd：無用。pol 0：一直 1.5（≥100萬 1.0）不打折；1：回檔時 1.2／0.8；2：回檔時 0.8／0.8；3：不加大不打折；4：不加大、回檔 0.8"""
    W=W0; pk=W; bd=0.; v=1.; vp=1.; cur=False; k=0; last=-2; put=W0
    # 記每天收盤的狀態和帳戶大小，供之後查訊號日
    st=np.zeros(H+1,np.bool_); ws=np.zeros(H+1); ws[0]=W0
    for t in range(H):
        i=start+t
        if t%21==0 and t>0: W+=add; put+=add; pk=max(pk,W)
        h=hid[i]
        if h<0: r=R10[i]; last=-2
        else:
            if h!=last:
                q=h-start+1
                if q<0: q=0
                s=st[q]; small=ws[q]<lim; last=h
                if pol==0: k=0 if small else 2
                elif pol==1: k=(1 if small else 3) if s else (0 if small else 2)
                elif pol==2: k=3 if s else (0 if small else 2)
                elif pol==3: k=2
                else: k=3 if s else 2
            r=R15[i] if k==0 else R12[i] if k==1 else R10[i] if k==2 else R08[i]
        W*=1+max(r,-.98); pk=max(pk,W); bd=min(bd,W/pk-1)
        v*=1+R10[i]; vp=max(vp,v); dd=1-v/vp; cur=(dd>.05) if cur else (dd>=.15); st[t+1]=cur; ws[t+1]=W
    return W,bd,put
names=['一直加大、不打折','回檔 1.2（照提醒）','回檔 0.8（建議）','不加大、不打折','不加大、回檔 0.8']
def arr(x):
    ix={d:i for i,d in enumerate(x['d'])}; hid=np.array([ix.get(h,-1) if h else -1 for h in x['h']]); return [x[f'r{k}'].astype(float) for k in(1.5,1.2,1.,.8)]+[hid]
out={p:[] for p in range(5)}
for x in F:
    A=arr(x); n=len(A[0])
    for s in range(0,n-1260,63):
        for p in range(5): out[p].append(sim(*A,A[4],s,1260,p,50.,2.,100.)[:2])
for p in range(5): q=np.array(out[p]); print('%-20s 五年後 一成 %.0f 中位 %.0f 萬｜掉35%%以上 %.1f%% 掉50%%以上 %.1f%%（%d 個帳戶）'%(names[p],*np.percentile(q[:,0],[10,50]),(q[:,1]<=-.35).mean()*100,(q[:,1]<=-.5).mean()*100,len(q)))
for nm,x in(('真實 2018/8 起',new),):
    A=arr(x); n=len(A[0]); 
    for p in range(5):
        q=np.array([sim(*A,A[4],s,1260,p,50.,2.,100.)[:2] for s in range(0,n-1260,21)]); print(nm,names[p],'五年後中位 %.0f 萬 掉35%%以上 %.0f%% 最深 %.0f%%'%(np.median(q[:,0]),(q[:,1]<=-.35).mean()*100,q[:,1].min()*100))
