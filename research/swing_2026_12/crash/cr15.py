"""外資 z ≤ −1.5 出場：當天夜盤（15:00 開盤）就賣 vs 隔天 08:45 開盤賣。夜盤資料 FinMind after_market（2017/5 起）。
FinMind 的 after_market 日期＝這個夜盤屬於的交易日（前一個交易日 15:00 開到這天 05:00）。"""
import sys, csv, copy, bisect; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
print('=====')
day,night={},{}
for r in csv.DictReader(open(W+'fm_txd/fm_tx_daily.csv')):
    if not r['contract_date'].isdigit(): continue
    v=int(float(r['volume'] or 0)); x=(v,r['contract_date'],float(r['open'] or 0),float(r['close'] or 0))
    (day if r['trading_session']=='position' else night).setdefault(r['date'],[]).append(x)
def near(d):   # 當天日盤成交量最大的契約
    return max(day[d])[1] if d in day else None
def nopen(d):  # 屬於交易日 d 的夜盤（前一天 15:00）用同一個契約的開盤
    c=near(d)
    for v,k,o,cl in night.get(d,[]):
        if k==c and o: return o
    return None
D=[b['d'] for b in TX]; ix={d:i for i,d in enumerate(D)}
def study(dates,lab,sign=-1):
    a=[];b=[]
    for d in dates:
        i=ix.get(d)
        if i is None or i+1>=len(TX): continue
        n1=D[i+1]; N=nopen(n1); at=TX[i]['atr']
        if not N or not at or n1>'2026-12-14': continue
        C=TX[i]['c']; O=TX[i+1]['o']
        a.append((N-C)/at); b.append((O-N)/at)
    a=np.array(a); b=np.array(b)
    print(f"{lab}: {len(b)} 次｜收盤→夜盤開 平均 {a.mean():+.2f} ATR｜夜盤開→隔天 08:45 平均 {b.mean():+.2f} ATR（中位 {np.median(b):+.2f}，往下的比例 {np.mean(b<0):.0%}，標準誤 {b.std(ddof=1)/len(b)**.5:.2f}）")
    return b
R_,tx,_=rules(end='2026-12-18')
ex=[t for t in R_['txL'][1] if '轉空' in t['why'] or '≤' in t['why'] or t['why'].startswith('外資')]
sig=lambda t: D[ix[t['exitDate']]-1]
print('台指多單出場的理由：',{w:sum(1 for t in R_['txL'][1] if t['why']==w) for w in set(t['why'] for t in R_['txL'][1])})
zx=[sig(t) for t in R_['txL'][1] if t['why']!='碰到停損' and t['exitDate']>='2017-05-17']
b1=study(zx,'規則多單的外資轉空出場')
allx=sorted(d for d,z in ZT.items() if z<=-1.5 and d>='2017-05-16')
b2=study(allx,'所有外資 z ≤ −1.5 的日子')
first=[d for d in allx if ZT.get(D[ix[d]-1] if d in ix and ix[d]>0 else '',0)>-1.5]
b3=study(first,'外資 z 剛跌破 −1.5 那天')
ent=sorted(d for d,z in ZT.items() if z>=1.5 and d>='2017-05-16')
b4=study(ent,'（對照）外資 z ≥ +1.5 的日子')
# 帳戶：出場日的「開盤價」換成前一晚夜盤開盤（等於夜盤就賣、放空 2 天也夜盤就空；正2 照樣 09:00 賣）
M=10*36915/10700
txn=copy.deepcopy(tx); k=0
for t in R_['txL'][1]:
    if t['why']!='碰到停損' and t['exitDate']<='2026-12-14':
        N=nopen(t['exitDate'])
        if N: txn[ix[t['exitDate']]]['o']=N; k+=1
print('換掉的出場',k,'筆')
for cap in (4e5,8e4):
    a=st(account(R_,tx,mult=M,cap=cap)); b=st(account(R_,txn,mult=M,cap=cap))
    print(f"{cap/1e4:.0f} 萬：隔天開盤賣 {a['fin']*cap/4e5:6.0f}萬 年化 {a['cagr']:.1f}% 回檔 {a['dd']:.1f}%｜夜盤開盤就賣 {b['fin']*cap/4e5:6.0f}萬 年化 {b['cagr']:.1f}% 回檔 {b['dd']:.1f}%")
