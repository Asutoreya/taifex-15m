"""第二輪 1、3：放空 2 天強加 +10% 跳空；1998～2026 最差 1～3 天與 40 萬實際口數的保證金。"""
import sys, csv, collections, numpy as np; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import live_backtest as LB
print('=====')
M=10*36915/10700
Q,t2,_=rules(end=END); v=account(Q,t2,mult=M)
D=[x[0] for x in v]; e=np.array([x[1] for x in v]); pk=np.maximum.accumulate(e); ix={d:i for i,d in enumerate(D)}; TXI={b['d']:b for b in t2}
print('主參數 40 萬：年化 %.1f%%'%st(v)['cagr'])
# ---- 1. 放空 2 天：每一次的實際口數槓桿、當時帳戶回檔，強加 +10% 往上跳空
rows=[]
for r in Q['runs']:
    d=r['entryDate']
    if d not in ix: continue
    i=ix[d]; sq=-v[i][4]; eq=e[i]*4e5; o=TXI[d]['o']
    lev=sq*M*o/eq if sq else 1.0   # 0 口＝反一全額
    ddnow=e[i-1]/pk[i-1]-1
    after=(1+ddnow)*(1-lev*.10)-1
    # 實際兩晚中最大往上跳空
    j=[k for k in range(i+1,min(i+3,len(t2))) if k<len(t2)]
    rows.append((d,sq,lev,ddnow*100,after*100))
L=np.array([x[2] for x in rows]); A=np.array([x[4] for x in rows]); N_=np.array([x[3] for x in rows])
print(f'放空 2 天 {len(rows)} 次：實際槓桿 中位 {np.median(L):.2f} 倍、最高 {L.max():.2f} 倍（0 口改反一 {sum(1 for x in rows if x[1]==0)} 次）')
print(f'   進場時帳戶已回檔 中位 {np.median(N_):.1f}%、最差 {N_.min():.1f}%；若當晚 +10% 往上跳空，帳戶從高點算 中位 {np.median(A):.1f}%、最差 {A.min():.1f}%（回測最大回檔 {(e/pk-1).min()*100:.1f}%）')
for x in sorted(rows,key=lambda x:x[4])[:5]: print('   ',x[0],f'{x[1]:.0f} 口 {x[2]:.2f} 倍 當時回檔 {x[3]:.1f}% → 強加後 {x[4]:.1f}%')
# 歷史上每次放空期間實際遇到的最大往上跳空與兩天最大漲幅
g=[]
for r in Q['runs']:
    if not r['exitDate'] or r['entryDate'] not in ix: continue
    i=ix[r['entryDate']]; k=ix.get(r['exitDate'],i)
    for j in range(i+1,k+1): g.append((t2[j]['o']/t2[j-1]['c']-1)*100)
print(f'   45 次實際遇到的隔夜跳空：最大往上 {max(g):+.1f}%')

# ---- 3. 1998～2026 近月同一契約的 1～3 天最大跌、漲（含跳空、含盤中極值）
by=collections.defaultdict(dict); dates=set()
for r in csv.DictReader(open('/tmp/fmx/fm_tx_daily.csv')):
    if r['trading_session']!='position' or 'W' in r['contract_date'] or '/' in r['contract_date']: continue
    if float(r['volume'] or 0)<=0 or float(r['close'] or 0)<=0: continue
    by[r['date']][r['contract_date']]=(float(r['open']),float(r['max']),float(r['min']),float(r['close']))
DS=sorted(by)
near={d:min(by[d]) for d in DS}
def lim(d): return .07 if d<'2015-06-01' else .10
res={1:[],2:[],3:[]}
for i in range(3,len(DS)):
    d=DS[i]; c=near[d]
    for k in (1,2,3):
        p=DS[i-k]; 
        if c not in by[p]: continue
        c0=by[p][c][3]; win=[by[DS[j]][c] for j in range(i-k+1,i+1) if c in by[DS[j]]]
        if len(win)<k: continue
        lo=min(w[2] for w in win); hi=max(w[1] for w in win); cl=win[-1][3]
        locked=sum(1 for j,w in enumerate(win) if w[1]==w[2])
        res[k].append((d,(cl/c0-1)*100,(lo/c0-1)*100,(hi/c0-1)*100,locked,p))
for k in (1,2,3):
    a=sorted(res[k],key=lambda x:x[2])
    seen=[];out=[]
    for x in a:
        if any(abs(DS.index(x[0])-DS.index(s))<=k for s in seen): continue
        seen.append(x[0]); out.append(x)
        if len(out)==6: break
    print(f'\n連續 {k} 天最大跌（前一天收盤→期間最低／收盤）：')
    for x in out: print(f'   {x[5]} 收盤 → {x[0]}：最低 {x[2]:+.1f}%、收盤 {x[1]:+.1f}%'+(f'（{x[4]} 天鎖死）' if x[4] else ''))
    a=sorted(res[k],key=lambda x:-x[3]); seen=[];out=[]
    for x in a:
        if any(abs(DS.index(x[0])-DS.index(s))<=k for s in seen): continue
        seen.append(x[0]); out.append(x)
        if len(out)==4: break
    print(f'連續 {k} 天最大漲（前一天收盤→期間最高／收盤）：'+'；'.join(f'{x[5]}→{x[0]} 最高 {x[3]:+.1f}% 收盤 {x[1]:+.1f}%' for x in out))
import pickle; pickle.dump(res,open('/tmp/mv.pkl','wb'))
# 回測期間實際部位的最大槓桿
lv=[(D[i],(v[i][2]*M*TXI[D[i]]['c']+2*v[i][3]*4e5*0+0)/(e[i]*4e5)) for i in range(len(v))]
