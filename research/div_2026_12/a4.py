"""A4 不同資金的整數口（指數固定在 38,306 的契約大小）、要動手的次數、81 組鄰近參數裡看 5 天是不是一致較好、不知道哪個天數最好時的期望值。"""
from a1 import *
import inspect,itertools,live_backtest as LB
src=inspect.getsource(LB.account).replace('def account(','def acct_c(C,')
src=src.replace("n_=np.floor(eq*Lt/(px*mult)+1e-9)","n_=eq*QL(Lt,C)/(px*mult)").replace("min_etf*cap/4e5*0+min_etf","eq*1e4/C")
src=src.replace("sq=np.floor(eq*min(swing.lev_cap(o,at,swing.LEV*k_,swing.RISK*k_)*post_k,mx_)/(o*mult)+1e-9)","sq=eq*QL(min(swing.lev_cap(o,at,swing.LEV*k_,swing.RISK*k_)*post_k,mx_),C)/(o*mult)")
assert src.count('QL(')==2 and 'eq*1e4/C' in src
QL=lambda L,C:np.floor(L*C/383060+1e-9)*383060/C
ns=dict(vars(LB)); ns['QL']=QL; exec(src,ns); acct_c=ns['acct_c']
def rr(seg,l,w=60,p=1.5,q=1.5):
    f=lambda z:{d:(v*1.5/p if v>0 else v*1.5/q) for d,v in z.items()}; z=f(zc(OLD,l,w)); o=f(zc(ORR,l,w)) if seg=='new' else {}
    st0,e=(S0,'2026-12-24') if seg=='new' else (O0,O1); return *rules(start=st0,end=e,ZT=z,ZO=o,D1=DAY1 if seg=='new' else DAYL)[:2],st0
def g81(a): R_,tx,st0=rr(*a); return a,S_(daily(account(R_,tx,cap=4e9,start=st0)))
if __name__=='__main__':
    RS={l:rr('new',l) for l in(4,5,6)}
    for cost in(2.,6.):
        print('來回成本每邊',cost,'點'); 
        for C in(1e6,1.5e6,2e6,3e6,5e6,4e9):
            one=daily(acct_c(C,*RS[5][:2],cap=4e9,start=S0,cost=cost)); tr=[daily(acct_c(C/3,*RS[l][:2],cap=4e9,start=S0,cost=cost)) for l in(4,5,6)]; print('  資金%6.0f萬 單看5天'%(C/1e4),f3(one),'｜三份',f3(sum(tr)/3))
    def acts(l):
        R_,tx,st0=RS[l]; s=set()
        for t in R_['txL'][1]+([R_['txL'][0]] if R_['txL'][0] else []):
            s.add((t['entryDate'],'多進')); s.add((t.get('exitDate'),'多出')); [s.add((a['date'],'補')) for a in t.get('adds',[])]
        for r in R_['runs']: s.add((r['entryDate'],'空進')); s.add((r['exitDate'],'空出'))
        S.LIVE_START=st0; prev=0
        for d,w in sorted(dict(S.sleeve_path(ES,R_['longs'],tx)).items()):
            if d>=st0 and w!=prev: s.add((d,'0050'))
            prev=w
        return s
    A={l:acts(l) for l in(4,5,6)}; y=8.38; print('每年要下單的次數／天數：單看5天 %.0f/%.0f，三份 %.0f/%.0f'%(len(A[5])/y,len({d for d,_ in A[5]})/y,sum(map(len,A.values()))/y,len({d for a in A.values() for d,_ in a})/y))
    with Pool(4) as P: G=dict(P.map(g81,[(s,l,w,p,q) for s in('old','new') for l in range(3,8) for w in(40,60,90) for p in(1.25,1.5,1.75) for q in(1.25,1.5,1.75)],chunksize=9))
    for s in('old','new'):
        print(s,'27 組視窗×門檻的中位夏普',{l:round(float(np.median([v[1] for k,v in G.items() if k[:2]==(s,l)])),2) for l in range(3,8)},'中位年化',{l:round(float(np.median([v[0] for k,v in G.items() if k[:2]==(s,l)]))) for l in range(3,8)})
        ks=[k[2:] for k in G if k[:2]==(s,5)]; print('   5 天贏過 4 天的組數 %d/27，贏過 6 天 %d/27，贏過 3 天 %d/27'%tuple(sum(G[(s,5)+k][1]>G[(s,l)+k][1] for k in ks) for l in(4,6,3)))
    # 不知道哪個天數最好：隨便挑一個 vs 三份
