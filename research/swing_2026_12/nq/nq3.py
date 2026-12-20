"""每日權重型回測：收盤決定權重，隔天開盤換。200 日線趨勢、波動目標、外資 z／散戶／VIX 疊加。"""
from base import *
print('=====')
N=len(NQ); D=DN
c=np.array([b['c'] for b in NQ]); o=np.array([b['o'] for b in NQ])
lr=np.r_[0,np.diff(np.log(c))]
sig20=np.array([lr[max(0,i-19):i+1].std()*np.sqrt(252) if i>=20 else np.nan for i in range(N)])
sig60=np.array([lr[max(0,i-59):i+1].std()*np.sqrt(252) if i>=60 else np.nan for i in range(N)])
ma=lambda n: np.array([b[f'ma{n}'] or np.nan for b in NQ])
M200,M50,M100,M20=ma(200),ma(50),ma(100),ma(20)
vx=np.array([VIX.get(d,np.nan) for d in D])
zt=np.full(N,np.nan); zu=np.full(N,np.nan)
# 外資 z：台股日期 T → 第一個美股日期 > T 的開盤才知道（收盤權重用「最近一個已知」）
for d,z in ZT.items():
    j=bisect.bisect_right(D,d)
    if j<N: zt[j]=z            # 在 j 這天開盤前已知 → 以 j 收盤的權重決策可用（保守：當天收盤才換）
for d,z in ZU.items():
    j=bisect.bisect_right(D,SG.release(d))
    if j<N: zu[j]=z
def ffill(a,lim):
    out=a.copy(); last=np.nan; age=999
    for i in range(N):
        if not np.isnan(a[i]): last=a[i]; age=0
        else: age+=1
        out[i]=last if age<=lim else np.nan
    return out
def bt(w,start,end='2026-12-31',cost=0.0005,band=0.2):
    """w[i]＝第 i 天收盤後決定的權重，第 i+1 天開盤生效；變動小於 band（相對）就不換。"""
    s=bisect.bisect_left(D,start); e=bisect.bisect_right(D,end)
    E=1.0; cur=0.0; out=[]
    for i in range(s,e):
        if i==s: out.append(E); 
        else:
            E*=1+cur*(o[i]/c[i-1]-1)
            tgt=w[i-1] if not np.isnan(w[i-1]) else 0.0
            if (cur==0)!=(tgt==0) or abs(tgt-cur)>band*max(abs(cur),1e-9):
                E*=1-abs(tgt-cur)*cost; cur=tgt
            E*=1+cur*(c[i]/o[i]-1); out.append(E)
    e_=np.array(out); r=np.diff(np.log(e_)); yrs=len(e_)/252; dd=e_/np.maximum.accumulate(e_)-1
    return dict(cagr=(e_[-1]**(1/yrs)-1)*100,dd=dd.min()*100,sh=r.mean()/r.std()*np.sqrt(252),inm=None,eq=e_)
def line(lab,w,periods):
    s=[]
    for p in periods:
        r=bt(w,*p); s.append(f"{r['cagr']:5.1f}%／{r['dd']:6.1f}%／{r['sh']:.2f}")
    print(f'{lab:<34}'+'｜'.join(s))
P=[('1990-01-02',),('2000-01-03',),('2010-01-04',),('2018-08-09',),('2022-01-03',)]
print('期間：1990～｜2000～｜2010～｜2018/8～｜2022～（年化／最大回檔／Sharpe）')
one=np.ones(N)
line('買進持有 1 倍',one,P)
line('買進持有 2 倍（每天再平衡）',2*one,P)
above=lambda m,b=0: np.where(c>m*(1+b),1.0,0.0)
def hyst(m,bu,bd):
    w=np.zeros(N); st=0
    for i in range(N):
        if np.isnan(m[i]): continue
        if not st and c[i]>m[i]*(1+bu): st=1
        elif st and c[i]<m[i]*(1-bd): st=0
        w[i]=st
    return w
T200=hyst(M200,0,0); T200b=hyst(M200,.01,.02); T100=hyst(M100,0,0); T50=hyst(M50,0,0)
line('200 日線上 2 倍',2*T200,P)
line('200 日線上 2 倍（上 1%進、下 2%出）',2*T200b,P)
line('100 日線上 2 倍',2*T100,P)
line('50 日線上 2 倍',2*T50,P)
for tv in (0.30,0.40,0.50):
    L=np.minimum(2.5,tv/np.where(np.isnan(sig20),np.inf,sig20))
    line(f'波動目標 {tv:.0%}（最多 2.5 倍）',L,P)
    line(f'  ＋200 日線上才做',L*T200b,P)
L40=np.minimum(2.5,0.40/np.where(np.isnan(sig20),np.inf,sig20))
# 疊加外資 z（2018 起）：最近 5 個美股日內有 z≥1.5 → ×1.25；z≤−1.5 → ×0.5
ztf=ffill(zt,5)
for up_,dn_ in ((1.25,0.5),(1.5,0.5),(1.0,0.5),(1.25,1.0),(1.25,0.0)):
    k=np.where(ztf>=1.5,up_,np.where(ztf<=-1.5,dn_,1.0))
    line(f'波動 40%＋200 日線＋外資 z ×{up_}/×{dn_}',L40*T200b*k,P[3:])
# 200 日線下的時候，散戶大賣或 VIX≥30 → 也進場（逆勢）
zuf=ffill(zu,15); vxf=vx
fear=np.where((zuf<=-1.5)|(vxf>=30),1.0,0.0)
line('波動 40%＋(200 日線上 或 散戶大賣／VIX≥30)',L40*np.maximum(T200b,fear),P)
line('波動 40%＋(200 日線上 或 VIX≥30)',L40*np.maximum(T200b,np.where(vxf>=30,1.,0.)),P)
