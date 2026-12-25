"""規格的 p＝0.003：只看門檻 1.5%、把波動序列在交易日上平移（每 1 天一格），不同的最小平移量。再算波動高低段落有幾段（有效樣本）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from vol import *
import shorts as Q
vd=Q.atr/Q.dc; ok=np.flatnonzero(np.isfinite(vd)); vv=vd[ok]; pos={Q.dates[i]:j for j,i in enumerate(ok)}
def go(nm,L):
    L=[t for t in L if t['d']>='2011']; r=np.array([t['r'] for t in L]); i=np.array([pos[t['vd']] for t in L]); M=len(vv); d0=None; o=[]
    for k in range(M):
        h=vv[(i+k)%M]>=.015; o.append(r[h].mean()-r[~h].mean() if h.sum()>5 else np.nan)
    o=np.array(o); print(nm,'差',round(o[0],3),{m:round(float(np.mean(o[m:M-m]>=o[0])),4) for m in(20,60,120,250)},'平移後的差：標準差',round(float(np.nanstd(o[60:-60])),3),'平均',round(float(np.nanmean(o[60:-60])),3))
go('gap10 全部日子',[t for t in B if t['kind']=='g']); go('gap10 允許',G); go('night 全部',[t for t in B if t['kind']=='n']); go('night 允許',N)
h=vv>=.015; seg=np.flatnonzero(np.diff(h.astype(int))==1); print('2011 起波動≥1.5% 的天數',int(h.sum()),'／',len(h),'，分成',len(seg),'段；連續 ≥10 天的',sum(1 for a in seg if h[a+1:a+11].all()),'段')
gA=[t for t in B if t['kind']=='g']; ep={}; e=-1
for j in range(len(h)):
    if h[j] and (j==0 or not h[max(0,j-20):j].any()): e+=1
    ep[Q.dates[ok[j]]]=e if h[j] else None
from collections import defaultdict
D=defaultdict(list); [D[ep[t['vd']]].append(t) for t in gA if t['v']>=.015]; print('gap10 全部日子的 192 筆分布在',len(D),'個高波動時期；各期（起日 筆數 平均）',[(v[0]['d'],len(v),round(float(np.mean([t['r'] for t in v])),2)) for k,v in sorted(D.items(),key=lambda x:x[1][0]['d'])])
m=np.array([np.mean([t['r'] for t in v]) for v in D.values()]); n=np.array([len(v) for v in D.values()]); lo=np.mean([t['r'] for t in gA if t['v']<.015]); rng=np.random.default_rng(1); ks=list(D.values()); bs=[np.mean([t['r'] for j in rng.integers(0,len(ks),len(ks)) for t in ks[j]]) for _ in range(5000)]; print('以『時期』為單位重抽：高波動平均',round(float(np.mean([t['r'] for v in ks for t in v])),3),'95% 區間',np.percentile(bs,[2.5,97.5]).round(3),'；比低波動平均',round(float(lo),3),'高的機率',round(float(np.mean(np.array(bs)>lo)),3))
