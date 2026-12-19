import os, sys
"""Gemini 檢驗 3：2008 級熊市。外資資料只有 2018 起 → 用 2018～2026 外資 z 的區塊重抽產生「沒有預測力的假訊號」，
套上全部規則機制（停損、移動停損、美股濾網、VIX 加大、補倉、補口數、放空 2 天、0050），跑 1998～2026 的台指期。"""
import sys, csv, copy; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_backtest import *
import live_backtest as LB, signals as SG, usmkt
print('=====')
day={}
for r in csv.DictReader(open(W+'fm_txd/fm_tx_daily.csv')):
    if r['trading_session']!='position' or not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
    day.setdefault(r['date'],[]).append((int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close'])))
ds=sorted(day); near={d:max(day[d])[1] for d in ds}
bars=[]; k=1.
for i,d in enumerate(ds):
    x=[y for y in day[d] if y[1]==near[d]][0]; bars.append({'d':d,'o':x[2],'h':x[3],'l':x[4],'c':x[5],'k':near[d]})
# 換月往回比例調整：換月那天，用新契約前一天收盤 ÷ 舊契約前一天收盤
for i in range(len(bars)-1,0,-1):
    if bars[i]['k']!=bars[i-1]['k']:
        prev=[y for y in day[ds[i-1]] if y[1]==bars[i]['k']]
        if prev:
            f=prev[0][5]/bars[i-1]['c']
            for b in bars[:i]:
                for c in 'ohlc': b[c]*=f
TXS=SG.add_ma(swing.add_atr(bars))
# 美股
SOXA={}
for r in csv.DictReader(open(W+'yahoo_us/y_us_sox.csv')):
    SOXA[r['date']]=[float(r['open']),float(r['high']),float(r['low']),float(r['close'])]
SOXA.update(SOX)
TI={b['d']:b for b in TXS}
def mkf(boost=True,use=True):
    cache={}
    def f(d):
        if not use: return {'skip':False,'half':False,'size':1.,'text':''}
        if d not in cache:
            b=TI.get(d); cache[d]=usmkt.risk_filter(SPX,SOXA,d,VIX if boost else None,bool(b and b['ma'] and b['c']>b['ma']))
        return cache[d]
    return f
# 0050 用台指代替（2009 前沒有 0050 資料）
LB.e0={b['d']:[b['o'],b['h'],b['l'],b['c']] for b in TXS}
LB.ES=SG.etf_state([{'d':b['d'],'c':b['c'],'a':b['c']} for b in TXS])
LB.E2={}
zs=[ZT[d] for d in sorted(ZT)]; n=len(TXS)
def fake(seed,blk=40):
    rng=np.random.default_rng(seed); out=[]
    while len(out)<n:
        s=rng.integers(0,len(zs)-blk); out+=zs[s:s+blk]
    return {b['d']:out[i] for i,b in enumerate(TXS)}
WIN=[('網路泡沫 2000/3～2001/9','2000-03-01','2001-09-30'),('金融海嘯 2007/10～2009/2','2007-10-01','2009-02-28'),('歐債 2011/5～2011/12','2011-05-01','2011-12-31'),
     ('2015/4～2016/1','2015-04-01','2016-01-31'),('2018/10～12','2018-10-01','2018-12-31'),('疫情 2020/1～3','2020-01-01','2020-03-31'),('2022 空頭','2022-01-01','2022-10-31')]
def wdd(v,a,b):
    e=np.array([x[1] for x in v if a<=x[0]<=b]);
    return (e/np.maximum.accumulate(e)-1).min()*100 if len(e) else 0
START='2000-01-04'
def run(seed,boost,use):
    SG.LIVE_START=START; zt=fake(seed)
    R_=SG.run_rules(TXS,LB.SX,zt,{},{},mkf(boost,use)); v=account(R_,TXS,cap=4e6,mult=10.,start=START)
    e=np.array([x[1] for x in v]); yrs=len(e)/252
    return dict(cagr=(e[-1]**(1/yrs)-1)*100,dd=(e/np.maximum.accumulate(e)-1).min()*100,w=[wdd(v,a,b) for _,a,b in WIN],n=len(R_['txL'][1]))
# 參考：台指買了不動、2.5 倍不動
e=np.array([b['c'] for b in TXS if b['d']>=START]); dd_=lambda e:(e/np.maximum.accumulate(e)-1).min()*100
def wbh(L):
    r=np.r_[0,np.diff(e)/e[:-1]]*L; q=np.cumprod(1+np.maximum(r,-.99)); D=[b['d'] for b in TXS if b['d']>=START]
    return dd_(q),[ (lambda x:(x/np.maximum.accumulate(x)-1).min()*100)(q[[a<=d<=b for d in D]]) for _,a,b in WIN]
for L in (1,2.5):
    a,w=wbh(L); print(f'台指買了不動 {L} 倍：最大回檔 {a:.1f}%｜'+'、'.join(f'{x:.0f}%' for x in w))
N=60
for lab,boost,use in (('現在的規則（濾網＋VIX 加大＋季線）',True,True),('不加大',False,True),('沒有美股濾網',False,False)):
    res=[run(s,boost,use) for s in range(N)]
    dd=np.array([r['dd'] for r in res]); W=np.array([r['w'] for r in res])
    print(f'\n{lab}：假訊號 {N} 組，每組約 {np.mean([r["n"] for r in res]):.0f} 筆多單（1998/7 起）')
    print(f'   全期最大回檔 中位 {np.median(dd):.1f}%、最差 10% {np.percentile(dd,10):.1f}%、最差 {dd.min():.1f}%｜年化中位 {np.median([r["cagr"] for r in res]):.1f}%')
    for j,(nm,_,_) in enumerate(WIN):
        print(f'   {nm}：回檔中位 {np.median(W[:,j]):.1f}%、最差 10% {np.percentile(W[:,j],10):.1f}%、最差 {W[:,j].min():.1f}%')
