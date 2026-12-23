"""「行情差」要怎麼定義、油價有沒有用：共用部分（2026-12-24）。
每天的報酬算兩份：現在的倍數（r1）和打 8 折（r8）；切換＝每筆單用「訊號日收盤就知道的狀態」決定用哪一份，抱到出場不換。
真實訊號：new 2018/8～2026/12、old 2015/6～2018/8。假訊號：2000～2026，用真的台指、美股，外資 z 用 2018 後的 40 天區塊重抽（保留真實的多空順序）。"""
import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','health'))
from common import *
import copy
END='2026-12-23'
def setk(k): swing.lev_cap.__defaults__=(2.5*k,.15*k); swing.open_lev.__defaults__=(2.5*k,.15*k); swing.MAX_LEV=3.*k
def long_bars():
    """台指近月 1998/7 起，換月往回比例調整。"""
    day={}
    for r in csv.DictReader(open(W+'fm_txd/fm_tx_daily.csv')):
        if r['trading_session']!='position' or not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
        day.setdefault(r['date'],[]).append((int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close'])))
    ds=sorted(day); bars=[]
    for d in ds: x=max(day[d]); bars.append({'d':d,'o':x[2],'h':x[3],'l':x[4],'c':x[5],'k':x[1]})
    f=1.; out=[]
    for i in range(len(bars)-1,-1,-1):
        b=bars[i]; out.append({'d':b['d'],**{c:b[c]*f for c in 'ohlc'}})
        if i and bars[i-1]['k']!=b['k']:
            p=[y for y in day[ds[i-1]] if y[1]==b['k']]
            if p: f*=p[0][5]/bars[i-1]['c']
    return S.add_ma(S.add_ma(swing.add_atr(out[::-1])),200,'ma200')
TXS=long_bars(); T2=S.add_ma([dict(b) for b in TX],200,'ma200')
SOXA={}
for r in csv.DictReader(open(W+'yahoo_us/y_us_sox.csv')): SOXA[r['date']]=[float(r[k]) for k in('open','high','low','close')]
SOXA.update(SOX)
ESL=S.etf_state([{'d':b['d'],'c':b['c'],'a':b['c']} for b in TXS])      # 2009 以前沒有 0050，長期一律用台指代替
FL=HL.filters(T2,SPX,SOX,VIX)['all']; FLL=HL.filters(TXS,SPX,SOXA,VIX)['all']
def held(R_,tx,start):
    """每天 → 那天部位的訊號日（進場前一天）；沒有台指部位＝None。"""
    ds=[b['d'] for b in tx]; pv={ds[i]:ds[i-1] for i in range(1,len(ds))}; out={d:None for d in ds if d>=start}
    for t in R_['txL'][1]+([dict(R_['txL'][0],exitDate='9999')] if R_['txL'][0] else [])+[dict(r,exitDate=r['exitDate'] or '9999') for r in R_['runs']]:
        i=bisect.bisect_left(ds,t['entryDate']); s=pv[t['entryDate']]
        while i<len(ds) and ds[i]<=t['exitDate']:
            if ds[i]==t['exitDate'] and '停損' not in (t.get('why') or ''): break
            if ds[i] in out: out[ds[i]]=s
            i+=1
    return out
def two(tx,es,z,o,fl,D1,start,ks=(1.,.8)):
    r={}
    for k in ks: setk(k); R_=HL.run(tx,z,o,fl,D1,start); r[k]=HL.rets(HL.equity(tx,R_,es,start))
    setk(1.); h=held(R_,tx,start); ds=sorted(r[ks[0]]); tr=[(t['entryDate'],h.get(t['entryDate']),t['wR'],'L') for t in R_['txL'][1]]+[(t['entryDate'],h.get(t['entryDate']),t.get('R'),'S') for t in R_['runs']]; return dict(d=ds,h=[h[d] for d in ds],tr=tr,**{f'r{int(k*10)}':np.array([r[k][d] for d in ds]) for k in ks})
def real(seg,p=None):
    if seg=='new': z,o=(ZT,ZO) if p is None else zz(p); return two([b for b in T2 if b['d']<=END],ES,z,o,FL,DAY1,S0)
    z=ZTL if p is None else zz(p)[0]; return two([b for b in T2 if b['d']<=O1],ES,z,{},FL,DAYL,O0)
CAL=[d for d in sorted(ZT) if d>=S0]; FN=[b['d'] for b in TXS]
def fake(seed,start='2000-01-04',blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; return two(TXS,ESL,g(ZT),g(ZO),FLL,g(DAY1),start)
sh=lambda r:float(np.mean(r)/np.std(r,ddof=1)*252**.5)
cagr=lambda r:(float(np.prod(1+r))**(252/len(r))-1)*100
def mix(x,bad):
    """bad(訊號日)→True 用 8 折。"""
    return np.array([x['r8'][i] if s and bad(s) else x['r10'][i] for i,s in enumerate(x['h'])])
