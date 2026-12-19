"""第二輪 2：夜盤碰到停損、但日盤沒出（或出在別的價）的每一筆：夜盤觸價 vs 隔天開盤 vs 最後出場。"""
import sys, csv, inspect; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import live_backtest as LB, signals as SG
print('=====')
day={};nite={}
for r in csv.DictReader(open('/tmp/fmx/fm_tx_daily.csv')):
    if not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
    x=(int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close']))
    (day if r['trading_session']=='position' else nite).setdefault(r['date'],[]).append(x)
near={d:max(day[d])[1] for d in day}
NIGHT={}
for d in day:
    xs=[x for x in nite.get(d,[]) if x[1]==near[d]]
    if xs: NIGHT[d]=(xs[0][2],xs[0][4],xs[0][3])
print('夜盤資料', min(NIGHT), '起', len(NIGHT), '天')
EV=[]
src=inspect.getsource(SG.simulate); anc='        b = bars[j]\n'; assert anc in src
src=src.replace(anc,anc+'''        if pos and side > 0 and b["d"] in NIGHT_ and NIGHT_[b["d"]][1] <= pos["stop"]:
            EV_.append(dict(e=pos["entryDate"], d=b["d"], stop=pos["stop"], no=NIGHT_[b["d"]][0], nl=NIGHT_[b["d"]][1], o=b["o"], l=b["l"], entry=pos["entry"]))
''',1)
SG.NIGHT_=NIGHT; SG.EV_=EV; exec(src,SG.__dict__)
Q,t2,_=rules(end=END); T={t['entryDate']:t for t in Q['txL'][1]}
cur=Q['txL'][0]
rows=[]
for ev in EV:
    t=T.get(ev['e']); trig=min(ev['stop'],ev['no'])
    if ev['o']<=ev['stop']: out=f"開盤就出（{ev['o']:,.0f}）"; k='open'
    elif ev['l']<=ev['stop']: out=f"盤中碰停損出（{ev['stop']:,.0f}）"; k='intra'
    else: out='日盤沒碰到，續抱'; k='hold'
    fin=t['pct'] if t else None; nig=(trig/ev['entry']-1)*100
    rows.append((ev,trig,k,out,fin,nig,t))
print(f'台指多單：夜盤碰到停損 {len(rows)} 次（{len({r[0]["e"] for r in rows})} 筆單）')
for ev,trig,k,out,fin,nig,t in rows:
    print(f"  {ev['e']} 進 {ev['entry']:,.0f}｜{ev['d']} 夜盤：停損 {ev['stop']:,.0f}，夜盤開 {ev['no']:,.0f} 低 {ev['nl']:,.0f} → 夜盤停損會出在 {trig:,.0f}（{nig:+.1f}%）｜日盤開 {ev['o']:,.0f}（比夜盤觸價 {ev['o']-trig:+,.0f} 點）{out}｜只看日盤最後 {('%+.1f%%'%fin) if fin is not None else '持有中'}（{t['exitDate'] if t else ''} {t['why'][:6] if t else ''}）")
# 放空 2 天
print('\n放空 2 天：夜盤碰到停損')
TXD={b['d']:b for b in t2}; DS=[b['d'] for b in t2]
for r in Q['runs']:
    if not r.get('exitDate'): continue
    i=DS.index(r['entryDate']); k=DS.index(r['exitDate'])
    for j in range(i+1,k+1):
        d=DS[j]
        if d in NIGHT and NIGHT[d][2]>=r['stop']:
            b=TXD[d]; trig=max(r['stop'],NIGHT[d][0])
            print(f"  {r['entryDate']} 空 {r['entry']:,.0f} 停損 {r['stop']:,.0f}｜{d} 夜盤高 {NIGHT[d][2]:,.0f} → 夜盤停損出在 {trig:,.0f}（{(r['entry']-trig)/r['entry']*100:+.1f}%）｜日盤開 {b['o']:,.0f} 高 {b['h']:,.0f}｜只看日盤最後 {r['exit']:,.0f}（{(r['entry']-r['exit'])/r['entry']*100:+.1f}%，{r['why']}）")
