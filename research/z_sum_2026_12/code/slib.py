"""空手（或轉空後放空結束）時因極端低 z 主動放空：做單、放進帳戶。部位用理想口數；空單倍數＝mk × 全倉目標槓桿 min(2.5,15%÷2ATR)。"""
from elib import *
TN=[b for b in T2 if b['d']<='2026-12-28']; import elib; elib.TN=TN
_src=inspect.getsource(HL.equity); _a='* post_k / o'; assert _src.count(_a)==1
ns=dict(HL.__dict__); exec(compile(_src.replace(_a,"* (H['mk'] if 'mk' in H else post_k) / o"),'eq','exec'),ns); equity=ns['equity']
COST=.0002
class Ctx:
    """一段資料＋一組參數跑好的現行規則。"""
    def __init__(s,seg,p=P0):
        s.tx,s.es,s.z,s.o,s.fl,s.D1,s.st=inputs(seg,p); s.R=HL.run(s.tx,s.z,s.o,s.fl,s.D1,s.st); s.D=[b['d'] for b in s.tx]; s.ix={d:i for i,d in enumerate(s.D)}; s.n=len(s.tx)
        r=HL.rets(HL.equity(s.tx,s.R,s.es,s.st)); s.days=sorted(r); s.base=np.array([r[d] for d in s.days]); s.i0=bisect.bisect_left(s.D,s.st)
        L=s.R['txL'][1]+([dict(s.R['txL'][0],exitDate=None)] if s.R['txL'][0] else [])
        s.lon=np.zeros(s.n+1,bool); s.ent=set(); s.pst=np.zeros(s.n+1,bool); s.xday=set()
        for t in L:
            a=s.ix[t['entryDate']]; b=s.ix[t['exitDate']] if t['exitDate'] else s.n; s.ent.add(a); s.lon[a:b]=True
            if t['exitDate'] and '停損' in t['why']: s.lon[b]=True      # 盤中停損那天開盤還有部位
        for q in s.R['runs']:
            a=q['x']; b=s.ix[q['exitDate']] if q['exitDate'] else s.n; s.pst[a:b]=True
            if q['exitDate'] and '停損' in (q['why'] or ''): s.pst[b]=True
    def shorts(s,th,hold=None,trail=None,zx=None,mk=1.,mode='flat',cond=None,Z=None,k0=2.):
        """th：z ≤ −th；mode='flat'＝那天開盤手上沒有台指部位才進；'ext'＝只做轉空後放空結束那天接著抱（出場那次 z ≤ −th）；'both'。
        hold＝抱幾天開盤出；trail＝移動停損幾 ATR（None＝只有初始停損）；zx＝z ≥ 這個數就隔天出。"""
        Z=Z or s.z; T=s.tx; out=[]; free=0; ps={}
        if mode in('ext','both'):
            for q in s.R['runs']:
                if q['exitDate'] and '停損' not in q['why'] and Z.get(s.D[q['x']-1],0)<=-th: ps[s.ix[q['exitDate']]]=q['x']-1
        i=s.i0
        while i<s.n:
            sig=None
            if i>=free and not s.lon[i] and not s.pst[i]:
                if mode in('flat','both') and Z.get(s.D[i-1],0)<=-th: sig=i-1
                elif i in ps: sig=ps[i]
            if sig is None or T[i-1]['atr'] is None or (cond and not cond(s,sig)): i+=1; continue
            a=T[i-1]['atr']; e=T[i]['o']; stop=e+k0*a; ext=e; x=i; r=None
            while True:
                b=T[x]
                if x>i:
                    if x in s.ent: r=(x,b['o'],'做多進場'); break
                    if hold and x-i>=hold: r=(x,b['o'],'到期'); break
                    if zx is not None and Z.get(s.D[x-1],-9)>=zx: r=(x,b['o'],'z 轉回'); break
                if b['h']>=stop: r=(x,max(stop,b['o']),'碰到停損'); break
                ext=min(ext,b['l'])
                if trail and b['atr']: stop=min(stop,ext+trail*b['atr'])
                x+=1
                if x>=s.n: r=(None,b['c'],None); break
            out.append(dict(entryDate=s.D[i],entry=e,stop=stop,nightStop=None,exitDate=s.D[r[0]] if r[0] is not None else None,exit=r[1],why=r[2],x=i,c=r[0] or s.n,d1=None,cut=False,mk=mk,sig=s.D[sig],zs=Z.get(s.D[sig]),pct=(e-r[1])/e*100-COST*100*2,R=(e-r[1])/(k0*a)))
            if r[0] is None: break
            free=r[0]+(1 if r[2]=='碰到停損' else 0); i=max(i+1,free)
        return out
    def acct(s,ex,noetf=None):
        Q=dict(s.R); Q['runs']=sorted(s.R['runs']+ex,key=lambda r:r['entryDate']); r=HL.rets(equity(s.tx,Q,s.es,s.st)); r=np.array([r[d] for d in s.days])
        for e in ex: 
            j=s.days.index(e['entryDate']); r[j]-=COST*2*swing.lev_cap(e['entry'],s.tx[e['x']-1]['atr'])*e['mk']
        return r
def m3(r): return cagr(r),sh(r),mdd(r)
EXITS={'1天':dict(hold=1),'2天':dict(hold=2),'3天':dict(hold=3),'5天':dict(hold=5),'10天':dict(hold=10),'20天':dict(hold=20),'40天':dict(hold=40),'z≥0':dict(zx=0,trail=3.),'移動3ATR':dict(trail=3.),'移動3ATR最多20天':dict(trail=3.,hold=20),'移動3ATR最多40天':dict(trail=3.,hold=40)}
