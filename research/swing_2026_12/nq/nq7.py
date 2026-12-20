exec(open('nq3.py').read().split("P=[('1990")[0].replace("print('=====')",""))
print('=====')
def hyst(m,bu,bd):
    w=np.zeros(N); st=0
    for i in range(N):
        if np.isnan(m[i]): continue
        if not st and c[i]>m[i]*(1+bu): st=1
        elif st and c[i]<m[i]*(1-bd): st=0
        w[i]=st
    return w
T200b=hyst(M200,.01,.02)
# 外資狀態：z≥+1.5 → 1，z≤−1.5 → 0（維持到下一個訊號）；散戶 z≤−1.5 → 也設 1
st=np.zeros(N); s_=0
for i in range(N):
    if not np.isnan(zt[i]):
        if zt[i]>=1.5: s_=1
        elif zt[i]<=-1.5: s_=0
    if not np.isnan(zu[i]) and zu[i]<=-1.5: s_=1
    st[i]=s_
sigma=np.where(np.isnan(sig20),np.inf,sig20)
P=[('2018-08-09','2026-12-11'),('2018-08-09','2022-06-30'),('2022-07-01','2026-12-11')]
def line(lab,w):
    out=[]
    for p in P:
        r=bt(w,*p); out.append(f"{r['cagr']:5.1f}%／{r['dd']:6.1f}%／{r['sh']:.2f}")
    print(f'{lab:<30}'+'｜'.join(out))
print('2018/8～｜2018/8～2022/6｜2022/7～（年化／回檔／Sharpe）')
line('2 倍買進持有',2*np.ones(N))
line('外資狀態 2 倍（不設停損）',2*st)
line('外資狀態且 200 日線上 2 倍',2*st*T200b)
line('外資狀態 × 波動 40%（最多 2 倍）',np.minimum(2,0.4/sigma)*st)
line('200 日線上 × 波動 40%',np.minimum(2,0.4/sigma)*T200b)
line('200 日線上 × 波動 40% × 外資 z',np.minimum(2,0.4/sigma*T200b*np.where(ffill(zt,5)>=1.5,1.25,np.where(ffill(zt,5)<=-1.5,0.5,1.0))))
line('(外資狀態 或 200 日線上) × 波動 40%',np.minimum(2,0.4/sigma)*np.maximum(st,T200b))
