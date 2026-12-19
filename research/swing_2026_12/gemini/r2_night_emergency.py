"""夜盤緊急停損（停損再多 k×ATR 才在夜盤出）vs 只看日盤：一般化比較（2017/5 起）。"""
import csv, numpy as np, sys
sys.path.insert(0,'/home/claude/work/st')
day={};nite={}
for r in csv.DictReader(open('/tmp/fmx/fm_tx_daily.csv')):
    if not r['contract_date'].isdigit() or not r['open'] or float(r['open'])==0: continue
    x=(int(float(r['volume'] or 0)),r['contract_date'],float(r['open']),float(r['max']),float(r['min']),float(r['close']))
    (day if r['trading_session']=='position' else nite).setdefault(r['date'],[]).append(x)
DS=sorted(day); near={d:max(day[d])[1] for d in DS}
# ATR20（近月日盤，簡化）
tr=[];atr={}
for i in range(1,len(DS)):
    a=[x for x in day[DS[i]] if x[1]==near[DS[i]]][0]; b=[x for x in day[DS[i-1]] if x[1]==near[DS[i-1]]][0]
    tr.append(max(a[3]-a[4],abs(a[3]-b[5]),abs(a[4]-b[5]))); 
    if len(tr)>=20: atr[DS[i]]=np.mean(tr[-20:])
for sg,lab in ((1,'多單'),(-1,'空單')):
  for s in (.03,.06):
    for k in (0.,.5,1.):
        diffs=[]; worst=[]
        for i in range(1,len(DS)):
            d=DS[i]; p=DS[i-1]; c=near[d]
            n=[x for x in nite.get(d,[]) if x[1]==c]; pc=[x for x in day[p] if x[1]==c]; dd=[x for x in day[d] if x[1]==c]
            if not n or not pc or not dd or p not in atr: continue
            c0=pc[0][5]; no,nh,nl=n[0][2],n[0][3],n[0][4]; o,h,l=dd[0][2],dd[0][3],dd[0][4]; A=atr[p]
            st=c0*(1-sg*s); em=st-sg*k*A
            nhit=(nl<=em) if sg>0 else (nh>=em)
            dhit=(min(o,l)<=st) if sg>0 else (max(o,h)>=st)
            if not nhit and not ((nl<=st) if sg>0 else (nh>=st)): continue
            # 只看日盤的出場價
            if sg>0: dx=o if o<=st else (st if l<=st else None)
            else: dx=o if o>=st else (st if h>=st else None)
            if nhit: hx=min(em,no) if sg>0 else max(em,no)
            else: hx=dx
            if dx is None and hx is None: diffs.append(0.); continue
            if dx is None: diffs.append(np.nan); worst.append((d,'夜盤出、日盤其實沒碰到')); continue
            diffs.append((hx-dx)/c0*100*sg)   # 正＝夜盤緊急停損比較好
            worst.append((d,(hx-dx)/c0*100*sg))
        a=np.array(diffs); nn=np.sum(np.isnan(a)); a=a[~np.isnan(a)]
        print(f"{lab} 停損 {s:.0%}、夜盤多 {k} ATR 才出：夜盤碰停損的日子 {len(diffs)}；比只看日盤好 {np.sum(a>0)} 次（合計 {a[a>0].sum():+.1f}%）、差 {np.sum(a<0)} 次（合計 {a[a<0].sum():+.1f}%）、夜盤出了但日盤沒碰到 {nn} 次｜最好：{'，'.join(f'{d} {v:+.1f}%' for d,v in sorted([w for w in worst if not isinstance(w[1],str)],key=lambda x:-x[1])[:3])}")
