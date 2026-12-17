"""每筆多單：固定口數 vs 每天調回同槓桿 vs 正2。同樣進出場價。"""
from base import *
rolls=json.load(open('rolls.json'))
o,t,p=run(); L_=[x for x in t if x[2]!='放空']
E2=etf_yahoo('00631l'); 
d2=sorted(E2); bad=[(a,b,round(E2[b][3]/E2[a][3]-1,3)) for a,b in zip(d2,d2[1:]) if abs(E2[b][3]/E2[a][3]-1)>.21]; print('00631L 異常跳動',bad[:10],d2[-1])
ix={d:i for i,d in enumerate(D)}
rows=[]
for (a,b,why,k,R,top) in L_:
    i,j=ix[a],ix[b]; a0=A[i-1]; lev=min(2.5,.15/(2*a0/O[i])); 
    # 出場價
    exitpx=O[i]+R*2*a0
    px=[O[i]]+[C[m] for m in range(i,j)]+[exitpx]
    r=px[-1]/px[0]-1
    fix=1+lev*r; con=1.
    for u,v in zip(px,px[1:]): con*=1+lev*(v/u-1)
    two=1+2*r; c2=1.
    for u,v in zip(px,px[1:]): c2*=1+2*(v/u-1)
    sd=np.std(np.diff(np.log(px)))*len(px)**.5 if len(px)>3 else np.nan
    e2=None
    if a in E2 and b in E2: 
        # 開盤買、出場日：外資出場用開盤；停損用收盤近似
        e2=E2[b][0 if why=='外資' else 3]/E2[a][0]-1
    # 持倉中最高點時的實際槓桿
    hi=max(px); effhi=lev*(hi/px[0])/(1+lev*(hi/px[0]-1))
    rows.append((a,b,j-i,k,lev,r*100,(fix-1)*100,(con-1)*100,(two-1)*100,(c2-1)*100,None if e2 is None else e2*100,effhi,R))
rows=np.array([[x if x is not None else np.nan for x in r[2:]] for r in rows],float); names=[(x[0],x[1]) for x in L_]
print('筆數',len(rows),' 平均進場槓桿',rows[:,2].mean().round(2),' <2 倍的比例',(rows[:,2]<2).mean().round(2))
print('各筆：固定口數 − 每天調回同槓桿（資金%）')
diff=rows[:,5]-rows[:,4]
for lo,hi in((-99,0),(0,3),(3,6),(6,10),(10,99)):
    m=(rows[:,3]>=lo)&(rows[:,3]<hi); print(f'指數漲幅 {lo}~{hi}%: {m.sum()} 筆, 固定 {rows[m,4].mean():.2f}%, 調回 {rows[m,5].mean():.2f}%, 差 {diff[m].mean():+.2f}% 複利贏的比例 {(diff[m]>0).mean():.2f}; 正2實際 {np.nanmean(rows[m,8]):.2f}%')
print('全部相乘(不含其他部位)：固定',np.prod(1+rows[:,4]/100).round(1),'調回',np.prod(1+rows[:,5]/100).round(1),'2倍固定',np.prod(1+rows[:,6]/100).round(1),'2倍調回',np.prod(1+rows[:,7]/100).round(1))
m=~np.isnan(rows[:,8]); print('正2 實際（只算有資料）',np.prod(1+rows[m,8]/100).round(1),'同筆 2倍調回',np.prod(1+rows[m,7]/100).round(1),'同筆固定',np.prod(1+rows[m,4]/100).round(1))
idx=np.argsort(-rows[:,3])[:14]
print('漲最多 14 筆: 進 出 天 k 槓桿 指數% 固定% 調回% 2固% 2調% 正2實% 最高點實際槓桿')
for q in idx: print(names[q],[round(float(x),2) for x in rows[q][:-1]])
