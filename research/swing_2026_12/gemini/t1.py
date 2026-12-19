import os, sys
"""Gemini 檢驗 1：四段切分、參數鎖第一段盲測、拿掉最大贏家。"""
import sys, itertools, os, pickle; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_backtest import *
_c=os.getcwd(); os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
SEG=[('2018/08–2020/03','2018-08-09','2020-03-31'),('2020/04–2021/12','2020-04-01','2021-12-31'),('2022/01–2022/10','2022-01-01','2022-10-31'),('2022/11–2026/12','2022-11-01','2026-12-31')]
def seg(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; b0=[x for x in v if x[0]<a]; b0=b0[-1][1] if b0 else 1.
    e=np.array([x[1]/b0 for x in w]); yrs=(len(e))/252
    dd=(e/np.maximum.accumulate(np.r_[1.,e])[1:]-1).min()*100
    r=np.diff(np.r_[1.,e])/np.r_[1.,e][:-1]
    return dict(ret=(e[-1]-1)*100,cagr=(e[-1]**(1/yrs)-1)*100,dd=dd,sh=r.mean()/r.std()*np.sqrt(252) if r.std() else 0)
def streak(ts):
    m=k=0
    for t in ts:
        k=k+1 if t['R']<0 else 0; m=max(m,k)
    return m
runs={}
for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
    sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
    Q,t2,_=rules(end=END,ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); v=account(Q,t2,mult=M)
    runs[(l,w,a,b)]=(v,Q['txL'][1])
pickle.dump({k:([(x[0],x[1]) for x in v],t) for k,(v,t) in runs.items()},open('/tmp/nb81.pkl','wb'))
main=(5,60,1.5,-1.5)
print('== 四段：主參數 vs 81 組')
for lab,a,b in SEG:
    s=seg(runs[main][0],a,b); n=[seg(v,a,b) for v,_ in runs.values()]
    ts=[t for t in runs[main][1] if a<=t['entryDate']<=b]; wr=sorted([t['wR'] for t in ts],reverse=True)
    q=lambda k,p:np.percentile([x[k] for x in n],p)
    print(f"{lab}｜主參數 總報酬 {s['ret']:7.1f}% 年化 {s['cagr']:6.1f}% 回檔 {s['dd']:6.1f}% Sh {s['sh']:.2f}｜{len(ts)} 筆 勝率 {np.mean([t['R']>0 for t in ts])*100:.0f}% 平均 {np.mean(wr):+.2f}R 拿掉最好 2 筆 {np.mean(wr[2:]) if len(wr)>2 else float('nan'):+.2f}R 最長連虧 {streak(ts)}")
    print(f"      81 組：年化 中位 {q('cagr',50):6.1f}%（5%～95%: {q('cagr',5):.1f}～{q('cagr',95):.1f}）回檔 中位 {q('dd',50):.1f}% 最差 5% {q('dd',5):.1f}%｜主參數年化排第 {sum(x['cagr']>s['cagr'] for x in n)+1}/81｜賺錢的組 {sum(x['ret']>0 for x in n)}/81")
print('\n== 參數鎖在第一段：第一段年化（或 Sharpe）最好的組，後面三段表現')
s1={k:seg(v,SEG[0][1],SEG[0][2]) for k,(v,_) in runs.items()}
for key in ('cagr','sh'):
    best=sorted(s1,key=lambda k:-s1[k][key])[:5]
    for k in best[:3]:
        rest=seg(runs[k][0],SEG[1][1],SEG[3][2]); tot=seg(runs[k][0],SEG[0][1],SEG[3][2])
        print(f"  以{key}挑 {k}：第一段 {s1[k]['cagr']:.1f}%｜後三段 年化 {rest['cagr']:.1f}% 回檔 {rest['dd']:.1f}% Sh {rest['sh']:.2f}｜全期 {tot['cagr']:.1f}%")
    top5=[seg(runs[k][0],SEG[1][1],SEG[3][2]) for k in best]
    print(f"  前 5 組後三段平均年化 {np.mean([x['cagr'] for x in top5]):.1f}%")
rest_all=[seg(v,SEG[1][1],SEG[3][2]) for v,_ in runs.values()]
print('  81 組後三段年化 中位 %.1f%%，主參數後三段 %.1f%%'%(np.median([x['cagr'] for x in rest_all]),seg(runs[main][0],SEG[1][1],SEG[3][2])['cagr']))
from scipy.stats import spearmanr
for i in range(3):
    a=[seg(runs[k][0],SEG[i][1],SEG[i][2])['sh'] for k in runs]; b=[seg(runs[k][0],SEG[i+1][1],SEG[i+1][2])['sh'] for k in runs]
    print(f'  第 {i+1} 段 vs 第 {i+2} 段 Sharpe 排名相關 {spearmanr(a,b)[0]:+.2f}')
# 拿掉最大贏家（帳戶層：那幾筆持有期間的日報酬改成 0）
print('\n== 拿掉最大贏家（那幾筆持有期間當作空手、不賺不賠）')
v=runs[main][0]; ts=runs[main][1]; D=[x[0] for x in v]; e=np.array([x[1] for x in v]); r=np.r_[0,e[1:]/e[:-1]-1]
order=sorted(ts,key=lambda t:-t['wR'])
for k in (0,1,2,3,5,10):
    rr=r.copy()
    for t in order[:k]:
        i0=bisect.bisect_left(D,t['entryDate']); i1=bisect.bisect_left(D,t['exitDate'])
        rr[i0:i1+1]=0
    eq=np.cumprod(1+rr); yrs=len(eq)/252
    print(f"  拿掉前 {k:2d} 名（{', '.join(t['entryDate'][2:] for t in order[:k][-3:])}…）：40 萬 → {eq[-1]*40:7.0f} 萬 年化 {(eq[-1]**(1/yrs)-1)*100:5.1f}% 回檔 {(eq/np.maximum.accumulate(eq)-1).min()*100:.1f}%")
wr=np.array(sorted([t['wR'] for t in ts],reverse=True)); print('  每筆 R：全部平均 %+.2f，拿掉前 5 筆 %+.2f，中位 %+.2f'%(wr.mean(),wr[5:].mean(),np.median(wr)))
rng=np.random.default_rng(3); bs=[rng.choice(wr,len(wr)).mean() for _ in range(5000)]
print('  每筆平均 R 自助抽樣 5%%～95%%：%+.2f～%+.2f，<0 的機率 %.1f%%'%(np.percentile(bs,5),np.percentile(bs,95),np.mean(np.array(bs)<0)*100))
