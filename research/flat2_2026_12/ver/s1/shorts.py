"""自己重寫 gap10／night 兩個短單（直接從 tx1m.npz 和 state.csv，不用別人的引擎），停損 0.75 和 0.5 ATR 兩版。輸出 shorts.pkl。"""
import numpy as np,csv,pickle,bisect,datetime as dt
S='/tmp/claude-0/s/639170154110/scratchpad/'
z=np.load(S+'w/tech/tx1m.npz',allow_pickle=True); dates=[str(x) for x in z['dates']]; N=len(dates)
day,ses,key=z['day'],z['ses'],z['key']; O,H,L,C=z['o'],z['h'],z['l'],z['c']; sett=set(int(i) for i in z['sett'])
order=np.lexsort((key,ses,day)); day,ses,key,O,H,L,C=(a[order] for a in (day,ses,key,O,H,L,C))
b0=np.searchsorted(day,np.arange(N)); b1=np.searchsorted(day,np.arange(N),side='right')
def seg(i,s):
    a,b=b0[i],b1[i]; m=np.flatnonzero(ses[a:b]==s); return (a+m[0],a+m[-1]+1) if len(m) else (0,0)
DAY=[seg(i,1) for i in range(N)]; NGT=[seg(i,0) for i in range(N)]
# 日K、ATR20（日盤）
do=np.array([O[a] if b>a else np.nan for a,b in DAY]); dh=np.array([H[a:b].max() if b>a else np.nan for a,b in DAY]); dl=np.array([L[a:b].min() if b>a else np.nan for a,b in DAY]); dc=np.array([C[b-1] if b>a else np.nan for a,b in DAY])
ok=np.isfinite(dc); idx=np.flatnonzero(ok); atr=np.full(N,np.nan); trs=[]
for k,i in enumerate(idx):
    if k==0: continue
    p=dc[idx[k-1]]; trs.append(max(dh[i]-dl[i],abs(dh[i]-p),abs(dl[i]-p)))
    if len(trs)>=20: atr[i]=np.mean(trs[-20:])
prevT={int(idx[k]):int(idx[k-1]) for k in range(1,len(idx))}
st={r['date']:r for r in csv.DictReader(open(S+'w/pack/state.csv'))}
def dst(d):
    x=dt.date.fromisoformat(d); f=lambda mo,n:(lambda a:a+dt.timedelta(days=(6-a.weekday())%7,weeks=n-1))(dt.date(x.year,mo,1)); return f(3,2)<=x<f(11,1)
def run(a,b,e,d,sl,tp):
    """a..b（索引）逐分鐘走；第一根就是進場那一分鐘。回傳 (出場價, 原因)。"""
    s=e-d*sl; t=e+d*tp if tp else None
    for i in range(a,b):
        if i>a:
            if (O[i]-s)*d<=0: return O[i],'停損'
            if t and (O[i]-t)*d>0: return O[i],'停利'
        lo,hi=(L[i],H[i]) if d>0 else (H[i],L[i])
        if (lo-s)*d<=0: return s,'停損'
        if t and (hi-t)*d>0: return t,'停利'
    return None,''
COST=.00025
def gap():
    out=[]
    for i in range(1,N):
        d=dates[i]; q=st.get(d); p=prevT.get(i)
        if p is None or not np.isfinite(atr[p]): continue
        a,b=DAY[i]
        if b-a<250 and i not in sett or b<=a: continue
        # 夜盤 05:00 收盤；沒有夜盤（2017/5 前或缺）用昨天日盤收盤
        na,nb=NGT[i]; ref=C[nb-1] if nb>na else dc[p]
        o=O[a]; A=atr[p]; k10=np.searchsorted(key[a:b],600,side='right')+a      # key≤600＝10:00 以前
        if k10>=b: continue
        g=o-ref
        if abs(g)<=.2*A: continue
        s=1 if g>0 else -1
        if (C[k10-1]-o)*s<=0: continue
        end=np.searchsorted(key[a:b],809 if i in sett else 824,side='right')+a
        e=O[k10]; r=[]
        for sl in (.75,.5):
            x,w=run(k10,end,e,s,sl*A,1.5*A); w=w or '時間'; x=C[end-1] if x is None else x
            r+=[((x/e-1)*s-COST)*e/A,w]
        out.append(dict(d=d,s=s,r=r[0],how=r[1],rS=r[2],howS=r[3],atrp=A/e,busy=int(q['busy']) if q else 1,state=q['state'] if q else '',sett=i in sett,e=e,A=A))
    return out
def night():
    out=[]; US=None
    spx=set()
    for f in ('/tmp/claude-0/s/639170154110/scratchpad/world/yahoo_us/y_us_spx.csv',):
        for r in csv.DictReader(open(f)): spx.add(r.get('date') or r.get('time'))
    free={r['date']:r for r in csv.DictReader(open(S+'w/pack/free.csv'))}
    for i in range(1,N):
        d=dates[i]; p=prevT.get(i)
        if p is None: continue
        ev=dates[p]; na,nb=NGT[i]
        if nb-na<700 or not np.isfinite(atr[p]): continue
        if (dt.date.fromisoformat(d)-dt.date.fromisoformat(ev)).days!=1: continue
        if ev<='2026-12-11' and ev not in spx: continue
        A=atr[p]; k0=-150 if dst(ev) else -90          # 21:30＝−150、22:30＝−90（分鐘開始）
        a=np.searchsorted(key[na:nb],k0,side='right')+na; m=np.searchsorted(key[na:nb],k0+30,side='right')+na
        if m>=nb or key[a]>k0+3: continue
        mv=C[m-1]-O[a]
        if abs(mv)<=.15*A: continue
        s=1 if mv>0 else -1; e=O[m]; r=[]; x8=do[i]
        for sl in (.75,.5):
            x,w=run(m,nb,e,s,sl*A,None); w=w or '08:45'; x=x8 if x is None else x
            r+=[((x/e-1)*s-COST)*e/A,w]
        out.append(dict(d=ev,nd=d,s=s,r=r[0],how=r[1],rS=r[2],howS=r[3],atrp=A/e,f=free.get(d),st0=st.get(ev,{}).get('state'),st1=st.get(d,{}).get('state'),b1=int(st[d]['busy']) if d in st else 1,b0=int(st[ev]['busy']) if ev in st else 1,sett=i in sett,e=e,A=A))
    return out
def show(x,lab):
    x=np.array(x); c=np.cumsum(x); dd=(c-np.maximum.accumulate(np.r_[0,c])[1:]).min(); print(f'{lab:34s} {len(x):4d} 筆 勝率 {(x>0).mean()*100:4.1f}% 平均 {x.mean():+.3f} ATR t {x.mean()/x.std(ddof=1)*len(x)**.5:4.2f} 最大回落 {dd:5.1f}')
if __name__=='__main__':
    G=gap(); T=night(); pickle.dump((G,T),open(S+'ver/tmp/shorts.pkl','wb'))
    g=[t for t in G if t['busy']==0 and t['d']>='2015-06-15']; show([t['r'] for t in g],'gap10 沒有台指部位 .75'); show([t['rS'] for t in g],'gap10 沒有台指部位 .5')
    n=[t for t in T if t['d']>='2015-06-15' and t['st1']=='flat' and t['b1']==0]; show([t['r'] for t in n],'night 完全空手 .75'); show([t['rS'] for t in n],'night 完全空手 .5')
    s_=[t for t in g if t['sett']]; show([t['r'] for t in s_],'gap10 結算日'); show([t['r'] for t in g if not t['sett']],'gap10 不含結算日')
    show([t['r'] for t in G],'gap10 全部日子'); show([t['r'] for t in T],'night 全部晚上')
