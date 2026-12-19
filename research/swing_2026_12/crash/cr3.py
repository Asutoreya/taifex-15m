from cr1 import *
print('== 策略：平常 1 倍抱指數，大跌後落底訊號出現時加到 2 倍，回到前高或抱滿一年才降回；再破低點 8% 就降回 1 倍')
print('   對照「每天都用同樣平均槓桿」：如果加碼時機有用，應該比它好')
def run(D,en,L=2.,stop=.08,exit_='peak',maxd=250,mk=None):
    out=[]
    for nm,m in MK.items():
        if mk and nm!=mk: continue
        ds,C=series(m)
        if en=='vix':
            k=bisect.bisect_left(ds,'1990-06-01'); ds,C=ds[k:],C[k:]
        st,ev=signals(ds,C,D=D,entry=en,stop=stop,exit_=exit_,maxd=maxd)
        s0=252; pr,e=strat(ds,C,st,L); pr=pr[s0:]; e=e[s0:]
        avg=e.mean(); bh=strat(ds,C,np.zeros(len(C)),1.)[0][s0:]
        cst=strat(ds,C,np.zeros(len(C)),1.,base=avg)[0][s0:]
        out.append((nm,met(pr),met(bh),met(cst),avg,len(ev),np.mean(st[s0:]>0)))
    return out
res={}
for D in (.15,.2,.25,.3):
    for en in ('now','bounce10','ma20','ma50','vix'):
        o=run(D,en); res[(D,en)]=o
        win=sum(x[1]['sh']>x[3]['sh'] for x in o); dsh=np.mean([x[1]['sh']-x[3]['sh'] for x in o]); dc=np.mean([x[1]['cagr']-x[2]['cagr'] for x in o]); ddd=np.mean([x[1]['dd']-x[2]['dd'] for x in o]); dcc=np.mean([x[1]['cagr']-x[3]['cagr'] for x in o])
        print(f"跌{D*100:.0f}% {en:9s} 年化比買了不動 {dc:+5.1f} 點、回檔 {ddd:+5.1f} 點｜比同平均槓桿 年化 {dcc:+5.1f} 點、Sharpe {dsh:+.2f}（6 個市場贏 {win} 個）｜加碼時間 {np.mean([x[6] for x in o])*100:.0f}%")
print('\n跌 25%、反彈 10% 進場，各市場：')
for nm,a,b,c,avg,n,t in res[(.25,'bounce10')]:
    print(f"  {nm:6s} {n:2d} 次 ｜策略 {a['cagr']:5.1f}% 回檔 {a['dd']:5.1f}% Sh {a['sh']:.2f}｜買了不動 {b['cagr']:5.1f}% {b['dd']:5.1f}% {b['sh']:.2f}｜同平均槓桿 {avg:.2f} 倍 {c['cagr']:5.1f}% {c['dd']:5.1f}% {c['sh']:.2f}")
print('\n跌 25% 立刻買（不等落底），各市場：')
for nm,a,b,c,avg,n,t in res[(.25,'now')]:
    print(f"  {nm:6s} {n:2d} 次 ｜策略 {a['cagr']:5.1f}% 回檔 {a['dd']:5.1f}% Sh {a['sh']:.2f}｜同平均槓桿 {avg:.2f} 倍 {c['cagr']:5.1f}% {c['dd']:5.1f}% {c['sh']:.2f}")
print('\n不設停損（跌25%、反彈10%）：')
o=run(.25,'bounce10',stop=9.)
print('  年化比同平均槓桿',np.mean([x[1]['cagr']-x[3]['cagr'] for x in o]).round(1),'回檔',np.mean([x[1]['dd'] for x in o]).round(1),'vs 同平均',np.mean([x[3]['dd'] for x in o]).round(1),'Sharpe 贏',sum(x[1]['sh']>x[3]['sh'] for x in o))
print('出場改成固定一年（跌25%、反彈10%）：')
o=run(.25,'bounce10',exit_='time')
print('  年化比同平均槓桿',np.mean([x[1]['cagr']-x[3]['cagr'] for x in o]).round(1),'Sharpe 贏',sum(x[1]['sh']>x[3]['sh'] for x in o))
