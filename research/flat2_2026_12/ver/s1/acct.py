"""帳戶引擎（照 live_backtest.account 重寫，加上成交價偏移、停損滑價、換月、拿掉某些單的開關）。import 之後用 A2(...)。"""
import sys,os,bisect,json,csv
sys.dont_write_bytecode=True
S_='/tmp/claude-0/s/639170154110/scratchpad/'; RB=S_+'rb/'
os.environ['OLDF']=S_+'w/oldf'; sys.path.insert(0,RB+'research/swing_2026_12/health')
from common import *
import common as C_
ROLL={d:v for d,v in json.load(open(RB+'research/swing_2026_12/rolls.json')).items() if v is not None}
def A2(R_,tx,start,cap=4e9,mult=10.,cost=2.,min_etf=1e4,post_k=1.25,retail=False,xo=None,slip=0.,slip_gap=None,roll=False,skip=(),skip_post=(),sw=1.,parts=None,etf2=True,night_ok=True,shock=None):
    """xo(d, kind) → 開盤那筆的成交價÷08:45 開盤價（kind：in/out/add/pin/pout）；slip：停損滑價（ATR 倍數）；roll：換月價差不算進損益；
    skip：不做的多單進場日；parts：dict，累計各來源的 log 報酬。shock：{日期: 開盤跳空比率}（壓力測試用）。"""
    s=bisect.bisect_left([b['d'] for b in tx],start)
    L_=R_['txL'][1]+([dict(R_['txL'][0],exitDate=None,exit=None,why='',full=R_['txL'][0]['lev'],lev=swing.size_lev(R_['txL'][0]['lev'],R_['txL'][0]['size'],R_['txL'][0].get('mx')))] if R_['txL'][0] else [])
    def tk(d):
        if S.cut_at(R_.get('v8'),d): return swing.CUT_K,99.
        return (swing.SMALL_K,swing.SMALL_MAX) if R_.get('small') else (1.,99.)
    ent={t['entryDate']:t for t in L_ if t['entryDate'] not in skip}; shs={r['entryDate']:r for r in R_['runs'] if r['entryDate'] not in skip_post}
    rs={t['entryDate']:t for t in R_['txS'][1]+([dict(R_['txS'][0],exitDate=None,exit=None,why='')] if R_['txS'][0] else [])} if retail else {}
    sysm=R_['longs']+([(R_['txS'][0],R_['txS'][1])] if retail else [])
    S.LIVE_START=start; path=dict(S.sleeve_path(ES,sysm,tx)) if sw else {}
    eq=cap; q=0.; e2=0.; cur=None; sq=0.; sx_=0.; sh_=None; hw=0.; pc=None; out=[]
    f=(lambda d,k:xo(d,k)) if xo else (lambda d,k:1.)
    def buy(Lt,px):
        n_=np.floor(eq*Lt/(px*mult)+1e-9); r=(eq*Lt-n_*px*mult)/2; r=min(r,max(0.,.9*eq-n_*px*mult*.1)) if etf2 else 0.
        return n_,(r if r>=min_etf else 0.)
    for i in range(s,len(tx)):
        b=tx[i]; d=b['d']; o=b['o']; p=tx[i-1]; z2=E2.get(d); y2=E2.get(p['d']); eq0=eq; at=p['atr']; tag='0050' if hw else 'flat'
        rs_=ROLL.get(d,0.) if roll else 0.
        eq+=q*mult*(o-p['c']-rs_)
        if q: tag='long'
        if e2:
            g=z2[0]/y2[3] if z2 and y2 and z2[0] else 1+2*(o/p['c']-1); eq+=e2*(g-1); e2*=g
        if sh_:
            tag='post' if sh_['_k']=='post' else 'retail'
            if sq: eq-=sq*mult*(o-p['c']-rs_)
            else: eq-=sx_*(o/p['c']-1); sx_*=1-(o/p['c']-1)
        if cur and cur['exitDate']==d and '停損' not in cur['why']:
            eq+=q*mult*o*(f(d,'out')-1); eq-=q*cost*mult+e2*.0015; q=e2=0.; cur=None
        if sh_ and sh_['exitDate']==d and '停損' not in (sh_['why'] or ''):
            eq-=(sq*mult*o if sq else sx_)*(f(d,'pout')-1); eq-=sq*cost*mult if sq else sx_*.0015; sh_=None; sq=sx_=0.
        w=path.get(d,0.)*sw; e=e0.get(d)
        if hw:
            oo=(e[0] or e[3]) if e else pc; eq*=1+hw*(oo/pc-1); pc=oo
            if w!=hw: eq-=eq*abs(w-hw)*.001; hw=w
        elif w and e: hw=w; pc=e[0] or e[3]; eq-=eq*w*.001
        if d in ent:
            cur=ent[d]; q,e2=buy(cur['lev'],o); eq-=q*mult*o*(f(d,'in')-1); eq-=q*cost*mult+e2*.0005; tag='long'
        elif cur:
            for a in cur.get('adds',[]):
                if a['date']==d:
                    full=cur['lev']/cur['size']; tg=full*(1. if cur.get('top') and cur['top']['date']<=d else cur['size'])
                    n2,m2=buy(tg,o); eq-=(n2-q)*mult*o*(f(d,'add')-1); eq-=abs(n2-q)*cost*mult+abs(m2-e2)*(.0005 if m2>e2 else .0015); q,e2=n2,m2
        for tab,kind in ((shs,'post'),(rs,'retail')):
            if d in tab and not sh_:
                sh_=dict(tab[d],_k=kind); k_,mx_=tk(d)
                if kind=='post': sq=np.floor(eq*min(swing.lev_cap(o,at,swing.LEV*k_,swing.RISK*k_)*post_k,mx_)/(o*mult)+1e-9)
                else:
                    sq=np.floor(eq*min(1.25,.075/(2*at/o))*min(k_,1.)/(o*mult)); sq=1. if sq==0 and 2*at*mult<=.15*eq else sq
                tag=kind if tag in('flat','0050') or kind=='post' else tag
                if sq==0 and kind=='post': sx_=eq; eq-=eq*.0005
                elif sq==0: sh_=None
                else: eq+=sq*mult*o*(f(d,'pin')-1); eq-=sq*cost*mult
        px=b['c']
        if cur and cur['exitDate']==d:
            x=cur['exit']-slip*at if cur['why'] and '停損' in cur['why'] else cur['exit']; eq+=q*mult*(x-o)+e2*2*(x/o-1); eq-=q*cost*mult+e2*.0015; q=e2=0.; cur=None
        elif cur:
            eq+=q*mult*(px-o)
            if e2:
                g=z2[3]/z2[0] if z2 and z2[0] else 1+2*(px/o-1); eq+=e2*(g-1); e2*=g
        if sh_ and sh_['exitDate']==d and '停損' in (sh_['why'] or ''):
            x=sh_['exit']+slip*at; eq-=sq*mult*(x-o) if sq else sx_*(x/o-1); eq-=sq*cost*mult if sq else sx_*.0015; sh_=None; sq=sx_=0.
        elif sh_:
            if sq: eq-=sq*mult*(px-o)
            else: eq-=sx_*(px/o-1); sx_*=1-(px/o-1)
        if hw and e: eq*=1+hw*(e[3]/pc-1); pc=e[3]
        if parts is not None: parts.setdefault(tag,{})[d]=eq/eq0-1
        out.append((d,eq/cap,q,e2,-sq,hw))
    return out
def st3(A): r=daily(A); return (np.prod(1+r)**(252/len(r))-1)*100,sh(r),mdd(r)
def pr(lab,A): c,s_,m=st3(A); print(f'{lab:52s} 年化 {c:6.1f}%  夏普 {s_:.2f}  回檔 {m:6.1f}%',flush=True); return c,s_,m
