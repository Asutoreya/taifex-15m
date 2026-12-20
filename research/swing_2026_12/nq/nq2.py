"""那斯達克規則回測：各種進場組合 × 部位大小，2018/8～2026/12（外資 z 有資料的期間）與長期。"""
from base import *
import itertools
print('=====')
ft=lambda z:f'外資 z {z:+.2f}'
S0,E0='2018-08-09','2026-12-11'
EN_F=[(d,'enter',ft(z),d) for d,z in ZT.items() if z>=1.5]
EX_F=[(d,'exit',ft(z),d) for d,z in ZT.items() if z<=-1.5]
EN_U=[(SG.release(d),'enter',f'散戶 z {z:+.2f}',d) for d,z in ZU.items() if z<=-1.5]
EX_U=[(SG.release(d),'exit',f'散戶 z {z:+.2f}',d) for d,z in ZU.items() if z>=1.5]
EN_V30=[(b['d'],'enter','VIX≥30',b['d']) for b in NQ if VIX.get(b['d'],0)>=30]
up=lambda b,n: b[f'ma{n}'] and b['c']>b[f'ma{n}']
EN_V25X=[(NQ[i]['d'],'enter','VIX≥25 站上20日線',NQ[i]['d']) for i in range(1,len(NQ)) if VIX.get(NQ[i]['d'],0)>=25 and up(NQ[i],20) and not up(NQ[i-1],20)]
EN_200=[(NQ[i]['d'],'enter','站上200日線',NQ[i]['d']) for i in range(1,len(NQ)) if up(NQ[i],200) and not up(NQ[i-1],200)]
EX_200=[(NQ[i]['d'],'exit','跌破200日線',NQ[i]['d']) for i in range(1,len(NQ)) if NQ[i]['ma200'] and not up(NQ[i],200) and up(NQ[i-1],200)]
def show(lab,items,start=S0,end=E0,bars=NQ,modes=('atr','fixed'),trail=True):
    r=run(bars,items,start)
    ts=[t for t in r[1] if t['entryDate']<=end]
    n=len(ts); w=np.mean([t['R']>0 for t in ts])*100 if n else 0; aR=np.mean([t['R'] for t in ts]) if n else 0
    days=sum((bisect.bisect_left([b['d'] for b in bars],t['exitDate'])-bisect.bisect_left([b['d'] for b in bars],t['entryDate'])) for t in ts)
    tot=bisect.bisect_left([b['d'] for b in bars],end)-bisect.bisect_left([b['d'] for b in bars],start)
    s=' '.join(f"{m}: {x['cagr']:.1f}%／{x['dd']:.1f}%／{x['sh']:.2f}" for m in modes for x in [st2(acct(bars,r,start,end,mode=m))])
    print(f'{lab}：{n} 筆、勝率 {w:.0f}%、平均 {aR:+.2f}R、在場 {days/max(tot,1)*100:.0f}%｜{s}')
    return r
print('2018/8～2026/12（年化／最大回檔／Sharpe；atr＝目標槓桿 min(2.5, 15%÷停損)，fixed＝固定 2 倍）')
bh=[(S0,'enter','買進持有',S0)]
show('買進持有（對照）',bh)
show('A 外資 z（進 ≥+1.5、出 ≤−1.5）',EN_F+EX_F)
show('B A＋散戶 z ≤ −1.5 進場',EN_F+EX_F+EN_U)
show('C B＋VIX ≥ 30 進場',EN_F+EX_F+EN_U+EN_V30)
show('D B＋VIX ≥ 25 且站上 20 日線進場',EN_F+EX_F+EN_U+EN_V25X)
show('E 散戶 z（進 ≤−1.5、出 ≥+1.5）',EN_U+EX_U)
show('F 200 日線（站上進、跌破出）',EN_200+EX_200)
print('\n2011/7～2026/12（沒有外資 z）')
show('買進持有（對照）',[('2011-07-01','enter','',None)],'2011-07-01')
show('E 散戶 z',EN_U+EX_U,'2011-07-01')
show('E2 散戶 z 進、只靠停損出',EN_U,'2011-07-01')
show('E3 散戶 z＋VIX≥30',EN_U+EX_U+EN_V30,'2011-07-01')
show('F 200 日線',EN_200+EX_200,'2011-07-01')
print('\n1990～2026（只有那斯達克自己的訊號）')
show('買進持有（對照）',[('1990-01-02','enter','',None)],'1990-01-02')
show('F 200 日線',EN_200+EX_200,'1990-01-02')
show('G VIX ≥ 30 進、只靠停損出',EN_V30,'1990-01-02')
show('H VIX ≥ 25 站上 20 日線進、只靠停損出',EN_V25X,'1990-01-02')
