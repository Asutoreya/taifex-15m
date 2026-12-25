"""E2 台指選擇權：隱含波動率（vix7／vix14／vix30，2020/1～）vs 之後實際波動；空手日買／賣一週、兩週的有限風險部位（鐵蝶式、買權價差、勒式＋保護）。
價格用 Black-76＋真實 IV（平價）＋固定偏斜（每 −1σ 多 2 個波動率點、+1σ 少 1 點），成本：每腳 1.5 點＋ATM 權利金 2% 價差。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
from scipy.stats import norm
v=pd.read_csv('/home/user/miyuz/taifex-vix/data/vix_txo_daily.csv',encoding='utf-8-sig'); v['d']=pd.to_datetime(v.trade_date.astype(str)).dt.strftime('%Y-%m-%d'); v=v.set_index('d'); IV={k:v[k].reindex(DATES).astype(float).values/100 for k in ('vix7','vix14','vix30')}
P=pd.Series(day_c).ffill().values; r=np.r_[np.nan,np.diff(np.log(P))]; raw_ok=np.isfinite(IV['vix30'])
def rv(n): x=pd.Series(r); return (x.rolling(n).apply(lambda z:np.sqrt((z**2).mean()*252),raw=True).shift(-n)).values
FL=FLAT; LG=STATE=='long'; Z5=STATE=='0050'
print('日數 有IV',raw_ok.sum(),'空手且有IV',(raw_ok&FL).sum())
for k,n in (('vix7',5),('vix14',10),('vix30',21)):
    f=rv(n); d=(f-IV[k])*100; 
    for lab,m in (('全部',raw_ok),('空手',FL),('抱0050',Z5),('多單',LG)): q=m&np.isfinite(d); print(k,f'之後{n}日實際−隱含（波動率點）',lab,'n',q.sum(),'平均 %+.2f 中位 %+.2f，實際>隱含 %.0f%%'%(d[q].mean(),np.median(d[q]),(d[q]>0).mean()*100),'變異比 RV²/IV² %.2f'%((f[q]**2).mean()/(IV[k][q]**2).mean()))
def b76(F,K,T,s,cp): d1=(np.log(F/K)+s*s*T/2)/(s*T**.5); d2=d1-s*T**.5; return cp*(F*norm.cdf(cp*d1)-K*norm.cdf(cp*d2))
def struct(n,ivk,legs,mask,step=1):
    """legs: [(數量, 履約價離平價幾個σ, cp)]；持有到第 n 天收盤結算（歐式）。回傳 每單位平價跨式權利金 的損益。"""
    out=[]; i=0; iv=IV[ivk]
    while i<ND-n:
        if mask[i] and np.isfinite(iv[i]):
            F=P[i]; T=n/252; s0=iv[i]; sd=s0*T**.5; prem=0; pay=0; cost=0; atm=b76(F,F,T,s0,1)+b76(F,F,T,s0,-1)
            for q,k,cp in legs: K=F*np.exp(k*sd); s=max(.05,s0+(-.02*k if k<0 else -.01*k)); p=b76(F,K,T,s,cp); prem+=q*p; pay+=q*max(cp*(P[i+n]-K),0); cost+=abs(q)*(1.5*F/20000+.02*p)
            out.append((DATES[i],(pay-prem-cost)/atm)); i+=n if step==0 else step
        else: i+=1
    return pd.DataFrame(out,columns=['d','x'])
S_={'賣平價跨式':[(-1,0,1),(-1,0,-1)],'鐵蝶（賣平價、買 ±1.5σ）':[(-1,0,1),(-1,0,-1),(1,1.5,1),(1,-1.5,-1)],'鐵兀鷹（賣 ±1σ、買 ±2σ）':[(-1,1,1),(-1,-1,-1),(1,2,1),(1,-2,-1)],'買平價跨式':[(1,0,1),(1,0,-1)],'買 ±1σ 勒式':[(1,1,1),(1,-1,-1)],'賣買權價差（賣 0.5σ、買 1.5σ）':[(-1,.5,1),(1,1.5,1)],'賣賣權價差（賣 −0.5σ、買 −1.5σ）':[(-1,-.5,-1),(1,-1.5,-1)],'買賣權':[(1,0,-1)],'買買權':[(1,0,1)]}
for nm,legs in S_.items():
    o=[]
    for n,k in ((5,'vix7'),(10,'vix14')):
        for lab,m in (('全部',raw_ok),('空手',FL),('季線下',PC<MA60)):
            x=struct(n,k,legs,m,0).x.values; o.append(f'{n}日{lab} {len(x)}筆 {x.mean()*100:+.0f}%(t{tstat(x):.1f},中位{np.median(x)*100:+.0f}%,最差{x.min()*100:.0f}%)')
    print(nm,' ｜ '.join(o))
# 有條件：IV 高低、期限結構
ts=IV['vix7']/IV['vix30']; pr=rv(5)/IV['vix7']
for lab,m in (('全部',raw_ok),('空手',FL)):
    for c,q in (('vix7/vix30<0.9',ts<.9),('0.9～1.05',(ts>=.9)&(ts<1.05)),('>1.05',ts>=1.05)): z=pr[m&q&np.isfinite(pr)]; print(lab,c,len(z),'5日實際/隱含 平均%.2f 中位%.2f'%(z.mean(),np.median(z)) if len(z) else '')
