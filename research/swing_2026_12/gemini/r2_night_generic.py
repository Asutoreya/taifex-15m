import csv, numpy as np
day={};nite={}
for r in csv.DictReader(open('/tmp/fmx/fm_tx_daily.csv')):
    if not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
    x=(int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close']))
    (day if r['trading_session']=='position' else nite).setdefault(r['date'],[]).append(x)
DS=sorted(day); near={d:max(day[d])[1] for d in DS}
ev={s:[] for s in (.02,.03,.04,.06)}; evs={s:[] for s in (.02,.03,.04,.06)}
for i in range(1,len(DS)):
    d=DS[i]; p=DS[i-1]; c=near[d]
    n=[x for x in nite.get(d,[]) if x[1]==c]; pc=[x for x in day[p] if x[1]==c]; dd=[x for x in day[d] if x[1]==c]
    if not n or not pc or not dd: continue
    c0=pc[0][5]; no,nh,nl=n[0][2],n[0][3],n[0][4]; o,h,l=dd[0][2],dd[0][3],dd[0][4]
    for s in ev:
        st=c0*(1-s)
        if nl<=st: ev[s].append((d,min(st,no),o,l,st))
        st2=c0*(1+s)
        if nh>=st2: evs[s].append((d,max(st2,no),o,h,st2))
for lab,E_,sg in (('多單',ev,1),('空單',evs,-1)):
    for s,xs in E_.items():
        if not xs: continue
        diff=np.array([(o-tr)/tr*sg*100 for d,tr,o,l,st in xs])   # 正＝日盤開盤比夜盤觸價好
        rec=sum(1 for d,tr,o,l,st in xs if (l>st if sg>0 else l<st))
        w=sorted(xs,key=lambda x:(x[2]-x[1])/x[1]*sg)[:3]
        print(f"{lab} 停損在前一天收盤 {'-' if sg>0 else '+'}{s:.0%}：夜盤碰到 {len(xs)} 次；日盤開盤比夜盤觸價 差的 {np.sum(diff<0)} 次（平均 {diff[diff<0].mean() if (diff<0).any() else 0:+.2f}%，最差 {diff.min():+.2f}%）、好的 {np.sum(diff>0)} 次（平均 {diff[diff>0].mean() if (diff>0).any() else 0:+.2f}%）；日盤完全沒碰到停損 {rec} 次｜最差：{'，'.join(f'{d} {(o-tr)/tr*sg*100:+.1f}%' for d,tr,o,l,st in w)}")
