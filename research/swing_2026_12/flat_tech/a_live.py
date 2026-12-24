"""早盤跳空、10 點確認：用線上的「空手」定義（busy_live.json）重算頁面要放的數字。python busy_live.py && ATRN=20 python a_live.py"""
import os; os.environ.setdefault('ATRN','20')
from v2 import *
from acct import mtm, levs, stats, main
import json
BUSY=json.load(open(W+'busy_live.json')); LF=np.array([d in BUSY and not BUSY[d] for d in DATES])
i0,sd,dl=gapsig(.2,600)[:3]; d_=DAY[i0]; m=LF[d_]; IDX={d:i for i,d in enumerate(DATES)}
def go(sl,mask=m,delay=0,cost=COST):
    i=i0[mask]+delay; return run(i,sd[mask],sl*A[DAY[i]],1.5*A[DAY[i]],dl[mask])
def show(nm,R,cost=COST):
    x=xr(R,cost); w=x[x>0]; q=x[x<=0]; eq=np.cumsum(x); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min(); s=k=0
    for v in x: k=k+1 if v<=0 else 0; s=max(s,k)
    print('%-22s %4d筆 勝率%5.1f%% 平均%+.3f ATR t%4.1f 平均賺%.2f 賠%.2f 賺賠比%.2f 最大回落%5.1f 連輸%d 停損%3.0f%% 停利%3.0f%% 持有中位%d分'%(nm,len(x),100*(x>0).mean(),x.mean(),t_(x),w.mean(),-q.mean(),w.mean()/-q.mean(),dd,s,100*(R[:,5]==1).mean(),100*(R[:,5]==2).mean(),np.median(R[:,1]-R[:,0]+1)))
    return x
yrs=LF.sum()/245; print('空手日 %d 天（%.0f%%），有訊號 %d 筆，一年約 %.0f 筆'%(LF.sum(),100*LF.sum()/sum(d in BUSY for d in DATES),m.sum(),m.sum()/11.53))
R=go(.75); x=show('停損 .75',R); R5=go(.5); x5=show('停損 .5',R5)
y=YR[DAY[R[:,0].astype(int)]]; print('逐年',' '.join('%d:%+.1f(%d)'%(q%100,x[y==q].sum(),(y==q).sum()) for q in range(2015,2027)))
ap=(A/PC)[DAY[R[:,0].astype(int)]]*100; show('ATR>2% 的日子',R[ap>2]); show('ATR>3%',R[ap>3]); show('做多',R[R[:,2]>0]); show('做空',R[R[:,2]<0]); show('全部日子 2011～',run(i0,sd,.75*A[d_],1.5*A[d_],dl))
for c in (.0004,.0006): show('成本 %.2f%%'%(c*100),R,c)
for k in (1,3,5,10,15,20): show('晚 %d 分'%k,go(.75,delay=k))
print('\n帳戶（規則＋這張單）')
for seg in ('old','new'):
    ds,r0=main(seg); ix=np.array([IDX.get(q,-1) for q in ds]); print(seg,'只有規則 年化%.1f%% 回檔%.1f%% 夏普%.2f'%stats(r0,ds)[:3])
    for nm,RR in (('停損.75',R),('停損.5',R5)):
        xx=xr(RR)
        for risk in (.01,.02):
            lv=levs(RR,risk=risk,cap=9); f=lambda h:np.where(ix>=0,mtm(RR,lv,hair=h)[ix],0); a=stats(r0+f(0),ds); b=stats(r0+f(xx.mean()/2),ds); c=stats(f(0),ds); print('  %s 停損一次賠%.0f%% 年化%6.1f%% 回檔%6.1f%% 夏普%.2f｜打對折 %6.1f%% %6.1f%%｜單獨 年化%4.1f%% 回檔%5.1f%% 平均槓桿%.2f 最大%.2f'%(nm,risk*100,*a[:3],*b[:2],c[0],c[1],lv.mean(),lv.max()))
# 整數口：資金固定在今天的指數級距（ATR、指數都換成今天的比例）
print('\n小資金（今天指數級距，停損 2%、先 .75 再 .5）')
PX=38000.
for cap in (2e5,3e5,4e5,5e5,8e5,1e6,2e6):
    n=0; pn=0.; q0=0; ls=[]
    for r,r5,v,v5 in zip(R,R5,x,x5):
        a=A[DAY[int(r[0])]]/r[3]*PX
        for k,vv in ((.75,v),(.5,v5)):
            q=int(cap*.02/(k*a*10)+1e-9)
            if q>=1: n+=1; pn+=q*10*a*vv; ls.append(q); break
        else: q0+=1
    print('  資金 %4.0f 萬：做得到 %3d 筆（做不到 %d 筆）平均 %.1f 口，一年約賺本金的 %.1f%%'%(cap/1e4,n,q0,np.mean(ls) if ls else 0,pn/cap/11.53*100))
json.dump([dict(d=DATES[DAY[int(r[0])]],s=int(r[2]),r=round(float(v),3),r5=round(float(u),3)) for r,v,u in zip(R,x,x5)],open(W+'a_live.json','w'))
