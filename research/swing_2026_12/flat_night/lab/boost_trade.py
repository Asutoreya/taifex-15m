"""逐筆版：每筆單在訊號日決定倍數（抱著的單不換）。60 個假世界（2000～2026）＋真實訊號（2015/6～2018/8、2018/8～）。
做法：現在（×1.5）、×1.5 但回檔時 1.2／1.0／0.8、一律 ×1、×1 但回檔時 0.8。回檔＝規則帳戶（×1）收盤從高點掉 ≥15%，回到 5% 以內解除。"""
import sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/regime')
from base import *
import pickle
KS=((1.5,3.75),(1.2,3.75),(1.,3.),(.8,2.4))
def setk2(k,m): swing.lev_cap.__defaults__=(2.5*k,.15*k); swing.open_lev.__defaults__=(2.5*k,.15*k); swing.MAX_LEV=m
def four(tx,es,z,o,fl,D1,start):
    r={}
    for k,m in KS: setk2(k,m); R_=HL.run(tx,z,o,fl,D1,start); r[k]=HL.rets(HL.equity(tx,R_,es,start))
    setk2(1.,3.); h=held(R_,tx,start); ds=sorted(r[1.]); return dict(d=ds,h=[h[d] for d in ds],**{f'r{k}':np.array([r[k][d] for d in ds],np.float32) for k,_ in KS})
def fk(seed,start='2000-01-04',blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; return four(TXS,ESL,g(ZT),g(ZO),FLL,g(DAY1),start)
def sel(x,a,b,on_=.15,off_=.05):
    """a：平常倍數，b：回檔時倍數。狀態用規則帳戶（×1）每天收盤算，看每筆單訊號日的狀態。"""
    v=np.cumprod(1+x['r1.0'].astype(float)); pk=np.maximum.accumulate(np.r_[1.,v])[1:]; dd=1-v/pk; s=np.zeros(len(v),bool); cur=False
    for t in range(len(v)): cur=(dd[t]>off_) if cur else (dd[t]>=on_); s[t]=cur
    st=dict(zip(x['d'],s)); return np.array([(x[f'r{b}'][i] if h and st.get(h,False) else x[f'r{a}'][i]) for i,h in enumerate(x['h'])],float),s
if __name__=='__main__':
    E2=S0
    with Pool(2) as p: F=p.map(fk,range(60),chunksize=5)
    new=four([b for b in T2 if b['d']<=END],ES,ZT,ZO,FL,DAY1,S0); old=four([b for b in T2 if b['d']<=O1],ES,ZTL,{},FL,DAYL,O0); pickle.dump((F,new,old),open('/home/claude/work/lab/boost_trade.pkl','wb'))
    def St(r): v=np.cumprod(1+r); return (v[-1]**(252/len(r))-1)*100,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100
    def hit(r,x,h=1260,step=21):
        v=np.cumprod(1+r); c=t=0; g=[]
        for i in range(0,len(r)-h,step): w=np.r_[1.,v[i:i+h]/(v[i-1] if i else 1.)]; c+=(w/np.maximum.accumulate(w)-1).min()<=x; g.append(w[-1]); t+=1
        return c/t*100,g
    for nm,a,b in(('×1.5 一直加大（現在）',1.5,1.5),('×1.5，回檔時 1.2（現在＋照 8 折提醒）',1.5,1.2),('×1.5，回檔時 1.0',1.5,1.),('×1.5，回檔時 0.8',1.5,.8),('×1 一般',1.,1.),('×1，回檔時 0.8',1.,.8)):
        X=[];G=[]
        for x in F: r,s=sel(x,a,b); h35,g=hit(r,-.35); h50,_=hit(r,-.5); X.append((*St(r),h35,h50)); G+=g
        X=np.array(X); q=[St(sel(y,a,b)[0]) for y in(new,old)]; print('%-26s 假世界 年化中位%5.1f 5年資金倍數 一成/中位 %.2f/%.2f｜5年內 −35%% %3.0f%% −50%% %3.0f%%｜真實 新 %.1f%%/%.1f%% 舊 %.1f%%/%.1f%%'%(nm,np.median(X[:,0]),*np.percentile(G,[10,50]),X[:,2].mean(),X[:,3].mean(),*q[0],*q[1]))
    print('真實：回檔狀態天數 新 %d/%d 舊 %d/%d；假世界平均 %.0f%%'%(sel(new,1.,1.)[1].sum(),len(new['d']),sel(old,1.,1.)[1].sum(),len(old['d']),np.mean([sel(x,1.,1.)[1].mean() for x in F])*100))
