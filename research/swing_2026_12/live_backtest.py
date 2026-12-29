"""用線上程式的規則（tools/signals.py run_rules、sleeve_path）跑全部歷史，再換成實際買得到的口數與金額算帳。
頁面上的回測數字都從這裡來：python live_backtest.py → page_data.json"""
import sys, json, csv, bisect
import numpy as np
import data
from data import *
S=signals
def adj(sym):
    out={}
    for r in csv.DictReader(open(R+f'data/research/{sym}_1d.csv')):
        c=float(r['close']); k=float(r['adjclose'])/c if c else 1
        out[r['date']]=(float(r['open'])*k,float(r['adjclose']))
    return out
T=tx_rows(); END='2026-12-24'
TX=S.add_ma(swing.add_atr([{'d':d,'o':T[d][0],'h':T[d][1],'l':T[d][2],'c':T[d][3]} for d in sorted(T)]))
SX=swing.add_atr([{'d':d,'o':SOX[d][0],'h':SOX[d][1],'l':SOX[d][2],'c':SOX[d][3]} for d in sorted(SOX)])
e0=etf_yahoo('0050'); ES=S.etf_state([{'d':d,'c':e0[d][3],'a':e0[d][3]} for d in sorted(e0)])
E2=etf_yahoo('00631l'); USD=adj('us_usd'); EWT=adj('ewt'); FX=adj('usdtwd')
_f={}; TXI={b['d']:b for b in TX}; USE200=True
_c200=np.array([b['c'] for b in TX]); _m200=np.r_[np.full(199,np.nan),np.convolve(_c200,np.ones(200)/200,'valid')]; LO200={b['d']:bool(_m200[i]==_m200[i] and b['c']<_m200[i]) for i,b in enumerate(TX)}
def filt(d):
    if d not in _f: b=TXI.get(d); _f[d]=usmkt.risk_filter(SPX,SOX,d,VIX,bool(b and b['ma'] and b['c']>b['ma']),LO200.get(d) if USE200 else None)
    return _f[d]
NOF=lambda d:{'skip':False,'half':False,'size':1.,'text':''}
DAY1=foreign.day_changes(foreign.load(R+'data/foreign.csv'))   # 外資單日變化：放空第 1 天大量回補 → 只放空 1 天（2026/12/23 起；D1=None＝以前一律 2 天）
def rules(start='2018-08-09',f=filt,end=END,ZT=ZT,ZO=ZO,ZU=ZU,D1=DAY1,cut8=True,small=False,boost=True):
    """cut8＝行情差（規則帳戶離高點 15%）的單只用 0.8 倍（2026/12/25 起是正式規則；False＝以前）；small＝帳戶低於 100 萬那一份（1.5 倍、最多 3.75 倍；當作一開始就有）；boost＝連買加大（2026/12/30 起；False＝以前）。"""
    keepb,swing.BOOST_SUM=swing.BOOST_SUM,swing.BOOST_SUM if boost else 1e9
    S.LIVE_START=S.RULE_START=start; tx=[b for b in TX if b['d']<=end]; sx=[b for b in SX if b['d']<=end]
    Q=S.run_rules(tx,sx,ZT,ZO,ZU,f,D1); es=[e for e in ES if e['d']<=end]; v8,L=S.settle8(tx,Q,es) if cut8 else (None,Q['txL'])
    if small:
        keep,swing.SMALL_FROM=swing.SMALL_FROM,'2000-01-01'; L=S.simulate(tx,Q['evL'],+1,start=start,sizes=Q['sizes'],topup=True,add=True,small=True,cut=lambda d:S.cut_at(v8,d),boost=Q['boost']); swing.SMALL_FROM=keep
    swing.BOOST_SUM=keepb; Q.update(txL=L,v8=v8,small=small); return Q,tx,sx
def account(R_,tx,cap=4e5,mult=10.,etf2=True,volw=True,sw=1.,short=True,retail=False,add=True,top=True,start='2018-08-09',cost=2.,min_etf=1e4,swv=None,hard=True,post_k=1.25):
    """台灣帳戶：逐日算帳。回傳 (淨值/本金, 每日持有敘述)。"""
    ix={b['d']:i for i,b in enumerate(tx)}; s=bisect.bisect_left([b['d'] for b in tx],start)
    L_=R_['txL'][1]+([dict(R_['txL'][0],exitDate=None,exit=None,why='',full=R_['txL'][0]['lev'],lev=swing.size_lev(R_['txL'][0]['lev'],R_['txL'][0]['size'],R_['txL'][0].get('mx')))] if R_['txL'][0] else [])
    def tk(d):       # 這天進場的單用幾倍（行情差 0.8、小帳戶 1.5、其他 1）
        if S.cut_at(R_.get('v8'),d): return swing.CUT_K,99.
        return (swing.SMALL_K,swing.SMALL_MAX) if R_.get('small') else (1.,99.)
    ent={t['entryDate']:t for t in L_}; shs={r['entryDate']:r for r in R_['runs']} if short else {}
    rs={t['entryDate']:t for t in R_['txS'][1]+([dict(R_['txS'][0],exitDate=None,exit=None,why='')] if R_['txS'][0] else [])} if retail else {}
    sysm=R_['longs']+([(R_['txS'][0],R_['txS'][1])] if retail else [])
    S.LIVE_START=start; path=dict(S.sleeve_path(ES,sysm,tx if volw else None)) if sw else {}
    eq=cap; q=0.; e2=0.; cur=None; sq=0.; sx_=0.; sh=None; hw=0.; pc=None; out=[]; pk=cap
    last2=None
    def buy(Lt,px):
        n_=np.floor(eq*Lt/(px*mult)+1e-9); r=(eq*Lt-n_*px*mult)/2; r=min(r,max(0.,.9*eq-n_*px*mult*.1)) if etf2 else 0.
        return n_,(r if r>=min_etf*cap/4e5*0+min_etf else 0.)
    for i in range(s,len(tx)):
        b=tx[i]; d=b['d']; o=b['o']; p=tx[i-1]; z2=E2.get(d); y2=E2.get(p['d'])
        # 隔夜
        eq+=q*mult*(o-p['c'])
        if e2:
            g=z2[0]/y2[3] if z2 and y2 and z2[0] else 1+2*(o/p['c']-1); eq+=e2*(g-1); e2*=g
        if sh: 
            if sq: eq-=sq*mult*(o-p['c'])
            else: eq-=sx_*(o/p['c']-1); sx_*=1-(o/p['c']-1)
        # 開盤：出場
        if cur and cur['exitDate']==d and '停損' not in cur['why']:
            eq-=q*cost*mult+e2*.0015; q=e2=0.; cur=None
        if sh and sh['exitDate']==d and '停損' not in (sh['why'] or ''):
            eq-=sq*cost*mult if sq else sx_*.0015; sh=None; sq=sx_=0.
        # 0050
        w=path.get(d,0.)*sw; e=e0.get(d)
        if hw:
            oo=(e[0] or e[3]) if e else pc; eq*=1+hw*(oo/pc-1); pc=oo
            if w!=hw: eq-=eq*abs(w-hw)*.001; hw=w
        elif w and e: hw=w; pc=e[0] or e[3]; eq-=eq*w*.001
        # 進場
        if d in ent:
            cur=ent[d]; q,e2=buy(next((a['to'] for a in cur.get('adds',[]) if a['kind']=='boost' and a['date']==d),cur['lev']),o); eq-=q*cost*mult+e2*.0005
        elif cur:
            for a in cur.get('adds',[]):
                if a['date']==d and ((a['kind']=='add' and add) or (a['kind']=='topup' and top)):
                    full=cur['lev']/cur['size']; tg=full*(1. if cur.get('top') and cur['top']['date']<=d and top else cur['size'])
                    n2,m2=buy(tg,o)
                    if any(x['kind']=='boost' for x in cur['adds']) and n2*o*mult+2*m2<=q*mult*o+2*e2: continue      # 加大過：只加不減
                    eq-=abs(n2-q)*cost*mult+abs(m2-e2)*(.0005 if m2>e2 else .0015); q,e2=n2,m2
                elif a['date']==d and a['kind']=='boost':      # 連買加大：照推播寫的目標槓桿買，只加不減
                    n2,m2=buy(a['to'],o)
                    if n2*o*mult+2*m2>q*mult*o+2*e2: eq-=abs(n2-q)*cost*mult+abs(m2-e2)*(.0005 if m2>e2 else .0015); q,e2=n2,m2
        for tab,kind in ((shs,'post'),(rs,'retail')):
            if d in tab and not sh:
                sh=tab[d]; at=p['atr']
                k_,mx_=tk(d)
                if kind=='post': sq=np.floor(eq*min(swing.lev_cap(o,at,swing.LEV*k_,swing.RISK*k_)*post_k,mx_)/(o*mult)+1e-9)
                else:
                    sq=np.floor(eq*min(1.25,.075/(2*at/o))*min(k_,1.)/(o*mult)); sq=1. if sq==0 and 2*at*mult<=.15*eq else sq
                if sq==0 and kind=='post': sx_=eq; eq-=eq*.0005
                elif sq==0: sh=None
                else: eq-=sq*cost*mult
        # 盤中停損／收盤
        px=b['c']
        if cur and cur['exitDate']==d:
            x=cur['exit']; eq+=q*mult*(x-o)+e2*2*(x/o-1); eq-=q*cost*mult+e2*.0015; q=e2=0.; cur=None
        elif cur:
            eq+=q*mult*(px-o)
            if e2:
                g=z2[3]/z2[0] if z2 and z2[0] else 1+2*(px/o-1); eq+=e2*(g-1); e2*=g
        if sh and sh['exitDate']==d and '停損' in (sh['why'] or ''):
            x=sh['exit']; eq-=sq*mult*(x-o) if sq else sx_*(x/o-1); eq-=sq*cost*mult if sq else sx_*.0015; sh=None; sq=sx_=0.
        elif sh:
            if sq: eq-=sq*mult*(px-o)
            else: eq-=sx_*(px/o-1); sx_*=1-(px/o-1)
        if hw and e: eq*=1+hw*(e[3]/pc-1); pc=e[3]
        out.append((d,eq/cap,q,e2,-sq,hw))
    return out
def st(v):
    v=np.array([1.]+[x[1] for x in v]); r=v[1:]/v[:-1]-1; y=len(r)/252; dd=v/np.maximum.accumulate(v)-1
    return dict(fin=v[-1]*40,cagr=(v[-1]**(1/y)-1)*100,sh=r.mean()/r.std(ddof=1)*252**.5,dd=dd.min()*100)
def line(lab,v): s=st(v); print(f"{lab:44s} {s['fin']:7.0f}萬 年化{s['cagr']:6.1f}% Sharpe {s['sh']:.2f} 回檔 {s['dd']:.1f}%"); return s
if __name__=='__main__':
    R_,tx,sx=rules(end='2026-12-15'); t=R_['txL'][1]; print('多單',len(t),'放空',len(R_['runs']),'散戶空',len(R_['txS'][1]),'加口',sum(len([a for a in x['adds'] if a['kind']=='add']) for x in t),'補倉',sum(x['top'] is not None for x in t),'放空碰停損',sum(r['why']=='碰到停損' for r in R_['runs']))
    M=10*36915/10700
    for lab,m in(('當年指數',10.),('今天的指數級距',M)):
        print('==',lab)
        line('舊規則（微台、0050 滿倉、不補槓桿）',account(R_,tx,mult=m,etf2=False,volw=False,add=False))
        line('＋正2 補零頭',account(R_,tx,mult=m,volw=False,add=False))
        line('＋0050 依波動',account(R_,tx,mult=m,add=False))
        line('新規則（＋補槓桿）',account(R_,tx,mult=m))
        line('新規則＋美國散戶做空',account(R_,tx,mult=m,retail=True))
        line('新規則、只有多單與放空（空手放現金）',account(R_,tx,mult=m,sw=0))
