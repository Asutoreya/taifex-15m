"""最壞情境：在回測裡每一個抱單的日子，隔天開盤直接跳空 −10%（或 −7%、兩天 −19%），當場出場 → 帳戶從最高點掉多少。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
def go(seg,small):
    if seg=='new': R_,tx,_=rules(start=S0,end=S1,small=small); return R_,tx,S0
    R_,tx,_=rules(start=O0,end=O1,ZT=ZTL,ZO={},D1=DAYL,small=small); return R_,tx,O0
C={b['d']:b['c'] for b in TX}; OPN={b['d']:b['o'] for b in TX}
for small in(False,True):
    R_,tx,st0=go('new',small); A=A2(R_,tx,st0); d=[a[0] for a in A]; v=np.array([a[1] for a in A]); pk=np.maximum.accumulate(np.r_[1.,v])[1:]; dd=v/pk-1
    lev=np.array([(a[2]+a[4])*10*C[a[0]]/(a[1]*4e9) for a in A])      # 正＝多、負＝空
    L_=lev[lev>.05]; H_=lev[lev<-.05]; print('\n==','1.5 倍（低於 100 萬）' if small else '標準倍數'); print('  收盤時實際槓桿：多單 中位 %.2f、95%% %.2f、最大 %.2f；放空 中位 %.2f、最大 %.2f；多單槓桿 ≥3 的天數 %d、≥3.5 的 %d（多單共 %d 天）'%(np.median(L_),np.percentile(L_,95),L_.max(),np.median(-H_),(-H_).max(),(L_>=3).sum(),(L_>=3.5).sum(),len(L_)))
    for nm,g in (('隔夜跳空 −5%',-.05),('隔夜跳空 −7%',-.07),('隔夜跳空 −10%（跌停）',-.10),('連兩天跌停、第三天才出得掉（−19%）',-.19),('連三天跌停（−27%）',-.271)):
        a=np.where(lev>.05,lev*g,np.nan); m=np.isfinite(a); hit=(1+dd[m])*(1+a[m])-1; print(f'  抱多單時 {nm}：那天賠 中位 {np.median(a[m])*100:.0f}%、最多 {np.nanmin(a)*100:.0f}%｜從最高點算 中位 {np.median(hit)*100:.0f}%、最差 5% {np.percentile(hit,5)*100:.0f}%、最差 {hit.min()*100:.0f}%｜超過 −35% 的日子 {(hit<=-.35).mean()*100:.0f}%')
    for nm,g in (('跳空 +5%',.05),('跳空 +7%',.07),('跳空 +10%（漲停）',.10)):
        a=np.where(lev<-.05,lev*g,np.nan); m=np.isfinite(a); hit=(1+dd[m])*(1+a[m])-1; print(f'  放空時 {nm}：那天賠 中位 {np.median(a[m])*100:.0f}%、最多 {np.nanmin(a)*100:.0f}%｜從最高點算 最差 {hit.min()*100:.0f}%｜超過 −35% {(hit<=-.35).mean()*100:.0f}%')
    # 歷史上真的發生的隔夜跳空（抱單時）
    dts=[b['d'] for b in tx]; ix={x:i for i,x in enumerate(dts)}; G=[]
    for x,l in zip(d,lev):
        i=ix[x]
        if abs(l)>.05 and i+1<len(tx): G.append((l*(tx[i+1]['o']/tx[i]['c']-1),x,round(l,2),round((tx[i+1]['o']/tx[i]['c']-1)*100,1)))
    G.sort(); print('  真的發生過、抱單時最痛的隔夜跳空（帳戶 %、日期、槓桿、跳空 %）',[(round(g*100,1),a,b,c) for g,a,b,c in G[:6]])
# 全部歷史（1998～）隔夜跳空的大小（不管有沒有單）
g=sorted((TX[i+1]['o']/TX[i]['c']-1,TX[i+1]['d']) for i in range(len(TX)-1)); print('\n台指 1998 起最大的向下跳空',[(d,round(x*100,1)) for x,d in g[:10]]); print('向上',[(d,round(x*100,1)) for x,d in g[-6:]])
for i,b in enumerate(TX):
    if '2025-04-01'<=b['d']<='2025-04-11': print(b['d'],b['o'],b['h'],b['l'],b['c'],'隔夜 %.1f%%'%((b['o']/TX[i-1]['c']-1)*100),'z',ZT.get(b['d']))
