"""F2 提早回場：空手日（外資 z 介於 0.75～1.5、VIX 從高點回落、停損出場後訊號還在）買台指。
用台指日盤開→隔天開（08:45→08:45）報酬，前一天收盤的訊號。樣本：空手日；較大樣本：2011 起全部『季線下』的日子。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
Zf=np.full(ND,np.nan); 
for d,z in zip(st.date,st.z_fut):
    if d in DIX: Zf[DIX[d]]=z
rd=lambda f,h=0:pd.read_csv(f)
v=pd.read_csv(S+'world/yahoo_us/y_us_vix.csv'); v.columns=[c.lower() for c in v.columns]; v['date']=pd.to_datetime(v.date); v=v.set_index('date').close.dropna()
D=pd.to_datetime(DATES); vv=v.reindex(v.index.union(D)).ffill(); V=vv.shift(1).reindex(D).values      # 訊號日台股收盤時已知的最後一個美股收盤（前一天）
Vs=pd.Series(V); hi20=Vs.rolling(20).max().values; ma10=Vs.rolling(10).mean().values
op=day_o; r1=np.r_[(op[2:]/op[1:-1]-1),np.nan,np.nan]*100       # 訊號日 i 收盤 → i+1 08:45 進、i+2 08:45 出
A1=ATR/pd.Series(day_c).ffill().values*100; R1=r1/A1
UPn=np.r_[PC[1:]>MA60[1:],False]                        # 訊號日收盤和 60 日線（MA60 是昨收的，往前移一格）
FLn=np.r_[FLAT[1:],False]; NOn=np.r_[NOPOS[1:],False]
f=lambda q:(lambda x:'%4d天 %+.3fATR/日 t%4.1f 夏普%+.2f'%(len(x),x.mean(),tstat(x),x.mean()/x.std()*252**.5) if len(x)>5 else '%d天'%len(x))(R1[q&np.isfinite(R1)])
print('z_fut 分組（訊號日 z → 隔天抱一天）'); 
for a_,b_ in ((-9,-1.5),(-1.5,-.75),(-.75,0),(0,.75),(.75,1.0),(1.0,1.25),(1.25,1.5),(.75,1.5),(1.5,9)): q=(Zf>=a_)&(Zf<b_); print(f'  z {a_}～{b_}','空手',f(q&FLn),'｜抱0050',f(q&NOn&~FLn),'｜全部季線下',f(q&~UPn),'｜全部',f(q))
print('VIX 從高點回落（20 天最高 ≥ H，現在 ≤ 最高×x）')
ok=np.isfinite(V)
for H in (25,30,35,40):
    for x in (.7,.8,.9): q=ok&(hi20>=H)&(V<=hi20*x); y=np.array([d>='2011-02-01' for d in DATES]); print(f'  最高≥{H} 回落到 {x}','空手',f(q&FLn),'｜季線下（2011 起全部）',f(q&~UPn&y),'｜沒回落',f(ok&(hi20>=H)&(V>hi20*x)&~UPn&y))
print('持有天數（VIX 高點 ≥30、回落到 .8，季線下，第一次出現才進）')
q=ok&(hi20>=30)&(V<=hi20*.8)&~UPn; first=q&~np.r_[False,q[:-1]]
for h in (1,3,5,10,20):
    y=np.full(ND,np.nan); y[:-h-1]=(op[h+1:]/op[1:-h]-1)*100/A1[:-h-1]; b=y[(~UPn)&np.isfinite(y)]; z=y[first&np.isfinite(y)]; z2=y[first&FLn&np.isfinite(y)]; print('  抱',h,'天 n%d %+.2f（季線下平均 %+.2f）'%(len(z),z.mean(),b.mean()),'空手 n%d %+.2f'%(len(z2),z2.mean()) if len(z2) else '')
