"""獨立核對：只用 tw-kline-data 的原始 1 分K（日K、ATR20 也自己做），純 Python 一筆一筆走，和 base9 的引擎比 2020/7 以後的每一筆。"""
from base9 import *
K=pd.read_csv(os.environ['KLINE']+'/data/shioaji/TXFR1/TXFR1_1m.csv.gz'); K['t']=K.datetime.str[11:16]; K['d']=K.datetime.str[:10]
day={d:g for d,g in K[(K.t>='08:46')&(K.t<='13:45')].groupby('d')}; n5=K[K.t<='05:00'].groupby('d').close.last()   # 夜盤 05:00 那根屬於當天凌晨
tr={}; pc=None; q=[]
for d_ in sorted(day):
    g=day[d_]; h,l,c=g.high.max(),g.low.min(),g.close.iloc[-1]; tr[d_]=np.mean(q[-20:]) if len(q)>=20 else np.nan; q.append(h-l if pc is None else max(h-l,abs(h-pc),abs(l-pc))); pc=c
def sim(d,s,a):
    g=day[d]; g=g[g.t<=('13:29' if sett[DATES.index(d) if isinstance(DATES,list) else list(DATES).index(d)] else '13:44')]; h=g[g.t>'10:00']; e=h.open.iloc[0]
    for o,hi,lo,c in zip(h.open,h.high,h.low,h.close):
        st,tg=e-s*.75*a,e+s*1.5*a
        if (lo<=st if s>0 else hi>=st): x=min(o,st) if s>0 else max(o,st); break
        if (hi>=tg if s>0 else lo<=tg): x=max(o,tg) if s>0 else min(o,tg); break
    else: x=c
    return (s*(x-e)-e*COST)/a if COST<.01 else np.nan
P10=px(600); b=at(ALL,1,600); HI=np.array([H[D0[i]:b[i]+1].max() if ok[i] else np.nan for i in ALL]); LO=np.array([L[D0[i]:b[i]+1].min() if ok[i] else np.nan for i in ALL]); fl=abs((P845-REF)/A)<=.2
T1=np.where(fl&((HI-P845)/A>.1)&((P10-P845)/A<-.1),-1,0)+np.where(fl&((P845-LO)/A>.1)&((P10-P845)/A>.1),1,0)
def raw(d):
    g=day[d].set_index('t'); a=tr.get(d,np.nan); p8=g.open.iloc[0]; p9=g.open.get('09:01',np.nan); p10=g.close.get('10:00',np.nan); ref=n5.get(d,np.nan); m=g[g.index<='10:00']; f=abs((p8-ref)/a)<=.2
    z=lambda o:(1 if o-ref>0 else -1) if abs((o-ref)/a)>.2 and (p10-o)*(o-ref)>0 else 0
    t=0
    if f and (m.high.max()-p8)/a>.1 and (p10-p8)/a<-.1: t-=1
    if f and (p8-m.low.min())/a>.1 and (p10-p8)/a>.1: t+=1
    return a,dict(A0=z(p8),F2=z(p9),F4=(1 if p10>p9 else -1) if abs((p10-p9)/a)>.2 else 0,T1=t)
ds=[i for i in ALL if ok[i] and DATES[i]>='2020-04-06' and DATES[i] in day and DATES[i] in tr and np.isfinite(n5.get(DATES[i],np.nan))]; out={k:[] for k in ('A0','F2','F4','T1')}
for i in ds:
    a,s=raw(DATES[i])
    if not np.isfinite(a): continue
    for k,v in s.items():
        if v: out[k].append((i,v,sim(DATES[i],v,a)))
mk=np.isin(ALL,ds)
for k,sd in (('A0',gapc(P845,REF,P10,.2)),('F2',gapc(P900,REF,P10,.2)),('F4',mom(P10,P900,.2)),('T1',T1)):
    d,s,x,R=go(sd,mask=mk); o=out[k]; A_={i:(v,y) for i,v,y in o}; B_=dict(zip(d,zip(s,x))); c=set(A_)&set(B_); print(k,'引擎',one(d,x),'｜獨立',one(None,np.array([y for _,_,y in o])),'｜共同 %d 方向相同 %d，每筆差中位 %.4f 最大 %.3f'%(len(c),sum(A_[i][0]==B_[i][0] for i in c),np.median([abs(A_[i][1]-B_[i][1]) for i in c]),max(abs(A_[i][1]-B_[i][1]) for i in c)))
    for i in c:
        if abs(A_[i][1]-B_[i][1])>.1: print('   差很多',DATES[i],'獨立',A_[i],'引擎',B_[i],'ATR',tr[DATES[i]],A[i])
    print('   只有一邊',[(DATES[i],'獨立' if i in A_ else '引擎') for i in sorted(set(A_)^set(B_))][:12])
