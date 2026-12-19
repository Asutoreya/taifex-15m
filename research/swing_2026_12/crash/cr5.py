import sys; sys.path.insert(0,'/home/claude/work/st')
from cr1 import *
from live_backtest import *
print('=====')
# 1 你的規則：進場時距 1 年高點跌多少、VIX 多高 → 之後 R
R_,tx,sx=rules(end='2026-12-17'); t=R_['txL'][1]
ds,C=series(MK['台股加權'])
def dd_at(d):
    i=bisect.bisect_left(ds,d)-1; return C[i]/C[max(0,i-251):i+1].max()-1
x=np.array([dd_at(q['entryDate']) for q in t]); r=np.array([q['wR'] for q in t]); v=np.array([vix_at(q['entryDate']) for q in t])
print('台指做多 67 筆，依進場前一天加權指數離一年高點：')
for a,b in ((-1,-.15),(-.15,-.08),(-.08,-.03),(-.03,1)):
    m=(x>a)&(x<=b); print(f'  {a*100:4.0f}%～{b*100:4.0f}%: {m.sum():2d} 筆 平均 {r[m].mean():+.2f}R 勝率 {np.mean(r[m]>0):.0%}')
print('依 VIX：')
for a,b in ((0,15),(15,20),(20,25),(25,99)):
    m=(v>=a)&(v<b); print(f'  VIX {a}～{b}: {m.sum():2d} 筆 平均 {r[m].mean():+.2f}R 勝率 {np.mean(r[m]>0):.0%}')
for q in t:
    if dd_at(q['entryDate'])<=-.15: print('   大跌後進場',q['entryDate'],round(dd_at(q['entryDate'])*100),'%',q['pct'],'% R',round(q['wR'],2))
# 2 殖利率（報酬指數÷價格指數 的一年變化 − 價格一年變化）當便宜程度，台股 2004 起
td=sorted(TRI); P=MK['台股加權']
dy={}
for i in range(252,len(td)):
    d=td[i]; d0=td[i-252]
    if d in P and d0 in P: dy[d]=(TRI[d]/TRI[d0])/(P[d]/P[d0])-1
dd_=sorted(dy); yv=np.array([dy[d] for d in dd_]); pv=np.array([P[d] for d in dd_])
fw=np.array([pv[i+250]/pv[i]-1 if i+250<len(pv) else np.nan for i in range(len(pv))])
ok=~np.isnan(fw); q=np.percentile(yv[ok],[20,40,60,80])
print('\n台股殖利率（2004 起，用報酬指數推算）分五組，之後一年加權指數：')
lab=['最低','低','中','高','最高']
for k in range(5):
    lo=-1 if k==0 else q[k-1]; hi=9 if k==4 else q[k]; m=ok&(yv>lo)&(yv<=hi)
    print(f'  {lab[k]} {lo*100 if k else yv.min()*100:4.1f}%～{hi*100 if k<4 else yv.max()*100:4.1f}%: 之後一年中位 {np.median(fw[m])*100:+5.1f}% 賺錢 {np.mean(fw[m]>0):.0%} 天數 {m.sum()}')
print('最近：',dd_[-1],'殖利率約 %.1f%%'%(yv[-1]*100),'歷史百分位 %.0f%%'%(np.mean(yv<=yv[-1])*100))
# 現在的狀態
print('\n現在：加權',ds[-1],C[-1],'離一年高點 %.1f%%'%((C[-1]/C[-252:].max()-1)*100),'VIX',vix_at('2026-12-19'))
