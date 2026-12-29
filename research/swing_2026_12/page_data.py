from live_us import *
from zvar import zc
import foreign, opt_foreign, itertools
M=10*36915/10700
R_,tx,sx=rules(end=END); A=account(R_,tx,mult=M); old=account(rules(end=END,D1=None,cut8=False,boost=False)[0],tx,mult=M,etf2=False,volw=False,add=False); wr=account(R_,tx,mult=M,retail=True)
sa=line('新規則',A); so=line('舊規則',old); sw_=line('含散戶空',wr)
def weekly(v):
    out=[];
    for i,x in enumerate(v):
        if i==len(v)-1 or datetime.date.fromisoformat(v[i+1][0]).isocalendar()[1]!=datetime.date.fromisoformat(x[0]).isocalendar()[1]: out.append([x[0],round(x[1],3)])
    return out
import datetime
d0=[x[0] for x in A]; hold=lambda src: [(d,src[d][3]/src['2018-08-08'][3]) for d in d0 if d in src]
h50=hold(e0); h2=hold(E2); s50=line('0050 不動',h50); s2=line('正2 不動',h2)
yr={}
for nm,v in(('new',A),('old',old),('h50',h50)):
    m={}; 
    for d,x in [(x[0],x[1]) for x in v]: m[d[:4]]=x
    p=1.; yr[nm]={}
    for y in sorted(m): yr[nm][y]=round((m[y]/p-1)*100,1); p=m[y]
print(yr)
# 81 組鄰近參數
fr=foreign.load(data.R+'data/foreign.csv'); orr=opt_foreign.load(data.R+'data/opt_foreign.csv'); nb=[]
for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
    f=lambda z:{d:(1.5*np.sign(v)*(1 if v>0 else 1) if False else v) for d,v in z.items()}
    # 門檻不同：把 z 依門檻縮放到 ±1.5
    sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
    Q,t2,_=rules(end=END,ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); nb.append(st(account(Q,t2,mult=M)))
nm=lambda k:np.round(np.percentile([x[k] for x in nb],[5,25,50,75,95]),2); print('鄰居 年化',nm('cagr'),'Sharpe',nm('sh'),'回檔',nm('dd'))
def tr_row(x,held=False):
    a=[q for q in x.get('adds',[])]; return [x['entryDate'],('期貨' if '外資期貨' in x['entryWhy'] else '選擇權')+('（半倉）' if x['size']<1 else '（VIX 加大）' if x['size']>1 else ''),x['exitDate'],x['pct'],x['wR'],x['why'][:4] if '停損' in x['why'] else '外資轉空',[q['kind'] for q in a]]
t=R_['txL'][1]; rows=[tr_row(x) for x in t[-12:]]
pr=[['放空',p['entryDate'],p['exitDate'],round((p['entry']-p['exit'])/p['entry']*100,2),p['why']] for p in R_['runs'] if p['exitDate']][-12:]
p=R_['txL'][0]; print('持有中',p and (p['entryDate'],p['entry'],p['stop'],p['size'],swing.eff_lev(p),swing.target_lev(p)))
gp=[x['gapA'] for x in t]; print('跳空',len(gp),np.mean(gp).round(3),np.std(gp,ddof=1).round(3))
R0,tx0,sx0=rules(end='2026-12-10'); us_=us(R0,sx0,tx0,volw=True); su=line('美國帳戶',us_); usd=[(d,USD[d][1]*FX[FK[bisect.bisect_right(FK,d)-1]][1]/USD['2018-08-08'][1]/FX[FK[bisect.bisect_right(FK,'2018-08-08')-1]][1]) for d in [b['d'] for b in sx0] if d>='2018-08-09' and d in USD]; sud=line('USD 不動（台幣）',usd)
# 頁面上的其他數字（2026/12/19 起由這裡算，build.py 填進頁面）
import usmkt, live_backtest as LB
def flags(vix,u200=False,D1=None,cut8=False,boost=False):
    usmkt.VIX_BOOST=25. if vix else 999.; LB.USE200=u200; LB._f.clear(); return rules(end=END,D1=D1,cut8=cut8,boost=boost)[0]
swing.MAX_LEV=99.; R1=flags(False); RV=flags(True); RA=flags(True,True)
swing.MAX_LEV=3.; RC=flags(True,True)   # 2026/12/20 起多單總槓桿上限 3 倍
RD=flags(True,True,LB.DAY1)             # 2026/12/23 起放空第 1 天外資大量回補就只放空 1 天
RE=flags(True,True,LB.DAY1,True)        # 2026/12/25 起規則帳戶離高點 15% 以上，下一筆只用 0.8 倍
RF=flags(True,True,LB.DAY1,True,True)   # 2026/12/30 起連買加大：抱多單時外資期貨 z 5 天加總 ≥ 7.5 → ×1.5
assert [r['exitDate'] for r in RF['runs']]==[r['exitDate'] for r in R_['runs']] and RF['txL']==R_['txL'] and RF['v8']['spans']==R_['v8']['spans']
steps=[]
for lab,RR,kw in (('舊規則（半倉補滿已含）',R1,dict(etf2=False,volw=False,add=False,post_k=1.)),('＋零頭用正2 補滿',R1,dict(volw=False,add=False,post_k=1.)),('＋0050 看波動買',R1,dict(add=False,post_k=1.)),('＋賺錢後補口數',R1,dict(post_k=1.)),('＋VIX 25 以上、台指在季線上加大 1.5 倍',RV,dict(post_k=1.)),('＋台指在 200 日線下最多半倉',RA,dict(post_k=1.)),('＋放空口數 ×1.25',RA,{}),('＋多單總槓桿上限 3 倍',RC,{}),('＋外資大量回補就只放空 1 天',RD,{}),('＋離高點 15% 以上只用 0.8 倍',RE,{}),('＋外資連買時加大 1.5 倍（現在）',RF,{})):
    x=st(account(RR,tx,mult=M,**kw)); steps.append([lab,round(x['fin']),round(x['cagr'],1),round(x['dd'],1),round(x['sh'],2)])
print(steps)
wr_=sorted([x['wR'] for x in t],reverse=True); bo=[x for x in t if x['size']>1]
done_=[p for p in R_['runs'] if p['exitDate']]; runs=[(p['entry']-p['exit'])/p['entry']*100 for p in done_]; p0=R_['txL'][0]
zd={}
for l in (4,5,6,7):
    Q,t2,_=rules(end=END,ZT=zc(fr,l,60),ZO=zc(orr,l,60)); zd[l]=round(st(account(Q,t2,mult=M))['cagr'])
meta=dict(n=len(t),win=round(np.mean([x['R']>0 for x in t])*100),avgR=f"{np.mean([x['wR'] for x in t]):.2f}",top5=round(sum(wr_[:5])/sum(wr_)*100),
          boostN=len(bo),boostWin=sum(x['pct']>0 for x in bo),postN=len(runs),postWin=round(np.mean(np.array(runs)>0)*100),postAvg=round(np.mean(runs),2),postWorst=round(min(runs),1),post1N=sum(p['why']==signals.WHY1 for p in done_),zdays=zd,
          bstN=sum(q['kind']=='boost' for x in t for q in x.get('adds',[])),cutN=sum(bool(t_.get('cut')) for t_ in t)+sum(signals.cut_at(R_['v8'],r_['entryDate']) for r_ in R_['runs']),spans=R_['v8']['spans'],
          held=p0 and [p0['entryDate'],p0['entry'],p0['size']],
          days=int(np.median([(datetime.date.fromisoformat(x['exitDate'])-datetime.date.fromisoformat(x['entryDate'])).days for x in t])),
          tdays=int(np.median([sum(x['entryDate']<=b['d']<x['exitDate'] for b in tx) for x in t])))
print(meta)
json.dump(dict(steps=steps,meta=meta,asof=A[-1][0],eq=weekly(A),old=weekly(old),h50=weekly(h50),s=sa,so=so,sr=sw_,s50=s50,s2=s2,yr=yr,nb={k:list(map(float,nm(k))) for k in('cagr','sh','dd')},trades=rows,posts=pr,us=dict(s=su,hold=sud,eq=weekly(us_),n=len(R0['soxL'][1]),rows=[[x['entryDate'],'外資' if '外資' in x['entryWhy'] else '美國散戶',x['exitDate'],x['pct'],x['R']] for x in R0['soxL'][1][-8:]])),open('page_data.json','w'),ensure_ascii=False)
for r in rows: print(r)
print(pr)
