from cr1 import *
ENT=['now','bounce10','ma20','ma50','vix']
print('== 事件研究：跌超過 D 後，各種「落底」訊號進場；之後報酬與進場後還會再跌多少（各市場合計）')
rows=[]
for D in (.15,.2,.25,.3):
    for en in ENT:
        E=[]
        for nm,m in MK.items():
            ds,C=series(m)
            if en=='vix' and ds[0]<'1990-03-01': 
                k=bisect.bisect_left(ds,'1990-06-01'); ds,C=ds[k:],C[k:]
            st,ev=signals(ds,C,D=D,entry=en)
            for x in ev: x['mk']=nm
            E+=ev
        r=lambda k:np.array([x[k] for x in E if not np.isnan(x[k])])
        a,b,c,mae=r('r60'),r('r120'),r('r250'),r('mae')
        rows.append((D,en,len(E),np.median(c)*100,np.mean(c>0)*100,np.mean(b)*100,np.median(mae)*100,np.percentile(mae,10)*100,np.mean([x['why']=='停損' for x in E if 'why' in x])*100))
        print(f"跌{D*100:.0f}% {en:9s} {len(E):3d} 次｜之後一年 中位 {np.median(c)*100:+5.1f}% 賺錢 {np.mean(c>0)*100:3.0f}%｜半年平均 {np.mean(b)*100:+5.1f}%｜進場後再跌 中位 {np.median(mae)*100:5.1f}% 最差一成 {np.percentile(mae,10)*100:5.1f}%｜停損出場 {rows[-1][-1]:3.0f}%")
# 對照：任何一天買進，一年後
allr=[]
for nm,m in MK.items():
    ds,C=series(m); allr+=list(C[250:]/C[:-250]-1)
print('對照：隨便哪天買，一年後中位 %+.1f%%，賺錢 %.0f%%'%(np.median(allr)*100,np.mean(np.array(allr)>0)*100))
