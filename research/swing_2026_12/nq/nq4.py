"""台指規則 × 那斯達克規則的組合：只做台指、只做那斯達克、空手時改抱那斯達克、各半；以及三個市場輪動。"""
exec(open('nq3.py').read().split("P=[('1990")[0].replace("print('=====')",""))
import os
print('=====')
M=10*36915/10700
_c=os.getcwd(); os.chdir('/home/claude/work/st')
Q,t2,_=rules(end='2026-12-11')
vTX=account(Q,t2,mult=M); vTX0=account(Q,t2,mult=M,sw=0.0)
os.chdir(_c)
DT=[x[0] for x in vTX]; eTX=np.array([x[1] for x in vTX]); eTX0=np.array([x[1] for x in vTX0])
busy=np.array([(x[2]>0 or x[3]>0 or x[4]!=0) for x in vTX0])
busy=busy|np.r_[False,busy[:-1]]   # 前一天收盤或今天收盤有部位：當天損益算台指規則的
print(f'台指規則在場（期貨／正2／放空）比例：{busy.mean()*100:.0f}%')
def hyst(m,bu,bd):
    w=np.zeros(N); st=0
    for i in range(N):
        if np.isnan(m[i]): continue
        if not st and c[i]>m[i]*(1+bu): st=1
        elif st and c[i]<m[i]*(1-bd): st=0
        w[i]=st
    return w
T200b=hyst(M200,.01,.02)
ztf=ffill(zt,5); L40=np.minimum(2.0,0.40/np.where(np.isnan(sig20),np.inf,sig20))
k=np.where(ztf>=1.5,1.25,np.where(ztf<=-1.5,0.5,1.0))
W_NQ=np.minimum(2.0,L40*T200b*k)          # 40 萬只能用正2（00670L）→ 最多 2 倍
r=bt(W_NQ,'2018-08-09','2026-12-11'); eNQ_us=r['eq']
DU=D[bisect.bisect_left(D,'2018-08-09'):bisect.bisect_right(D,'2026-12-11')]
def nq_at(d):   # 台股日期 d 早上已知的那斯達克淨值（d 之前最後一個美股收盤）
    j=bisect.bisect_left(DU,d)-1
    return eNQ_us[max(j,0)]
eNQ=np.array([nq_at(d) for d in DT])
def S(e):
    e=np.asarray(e); r=np.diff(np.log(e)); yrs=len(e)/252; dd=e/np.maximum.accumulate(e)-1
    return f"年化 {(e[-1]**(1/yrs)-1)*100:5.1f}%／回檔 {dd.min()*100:6.1f}%／Sharpe {r.mean()/r.std()*np.sqrt(252):.2f}"
print('2018/8～2026/12/11，40 萬台灣帳戶（台指規則含成本、整數口；那斯達克用正2，理想部位、每邊 0.05%）')
print('只做台指規則（現在，空手抱 0050）', S(eTX))
print('只做台指規則（空手放現金）      ', S(eTX0))
print('只做那斯達克規則                ', S(eNQ))
rt=np.r_[0,np.diff(eTX0)/eTX0[:-1]]; rn=np.r_[0,np.diff(eNQ)/eNQ[:-1]]; r50=np.r_[0,np.diff(eTX)/eTX[:-1]]
comb=np.cumprod(1+np.where(busy,rt,rn)); print('台指有單做台指，空手改做那斯達克', S(comb))
comb2=np.cumprod(1+np.where(busy,rt,np.maximum(rn,-9)*0+rn*0.5+ (r50-rt)*0.5)); print('空手時一半那斯達克一半 0050      ', S(comb2))
half=0.5*eTX+0.5*eNQ; print('各半（一開始分好、不再平衡）     ', S(half))
hm=np.cumprod(1+0.5*r50+0.5*rn); print('各半（每天再平衡）               ', S(hm))
c1=np.corrcoef(r50[1:],rn[1:])[0,1]; print(f'兩套每天報酬相關 {c1:.2f}')
import collections
yy=collections.defaultdict(lambda:[1,1,1])
for i in range(1,len(DT)):
    y=DT[i][:4]; yy[y][0]*=1+r50[i]; yy[y][1]*=1+rn[i]; yy[y][2]*=1+np.where(busy,rt,rn)[i]
print('逐年（台指規則／那斯達克規則／空手改做那斯達克）：'+'  '.join(f'{y} {a*100-100:+.0f}/{b*100-100:+.0f}/{c*100-100:+.0f}%' for y,(a,b,c) in sorted(yy.items())))
