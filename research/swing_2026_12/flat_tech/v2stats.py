from v2 import *
from acct import mtm, levs, stats, main, MR
import itertools
IDX={d:i for i,d in enumerate(DATES)}
R=sysv(); x=xr(R); d=DAY[R[:,0].astype(int)]; y=YR[d]; setA=set(gapsig(.2,600)[0].tolist()); isA=np.array([int(i) in setA for i in R[:,0]]); Rf=sysv(False)
print('定案 v2 空手',desc(R,BL[1:])); print('定案 v2 全部',desc(Rf))
for nm,m in (('A 早盤 10 點',isA),('B 60分K KD',~isA)): print(nm,desc(R[m],BL[1:]),'平均賺 %.2f 賠 %.2f ATR'%(x[m][x[m]>0].mean(),x[m][x[m]<=0].mean()),'持有中位 %d 分'%np.median((R[:,1]-R[:,0])[m]),'一年 %.0f 筆'%(m.sum()/11.53)); 
for nm,m in (('A 做多',isA&(R[:,2]>0)),('A 做空',isA&(R[:,2]<0)),('B 做多',~isA&(R[:,2]>0)),('B 做空',~isA&(R[:,2]<0))): print('  ',nm,desc(R[m],BL[1:]))
print('逐年（空手）',' '.join('%d:%+.1f(%d)'%(q%100,x[y==q].sum(),(y==q).sum()) for q in range(2015,2027))); print('  其中 A',' '.join('%d:%+.1f(%d)'%(q%100,x[(y==q)&isA].sum(),((y==q)&isA).sum()) for q in range(2015,2027)))
def streak(x):
    r=m=0
    for v in x: r=r+1 if v<=0 else 0; m=max(m,r)
    return m
de=DAY[R[:,1].astype(int)]; mo=np.array([DATES[k][:7] for k in de]); um=np.unique(mo); ms=np.array([x[mo==k].sum() for k in um]); print('最長連輸',streak(x),'｜A',streak(x[isA]),'｜賺錢月 %.0f%% 最差月 %.1f（%s）'%(100*(ms>0).mean(),ms.min(),um[ms.argmin()]))
print('\n成本'); 
for c in (.00025,.0004,.0005,.0008): print('%.3f%%'%(100*c),'空手',desc(R,BL[1:],c),'‖ A',desc(R[isA],BL[1:],c))
print('\n晚進場'); 
for dl in (0,1,3,5,10,15): print(dl,'分',desc(sysv(delay=dl),BL[1:]),'‖ A',desc(sysv(delay=dl,use='A'),BL[1:]))
print('\n帳戶')
for seg in ('old','new'):
    ds,r0=main(seg); ix=np.array([IDX.get(q,-1) for q in ds]); print(seg,'只有規則 年化%.1f%% 回檔%.1f%% 夏普%.2f'%stats(r0,ds)[:3])
    for nm,RR in (('A+B',R),('只有 A',R[isA])):
        xx=xr(RR)
        for lab,l in (('停損一次賠1%',dict(risk=.01)),('停損一次賠2%',dict(risk=.02)),('名目1倍',dict(fix=1))):
            lv=levs(RR,**l); f=lambda h:np.where(ix>=0,mtm(RR,lv,hair=h)[ix],0); o=f(0); a=stats(r0+o,ds); c=stats(o,ds); b=stats(r0+f(xx.mean()/2),ds); e=stats(r0+f(xx.mean()),ds); print('  %-6s %-12s'%(nm,lab),'年化%6.1f%% 回檔%6.1f%% 夏普%.2f'%a[:3],'｜打對折 %6.1f%% %6.1f%% %.2f'%b[:3],'｜沒用 %6.1f%% %6.1f%% %.2f'%e[:3],'｜單獨 年化%5.1f%% 回檔%6.1f%% 夏普%.2f 平均槓桿%.2f'%(c[0],c[1],c[2],lv.mean()))
lv=levs(R,risk=.01); tot=mtm(R,lv); v=[100*(np.prod(1+tot[YR==q])-1) for q in range(2015,2027)]; eq=np.cumprod(1+tot); print('每年（停損一次賠 1%%）',' '.join('%d:%+.1f%%'%(a%100,b) for a,b in zip(range(2015,2027),v)),'回檔 %.1f%%'%(100*(eq/np.maximum.accumulate(eq)-1).min())); json.dump(dict(y=list(range(2015,2027)),r=[round(q,1) for q in v]),open('years2.json','w'))
lv=levs(R[isA],risk=.01); totA=mtm(R[isA],lv); vA=[100*(np.prod(1+totA[YR==q])-1) for q in range(2015,2027)]; print('  只有 A',' '.join('%d:%+.1f%%'%(a%100,b) for a,b in zip(range(2015,2027),vA)))
raw=z['raw']; print('\n最近的 A 訊號（空手時；當時的實際指數）')
for r,xx in list(zip(R[isA],x[isA]))[-10:]:
    i,j=int(r[0]),int(r[1]); f=raw[i]/C[i]; dd=DAY[i]; print(DATES[dd],'多' if r[2]>0 else '空','夜收 %.0f 開 %.0f 進 %.0f 出 %.0f'%(REF[dd]*f,dO[dd]*f,r[3]*f,r[4]*f),{0:'13:44',1:'停損',2:'停利'}[int(r[5])],'%+.2f ATR %+.0f 點'%(xx,r[2]*(r[4]-r[3])*f))
