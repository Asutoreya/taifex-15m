"""VIX 加大和美股濾網的先後：A 標普不進場 > VIX 加大 > 費半減半；B 費半減半後再 ×1.5；C VIX 連標普不進場都蓋過。"""
import sys; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import live_backtest as LB, csv, bisect
print('=====')
V={}
for r in csv.DictReader(open('/home/claude/work/w/cboe/cboe_VIX.csv')):
    m,d,y=r['DATE'].split('/'); V[f'{y}-{m}-{d}']=float(r['CLOSE'])
VD=sorted(V)
def vix(d):
    i=bisect.bisect_left(VD,d)-1; return V[VD[i]] if i>=0 else None
M_=10*36915/10700
def mk(prio,th=25.,k=1.5):
    def f(d):
        b=dict(LB.filt(d)); v=vix(d); hi=v is not None and v>=th
        b['vix']=v
        if prio=='base' or not hi: return b
        if prio=='A' and b['skip']: return b
        if prio=='B':
            if b['skip']: return b
            b['size']=(0.5 if b['half'] else 1.)*k; b['boost']=True; return b
        b.update(skip=False,half=False,size=k,boost=True); return b
    return f
for lab,p in (('現在','base'),('A 標普不進場＞VIX 加大＞費半減半','A'),('B 費半減半後再 ×1.5','B'),('C VIX 連標普不進場都蓋過','C')):
    R_,tx,sx=rules(end='2026-12-17',f=mk(p))
    v4=account(R_,tx,mult=M_); v8=account(R_,tx,mult=M_,cap=8e4); a=st(v4); b=st(v8)
    t=R_['txL'][1]; n=sum(1 for q in t if q['size']>1)
    print(f"{lab:30s} 40萬 {a['fin']:6.0f}萬 年化 {a['cagr']:5.1f}% Sh {a['sh']:.2f} 回檔 {a['dd']:5.1f}%｜8萬 {b['fin']/5:5.0f}萬 {b['cagr']:5.1f}% {b['dd']:5.1f}%｜加大 {n} 筆、不進場 {len(R_['skipped'])} 次")
    if p=='C':
        R0,_,_=rules(end='2026-12-17')
        sk={s['date'] for s in R0['skipped']}
        for q in t:
            if q['signalDate'] in sk: print('   原本不進場、VIX 高改進場：',q['entryDate'],'VIX',vix(q['signalDate']),q['pct'],'% wR',q['wR'])
