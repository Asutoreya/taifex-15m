import os, sys
"""Gemini 檢驗 2：兩帳戶合併、跳空、夜盤停損、放空 2 天、停手機制。"""
import sys, csv, inspect, copy, pickle; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_us import *
import live_backtest as LB, signals as SG
print('=====')
M=10*36915/10700
R_,tx,sx=rules(end=END)
import inspect
ASRC=inspect.getsource(LB.account)
day={};nite={}
for r in csv.DictReader(open(W+'fm_txd/fm_tx_daily.csv')):
    if not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
    x=(int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close']))
    (day if r['trading_session']=='position' else nite).setdefault(r['date'],[]).append(x)
dd_=sorted(day); near={d:max(day[d])[1] for d in dd_}; bar={d:[x for x in day[d] if x[1]==near[d]][0] for d in dd_}
# ---------- (d) 放空 2 天
print('\n(d) 放空 2 天')
runs=[r for r in R_['runs'] if r['exitDate']]; ix={b['d']:i for i,b in enumerate(tx)}
mae=[]
for r in runs:
    i0=ix[r['entryDate']]; i1=ix[r['exitDate']]; hh=max(tx[k]['h'] for k in range(i0,i1+1)); a_=tx[i0-1]['atr']
    mae.append(((hh-r['entry'])/r['entry']*100,(hh-r['entry'])/a_))
m=np.array(mae); print('   45 次持有期間最不利（最高價離進場）：中位 %.1f%%（%.2f ATR），最差 %.1f%%（%.2f ATR）；停損在 +2 ATR'%(np.median(m[:,0]),np.median(m[:,1]),m[:,0].max(),m[:,1].max()))
two=[]
for i in range(1,len(dd_)-2):
    o=bar[dd_[i]][2]; hh=max(bar[dd_[i]][3],bar[dd_[i+1]][3]); two.append((dd_[i],hh/o-1))
t2_=sorted(two,key=lambda x:-x[1])[:5]; print('   1998 起任意兩天最大漲幅（開盤→兩天內最高）：',', '.join(f'{d} +{v*100:.1f}%' for d,v in t2_))
asrc2=ASRC
p1="if kind=='post': sq=np.floor(eq*swing.lev_cap(o,at)/(o*mult)+1e-9)"
assert p1 in asrc2
for k in (1.0,.6,.4):
    exec(asrc2.replace(p1,f"if kind=='post': sq=np.floor(eq*swing.lev_cap(o,at)*{k}/(o*mult)+1e-9)",1),LB.__dict__)
    r4=st(LB.account(R_,tx,mult=M)); print(f'   放空口數 ×{k}：40 萬 {r4["fin"]:.0f} 萬 年化 {r4["cagr"]:.1f}% 回檔 {r4["dd"]:.1f}% Sh {r4["sh"]:.2f}')
exec(asrc2,LB.__dict__)
r4=st(LB.account(R_,tx,mult=M,short=False)); print(f'   不放空：40 萬 {r4["fin"]:.0f} 萬 年化 {r4["cagr"]:.1f}% 回檔 {r4["dd"]:.1f}%')
# ---------- (e) 停手機制：81 組
print('\n(e) 停手機制（累積 R 從高點掉 >3R 減半、>4R 暫停；連虧 >5 筆減半）')
nb=pickle.load(open('/tmp/nb81.pkl','rb'))
def track(ts):
    c=pk=0.; k=0; ev=[]
    for t in ts:
        c+=t['wR']; pk=max(pk,c); k=k+1 if t['R']<0 else 0
        if pk-c>4: ev.append(('暫停',t['exitDate']))
        elif pk-c>3 or k>5: ev.append(('減半',t['exitDate']))
    return ev
cnt={'減半':0,'暫停':0}; first=[]
for key,(v,ts) in nb.items():
    ev=track(ts); kinds={e[0] for e in ev}
    for x in kinds: cnt[x]+=1
    if ev: first.append(ev[0][1][:7])
from collections import Counter
print('   81 組裡，8 年內觸發過減半 %d 組、暫停 %d 組；第一次觸發的月份：%s'%(cnt['減半'],cnt['暫停'],Counter(first).most_common(5)))
ts=R_['txL'][1]; c=pk=mx=0.
for t in ts: c+=t['wR']; pk=max(pk,c); mx=max(mx,pk-c)
print('   主參數最大累積回落 %.2fR（門檻 3R）'%mx)
