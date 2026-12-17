"""兩條件組合：線上 41 次挑、2004–2018 驗；再把候選放進整個帳戶回測（monkeypatch signals.post_runs）。"""
import ps3, ps4, itertools
from ps3 import *
from ps4 import A,B,ent
M0=10*36915/10700
fl=lambda ev:{**{k:np.array([bool(f(T['d'][x+1])) for x,nx in ev]) for k,f in CND.items()},**{k:np.array([bool(f(T,x+1)) for x,nx in ev]) for k,f in TC.items()}}
RB=np.array([[path(T,x,m,nx,ZT)[0] for m in MODES] for x,nx in B]); RA=np.array([[path(T,x,m,nx,ZS)[0] for m in MODES] for x,nx in A]); FB,FA=fl(B),fl(A); ks=list(FB)
def scan(RB):
    out=[]
    for a,b in itertools.combinations_with_replacement(ks,2):
        f=FB[a]&FB[b]
        if f.sum()<5: continue
        m=RB[f].mean(0); t=m/(RB[f].std(0,ddof=1)/f.sum()**.5)
        for j in range(len(MODES)):
            if m[j]>.8 and t[j]>1.5: out.append((t[j],a,b,j,int(f.sum()),m[j]))
    return sorted(out,reverse=True)
S0=scan(RB); print('樣本內過關(平均>0.8%、t>1.5)：',len(S0)); rng=np.random.default_rng(3); ch=[len(scan(RB[rng.permutation(len(B))])) for _ in range(200)]; print('把結果打亂也會過關的數目：中位',np.median(ch),'平均',np.mean(ch),'≥實際的比例',np.mean(np.array(ch)>=len(S0)))
ok=0;ov=[]
for t,a,b,j,n,m in S0:
    f=FA[a]&FA[b]
    if f.sum()>=5: v=RA[f][:,j].mean(); ov.append(v); ok+=v>0
print('這些組合在 2004～2018 有得驗的',len(ov),'賺錢的',ok,'平均',np.mean(ov).round(2))
for t,a,b,j,n,m in S0[:12]:
    f=FA[a]&FA[b]; print(f'{a} ＋ {b}｜{MODES[j]}｜{n} 次 {m:+.2f}% t{t:.1f}｜2004–18：{f.sum()} 次 {RA[f][:,j].mean() if f.sum() else float("nan"):+.2f}%')
# 帳戶層級
orig=S.post_runs
def patched(cond,mode):
    def g(bars,pos,trades):
        out=orig(bars,pos,trades); e=sorted([ix[u['entryDate']] for u in trades+([pos] if pos else [])])
        for r in out:
            if not r['exitDate'] or '到期' not in (r['why'] or ''): continue
            x=ix[r['entryDate']]; nx=min([q for q in e if q>x] or [T['n']])
            if nx<=x+2 or not cond(x+1): continue
            ret,k=path(T,x,mode,nx,ZT); k=int(k); j=min(x+2+k,T['n']-1); p=T['o'][x+2]*(1-ret/100)
            r.update(exitDate=T['d'][j],exit=round(p,2),why='碰到停損' if abs(p-T['o'][j])>.6 else '續抱出場',c=j)
        return out
    return g
def acc(lab,cond,mode):
    S.post_runs=patched(cond,mode) if cond else orig
    R_,tx,sx=rules(end='2026-12-17'); v=account(R_,tx,mult=M0); s=line(lab,v); S.post_runs=orig; return s
c1=lambda k:(lambda i:bool((CND[k](T['d'][i]) if k in CND else TC[k](T,i))))
acc('現在：2 天就回補',None,None); acc('每次都抱到移動停損',lambda i:True,'只用移動停損'); acc('每次都抱到站上月線',lambda i:True,'站上月線')
for k,m in (('VIX>25','只用移動停損'),('VIX>20','只用移動停損'),('10 年債 60 日升 >0.4','只用移動停損'),('10 年債 20 日升 >0.2','只用移動停損'),('台指<季線','站上月線'),('標普<50 日均','站上月線'),('MOVE 在 60 日均上','站上月線'),('HYG/LQD<60 日均','只用移動停損'),('HYG/LQD<60 日均','站上月線'),('VIX 5 日升 20%','10天')): acc(f'{k}＋{m}',c1(k),m)
# HYG/LQD 去掉最好的 1、2 次
f=FB['HYG/LQD<60 日均']; v=np.sort(RB[f][:,6])[::-1]; print('信用債轉弱 19 次逐筆',v.round(1),'去掉最好2次平均',v[2:].mean().round(2)); f=FB['MOVE 在 60 日均上']; v=np.sort(RB[f][:,4])[::-1]; print('MOVE 15 次逐筆',v.round(1),'去掉最好2次平均',v[2:].mean().round(2))
