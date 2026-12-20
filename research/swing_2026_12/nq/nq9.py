"""最終版那斯達克趨勢規則（200 日線＋波動目標 40%、最多 2 倍、不用外資 z）的所有數字。"""
src=open('nq6.py').read()
exec(open('nq4.py').read().split("print('2018/8～2026/12/11")[0].replace("W_NQ=np.minimum(2.0,L40*T200b*k)","W_NQ=np.minimum(2.0,L40*T200b)"))
exec(src.split("print('=====')")[1].split("print('美國帳戶")[0])
print('=====')
def S(e):
    e=np.asarray(e); r=np.diff(np.log(e)); yrs=len(e)/252; dd=e/np.maximum.accumulate(e)-1
    return f"{(e[-1]**(1/yrs)-1)*100:.1f}%／{dd.min()*100:.1f}%／{r.mean()/r.std()*np.sqrt(252):.2f}"
print('那斯達克規則 2018/8～2026/12/11（美股日期）', S(eNQ_us))
rt=np.r_[0,np.diff(eTX0)/eTX0[:-1]]; r50=np.r_[0,np.diff(eTX)/eTX[:-1]]; rn=np.r_[0,np.diff(eNQ)/eNQ[:-1]]
print('台灣帳戶：現在', S(eTX), '｜空手全做那斯達克', S(np.cumprod(1+np.where(busy,rt,rn))), '｜空手一半那斯達克一半 0050', S(np.cumprod(1+np.where(busy,rt,0.5*rn+0.5*(r50-rt)))), '｜各半不再平衡', S(0.5*eTX+0.5*eNQ))
rs=np.r_[0,np.diff(eS)/eS[:-1]]; rn2=np.r_[0,np.diff(eN)/eN[:-1]]
print('美國帳戶：費半', S(eS), '｜那斯達克', S(eN), '｜各半每天再平衡', S(np.cumprod(1+0.5*rs+0.5*rn2)), '｜各半不再平衡', S(0.5*eS+0.5*eN), f'｜相關 {np.corrcoef(rs[1:],rn2[1:])[0,1]:.2f}')
k=int(np.argmin(eS/np.maximum.accumulate(eS))); p=int(np.argmax(eS[:k+1])); print('  費半最大回檔', DS_[p], DS_[k], f'同期那斯達克 {(eN[k]/eN[p]-1)*100:+.1f}%')
import collections
yy=collections.defaultdict(lambda:[1.,1.,1.])
for i in range(1,len(DT)): yy[DT[i][:4]][0]*=1+r50[i]
du=D[bisect.bisect_left(D,'2018-08-09'):bisect.bisect_right(D,'2026-12-11')]
for i in range(1,len(du)): yy[du[i][:4]][1]*=eNQ_us[i]/eNQ_us[i-1]
for i in range(1,len(DS_)): yy[DS_[i][:4]][2]*=eS[i]/eS[i-1]
print('逐年 台指規則／那斯達克規則／費半規則：'+'  '.join(f'{y} {a*100-100:+.0f}/{b*100-100:+.0f}/{c*100-100:+.0f}' for y,(a,b,c) in sorted(yy.items())))
print('在場比例', round(np.mean(W_NQ[bisect.bisect_left(D,'2018-08-09'):bisect.bisect_right(D,'2026-12-11')]>0)*100), '% 平均槓桿（在場時）', round(W_NQ[bisect.bisect_left(D,'2018-08-09'):][W_NQ[bisect.bisect_left(D,'2018-08-09'):]>0].mean(),2))
