"""那斯達克規則研究的共用資料：IXIC 日K（代替 NDX／UNF）、外資 z、美國散戶 z、VIX、台指規則。"""
import sys, csv, bisect, numpy as np
sys.path.insert(0,'/home/claude/work/st')
import os; _c=os.getcwd(); os.chdir('/home/claude/work/st')
from live_backtest import *
import live_backtest as LB, signals as SG, swing
os.chdir(_c)
W='/home/claude/work/w/'
def yh(p,start='1985-01-01'):
    out=[]
    for r in csv.DictReader(open(W+p)):
        if r['date']<start or not r['open'] or float(r['close'])<=0: continue
        out.append({'d':r['date'],'o':float(r['open']),'h':float(r['high']),'l':float(r['low']),'c':float(r['close'])})
    return out
NQ=swing.add_atr(yh('yahoo_us/y_us_ixic.csv'))
for n in (20,50,100,200):
    c=[b['c'] for b in NQ]
    for i,b in enumerate(NQ): b[f'ma{n}']=sum(c[i-n+1:i+1])/n if i>=n-1 else None
DN=[b['d'] for b in NQ]
VIX={}
for r in csv.DictReader(open(W+'cboe/cboe_VIX.csv')):
    k=[x for x in r if x.lower() in ('close','vix close')]
    d=r.get('DATE') or r.get('date')
    try:
        if '/' in d: m,dd,y=d.split('/'); d=f'{y}-{int(m):02d}-{int(dd):02d}'
        VIX[d]=float(r[k[0]])
    except Exception: pass
ZT=LB.ZT; ZU=LB.ZU
def nq_index(d): return bisect.bisect_right(DN,d)
def stats(e,D=None):
    e=np.asarray(e); r=np.diff(np.log(e)); yrs=len(e)/252
    dd=(e/np.maximum.accumulate(e)-1).min()
    return dict(cagr=(e[-1]**(1/yrs)-1)*100,dd=dd*100,sh=r.mean()/r.std()*np.sqrt(252) if r.std() else 0)

def run(bars, items, start, add=False, sizes=None):
    D=[b['d'] for b in bars]
    return SG.simulate(bars, SG.map_events(D, items, 'after'), +1, start=start, sizes=sizes, add=add)

def acct(bars, res, start, end='9999', mode='atr', cost=0.0005, fixed=2.0, cap=2.5):
    """理想部位（不取整數）的每日淨值。mode='atr'：L=min(cap, 15%÷(2ATR÷價))×size；'fixed'：固定 fixed 倍（像正2 ETF）。"""
    pos, trades = res[0], res[1]
    tl = trades + ([dict(pos, exitDate=None, exit=None, why='')] if pos else [])
    ent = {t['entryDate']: t for t in tl}
    E=1.0; u=0.0; cur=None; out=[]
    for i in range(1,len(bars)):
        b=bars[i]; d=b['d']
        if d<start or d>end: continue
        pc=bars[i-1]['c']
        if cur: E+=u*(b['o']-pc)
        if cur and cur.get('exitDate')==d and '停損' not in cur.get('why',''):
            E-=abs(u)*b['o']*cost; cur=None; u=0.0
        if not cur and d in ent:
            cur=ent[d]
            L=min(cap,swing.lev_cap(b['o'],bars[i-1]['atr'],2.5,0.15)*cur.get('size',1.0)) if mode=='atr' else fixed*cur.get('size',1.0)
            u=E*L/b['o']; E-=abs(u)*b['o']*cost
        if cur and cur.get('exitDate')==d:
            E+=u*(cur['exit']-b['o']); E-=abs(u)*cur['exit']*cost; cur=None; u=0.0
        if cur: E+=u*(b['c']-b['o'])
        out.append((d,E))
    return out

def st2(v):
    e=np.array([x[1] for x in v]); r=np.diff(np.log(e)); yrs=len(e)/252
    dd=e/np.maximum.accumulate(e)-1
    return dict(cagr=(e[-1]**(1/yrs)-1)*100, dd=dd.min()*100, sh=(r.mean()/r.std()*np.sqrt(252)) if r.std() else 0, fin=e[-1])
def expo(v_items, bars_in):
    return None
