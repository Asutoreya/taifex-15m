import os, sys
"""Gemini 檢驗 2：兩帳戶合併、跳空、夜盤停損、放空 2 天、停手機制。"""
import sys, csv, inspect, copy, pickle; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_us import *
import live_backtest as LB, signals as SG
print('=====')
M=10*36915/10700
R_,tx,sx=rules(end=END); A=account(R_,tx,mult=M)
# ---------- (a) 兩帳戶
R0,tx0,sx0=rules(end='2026-12-10'); U=us(R0,sx0,tx0,volw=True)
tw={d:e for d,e,*_ in A}; usd={d:e/U[0][1] for d,e in U}
ds=sorted(set(tw)|set(usd)); a=b=1.; comb=[]
for d in ds:
    a=tw.get(d,a); b=usd.get(d,b)
    if d<='2026-12-10': comb.append((d,a,b))
def stat(e):
    e=np.array(e); yrs=len(e)/252; dd=e/np.maximum.accumulate(e)-1; k=int(np.argmin(dd)); p=int(np.argmax(e[:k+1]))
    return (e[-1]**(1/yrs)-1)*100, dd[k]*100, p, k
D=[x[0] for x in comb]; ea=np.array([x[1] for x in comb]); eb=np.array([x[2] for x in comb])
wk=lambda e: e[::5][1:]/e[::5][:-1]-1
print('(a) 週報酬相關：台灣帳戶 vs 美國帳戶 %.2f'%np.corrcoef(wk(ea),wk(eb))[0,1])
for lab,w in (('台灣 100%',1.),('美國 100%',0.),('各半',.5),('台灣 8 萬＋美國 30 萬',8/38)):
    e=w*ea+(1-w)*eb; c,dd,p,k=stat(e)
    print(f'   {lab:16s} 年化 {c:5.1f}% 最大回檔 {dd:6.1f}%（{D[p]}→{D[k]}）')
# 兩邊同時回檔
dda=ea/np.maximum.accumulate(ea)-1; ddb=eb/np.maximum.accumulate(eb)-1
print('   台灣帳戶回檔超過 −15%% 的日子，美國帳戶平均回檔 %.1f%%；美國回檔超過 −30%% 時台灣平均 %.1f%%'%(ddb[dda<-.15].mean()*100 if (dda<-.15).any() else 0,dda[ddb<-.3].mean()*100))
# 美國帳戶的最大回檔期間
c,dd,p,k=stat(eb); print('   美國帳戶最大回檔 %.1f%% %s→%s，同期台灣 %+.1f%%'%(dd,D[p],D[k],(ea[k]/ea[p]-1)*100))
# ---------- (b) 跳空
day={};nite={}
for r in csv.DictReader(open(W+'fm_txd/fm_tx_daily.csv')):
    if not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
    x=(int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close']))
    (day if r['trading_session']=='position' else nite).setdefault(r['date'],[]).append(x)
dd_=sorted(day); near={d:max(day[d])[1] for d in dd_}; bar={d:[x for x in day[d] if x[1]==near[d]][0] for d in dd_}
gaps=[]
for i in range(1,len(dd_)):
    d0,d1=dd_[i-1],dd_[i]
    c0=[x for x in day[d0] if x[1]==near[d1]]   # 同一個契約的前一天收盤
    if not c0: continue
    gaps.append((d1,bar[d1][2]/c0[0][5]-1,bar[d1][4]/c0[0][5]-1))
g=np.array([x[1] for x in gaps]); lo=np.array([x[2] for x in gaps])
print('\n(b) 台指期 1998/7～2026/12 前一天日盤收盤 → 隔天開盤，共 %d 天'%len(g))
for t in (-.03,-.05,-.07,-.09):
    print(f'   跳空跌超過 {t*100:.0f}%：{np.sum(g<=t)} 次（約每 {len(g)/252/max(np.sum(g<=t),1):.1f} 年一次）')
print('   最差 8 次：',', '.join(f'{x[0]} {x[1]*100:.1f}%' for x in sorted(gaps,key=lambda x:x[1])[:8]))
print('   收盤 → 隔天日盤最低（停損擋不住的最大可能虧損上限）最差 5 次：',', '.join(f'{x[0]} {x[2]*100:.1f}%' for x in sorted(gaps,key=lambda x:x[2])[:5]))
VX={}
for r in csv.DictReader(open(W+'cboe/cboe_VIX.csv')):
    m,d_,y=r['DATE'].split('/'); VX[f'{y}-{m}-{d_}']=float(r['CLOSE'])
vk=sorted(VX)
def vix(d):
    i=bisect.bisect_left(vk,d)-1; return VX[vk[i]] if i>=0 else None
cs=np.array([bar[d][5] for d in dd_]); ma=np.r_[np.full(59,np.nan),np.convolve(cs,np.ones(60)/60,'valid')]; above={d:cs[i]>ma[i] for i,d in enumerate(dd_)}
hi=[x for x in gaps if (vix(x[0]) or 0)>=25 and above.get(dd_[dd_.index(x[0])-1])]
lo_=[x for x in gaps if (vix(x[0]) or 99)<20]
print(f'   VIX≥25 且在季線上（加大條件）的隔天：{len(hi)} 天，跳空跌超過 5% 有 {sum(x[1]<=-.05 for x in hi)} 次，最差 {min(x[1] for x in hi)*100:.1f}%；VIX<20 的日子跌超過 5% 有 {sum(x[1]<=-.05 for x in lo_)}/{len(lo_)} 次')
for L in (1.68,2.5,3.75):
    print(f'   槓桿 {L} 倍：最差一次跳空 {g.min()*L*100:.1f}%，跌 5% 跳空 {-5*L:.1f}%')
# ---------- (c) 夜盤碰停損
NIGHT={}
for d in dd_:
    xs=[x for x in nite.get(d,[]) if x[1]==near[d]]
    if xs: NIGHT[d]=(xs[0][2],xs[0][4],xs[0][3])   # 開、低、高
src=inspect.getsource(SG.simulate)
anc='        b = bars[j]\n'
assert anc in src
src=src.replace(anc,anc+'''        if pos and NIGHT and side > 0 and b["d"] in NIGHT:
            no, nl, nh = NIGHT[b["d"]]
            if nl <= pos["stop"]:
                trades.append(dict(close(pos, b["d"], min(pos["stop"], no), "碰到停損（夜盤）", side), night=True)); pos = None
''',1)
exec(src,SG.__dict__)
asrc=inspect.getsource(LB.account)
a1="x=cur['exit']; eq+=q*mult*(x-o)+e2*2*(x/o-1)"
assert a1 in asrc; asrc=asrc.replace(a1,"x=cur['exit']; eq+=q*mult*(x-o)+(0. if cur.get('night') else e2*2*(x/o-1))",1); exec(asrc,LB.__dict__)
for lab,nt in (('只看日盤（現在的回測）',{}),('夜盤也會碰停損',NIGHT)):
    SG.NIGHT=nt; LB._f.clear(); Q,t2,_=rules(end=END)
    ts=Q['txL'][1]; ns=[t for t in ts if t.get('night')]
    r4=st(LB.account(Q,t2,mult=M)); r8=st(LB.account(Q,t2,mult=M,cap=8e4))
    print(f"\n(c) {lab}：{len(ts)} 筆、停損 {sum('停損' in t['why'] for t in ts)} 筆（夜盤 {len(ns)}）｜40 萬 {r4['fin']:.0f} 萬 年化 {r4['cagr']:.1f}% 回檔 {r4['dd']:.1f}% Sh {r4['sh']:.2f}｜8 萬 年化 {r8['cagr']:.1f}%")
    if ns: print('   夜盤停損的單：',', '.join(f"{t['entryDate'][2:]}→{t['exitDate'][2:]} {t['pct']:+.1f}%" for t in ns))
SG.NIGHT={}; LB._f.clear()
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
asrc2=inspect.getsource(LB.account)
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
