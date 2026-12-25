"""空手期買選擇權＋每天避險（賺『實際波動 > 隱含波動』）：每段空手開始買平價跨式，每天收盤用微台把方向補平，走超過 1σ 或剩 2 天就換新的，空手結束就出場。
IV：vix7／14／30 在變異數×時間上內插；偏斜同 e2.py；成本：選擇權每次買或賣付權利金 2%／2（單邊 1%）＋1.5 點，避險微台每次 2.5 點×口數比例。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
from scipy.stats import norm
import itertools
v=pd.read_csv('/home/user/miyuz/taifex-vix/data/vix_txo_daily.csv',encoding='utf-8-sig'); v['d']=pd.to_datetime(v.trade_date.astype(str)).dt.strftime('%Y-%m-%d'); v=v.set_index('d')
IV=np.array([v[k].reindex(DATES).astype(float).values/100 for k in ('vix7','vix14','vix30')]); TT=np.array([5,10,21])/252.
P=pd.Series(day_c).ffill().values; ok_iv=np.isfinite(IV).all(0)
def sig(i,T,k=0.):
    tv=IV[:,i]**2*TT; x=np.interp(T,np.r_[0,TT],np.r_[0,tv]) if T<=TT[-1] else tv[-1]*T/TT[-1]; s=np.sqrt(x/T); return max(.05,s+(-.02*k if k<0 else -.01*k))
def val(i,K,T):
    F=P[i]
    if T<=1e-9: return abs(F-K),np.sign(F-K)
    s0=sig(i,T); k=np.log(K/F)/(s0*T**.5); s=sig(i,T,np.clip(k,-3,3)); d1=(np.log(F/K)+s*s*T/2)/(s*T**.5); d2=d1-s*T**.5; c=F*norm.cdf(d1)-K*norm.cdf(d2); return 2*c-F+K,2*norm.cdf(d1)-1
def run(mask,n=10,hedge=True,mv=1.,mult=1.,sgn=1):
    """回傳每天的損益（占當時指數的比例，1 單位＝名目 1 倍的跨式）"""
    out=np.zeros(ND); K=None; T=0; prem=[]
    for i in range(1,ND):
        if not(mask[i] and ok_iv[i] and ok_iv[i-1]):
            if K is not None: vv,_=val(i-1,K,T); out[i-1]-=mult*(.01*vv+1.5*P[i-1]/20000)/P[i-1]; K=None
            continue
        c=0.
        if K is not None and (T<2.5/252 or abs(np.log(P[i-1]/K))>mv*sig(i-1,T)*T**.5): vv,_=val(i-1,K,T); c+=.01*vv+1.5*P[i-1]/20000; K=None
        if K is None: K=P[i-1]; T=n/252; vv,_=val(i-1,K,T); c+=.01*vv+1.5*P[i-1]/20000; prem.append(vv/P[i-1]); od=0.
        v0,d0=val(i-1,K,T); T-=1/252; v1,_=val(i,K,T)
        if hedge: c+=abs(d0-od)*2.5*P[i-1]/20000*1.; od=d0
        out[i]=(sgn*(v1-v0-(d0 if hedge else 0)*(P[i]-P[i-1]))-mult*c)/P[i-1]
    return out,np.mean(prem)
def st(o,m):
    x=o[m]; e=np.cumsum(x); dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); s=x.std(ddof=1); k=.10/252**.5/s; y=np.sort(x)[:-5]; return '%4d天 夏普%5.2f 年化%+5.1f%%（10%%波動）回檔%5.1f%% t%5.2f 拿掉最好5天夏普%5.2f'%(len(x),x.mean()/s*252**.5,x.mean()*k*25200,dd*k*100,tstat(x),y.mean()/y.std(ddof=1)*252**.5)
FL=FLAT&ok_iv; Y=np.array([int(d[:4]) for d in DATES])
IV0=IV.copy(); ND_=ND
print('VIX 指數含偏斜，平價 IV 通常比較低 → 用幾種折扣重算（空手日買跨式、每天避險、10 日）')
for f in (1.,.95,.9,.85):
    IV[:]=IV0*f; o,pr=run(FLAT,10); x=o[FL]; k=.10/252**.5/x.std(); yr={int(y):round(o[FL&(Y==y)].sum()*k*100,1) for y in range(2020,2027) if (FL&(Y==y)).sum()}; print('平價 IV＝VIX×%.2f'%f,st(o,FL),'逐年',yr)
IV[:]=IV0*.93
print('\n以段為單位（IV×0.93）：每一段空手的合計（占指數 %）'); o,_=run(FLAT,10); b=np.flatnonzero(FL); g=np.split(b,np.flatnonzero(np.diff(b)>1)+1); seg=np.array([o[q].sum()*100 for q in g]); print(len(seg),'段，賺的 %.0f%%，平均 %+.2f%%，中位 %+.2f%%，最好 5 段 %s，其餘平均 %+.2f%%'%(100*(seg>0).mean(),seg.mean(),np.median(seg),np.round(np.sort(seg)[-5:],1),np.sort(seg)[:-5].mean()))
# 進場條件：隱含／近 5 日實際
r=np.r_[np.nan,np.diff(np.log(P))]; rv5=pd.Series(r).rolling(5).apply(lambda z:np.sqrt((z**2).mean()*252),raw=True).values; q=np.r_[np.nan,(rv5/IV0[0])[:-1]]
for lab,c in (('前 5 日實際 > 隱含',q>1),('前 5 日實際 < 隱含',q<=1)): o,_=run(FLAT&c,10); print(lab,st(o,FL&c))
# 和兩招當沖的相關
