"""頁面（JS）和推播（Python）算的口數、槓桿、文字，用幾千組隨機情況一個一個比：做多三種、放空、美國散戶放空、0050、當沖單／夜盤單口數、分三份要做的事。先跑 build.py。"""
import json,sys,os,random,asyncio,re
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.environ.get('REPO') or HERE+'/../../..'; sys.path.insert(0,REPO+'/tools'); sys.path.insert(0,REPO)
import signals as S,swing,gap10,spread
from playwright.async_api import async_playwright
h=open(HERE+'/index.html',encoding='utf-8').read(); i=h.rindex('}\n</script>'); hook="""window.__T={set(s,c,off){S=s;CAPS.TW=c;SMOFF=!!off},
q(){const p=S.tx.close,a=S.tx.atr,C=CPT(),L=levT(p,a),o={tk:TK(),mx:MAXLEV(),long:[1,.5,1.5].map(k=>{const s=split(C,p,szL(L,k));return[s.q,s.e]}),post:[shortQ(C,p,a),+(CPT()*Math.min(1,postL(p,a))/1e4).toFixed(0)],retail:retailQ(),srf:[.05,.1,.27,.5,1].map(w=>srfQ(C,w)),gap:gapQ(CAPS.TW,a),third:(S.spread?.thirds||[]).map(t=>thirdTxt(t).replace(/<[^>]+>/g,'').replace(/ /g,'')),tr:(S.spread?.trend?.legs||[]).map(trLots)};return o},
cut(d){return cutAt(d)}}
"""
open('/tmp/cmp.html','w',encoding='utf-8').write(h[:i]+hook+h[i:])
base=json.load(open(os.environ.get('SIG') or HERE+'/../../../data/signals.json')); R=random.Random(7); N=int(sys.argv[1]) if len(sys.argv)>1 else 3000; cases=[]
def third(look,c,a):
    act=R.choice([None,'enter','exit','topup','add']); L=dict(entryDate='2026-12-01',entry=round(c*.95),stop=round(c*.9),size=1.,eff=2.,target=R.choice([1.25,2.0,2.5]),eq=round(R.uniform(.9,1.5),4)) if act in('exit','topup','add') else None
    ps=R.choice([None,{'status':'pending','stopDist':round(2*a)},{'status':'cover'},{'status':'hold','entry':c,'stop':round(c*1.1)}]); e=R.choice([dict(action='cash',held=0.,weight=0.),dict(action='buy',held=0.,weight=round(R.uniform(.05,1),2)),dict(action='sell',held=.3,weight=0.),dict(action='hold',held=.3,weight=.3)])
    return dict(look=look,date=base['tx']['date'],z=0,oz=0,long=L,pending=act and dict(action=act,why='x'),post=ps,etf=e)
for n in range(N):
    s=json.loads(json.dumps(base)); c=round(R.uniform(12000,60000)); a=round(c*R.uniform(.006,.05),1); s['tx'].update(close=float(c),atr=a); on=R.random()<.4; s['lev8'].update(on=on)
    s['usFilter']=dict(s['usFilter'],size=R.choice([.5,1.,1.5,0.]) ); s['etf'].update(close=round(R.uniform(30,250),2)); cap=R.choice([R.randint(20000,150000),R.randint(150000,999999),999999,1000000,1000001,R.randint(1000000,9000000)]); off=R.random()<.15
    s['spread']=s['spread'] or {'thirds':[],'trend':{'legs':[]}}; s['spread'].update(thirds=[third(4,c,a),third(6,c,a)]); [g.update(on=R.random()<.6) for g in s['spread']['trend']['legs']]; cases.append((s,cap,off))
def py(s,cap,off):
    os.environ['SWING_SMALL']='0' if off else '1'; c,a,cut,C=s['tx']['close'],s['tx']['atr'],S.is_cut(s),swing.share(cap); tk,mx=swing.tier(cap,cut); L=swing.lev_cap(c,a,2.5*tk,.15*tk)
    o=dict(tk=tk,mx=mx,long=[[(q:=swing.split(C,c,swing.long_lev(c,a,cap,k,cut=cut)))['micro'],q['etf2']] for k in(1,.5,1.5)]); pl=swing.post_lev(c,a,cap,S.POST_K,cut)
    o['post']=[swing.split(C,c,pl)['micro'],round(C*min(pl,1)/1e4)]; o['retail']=S.retail_lots(cap,c,a,cut); o['srf']=[S.srf_lots(C,w,s['etf']['close']) for w in(.05,.1,.27,.5,1)]; q,k=gap10.size(cap,a,gap10.risk_of(a,c,'2027-01-04')); o['gap']=[q,k if q else None]
    o['third']=[re.sub(r'\s','',spread.third_text(t,s,S,cap)) for t in s['spread']['thirds']]; o['tr']=[spread.lots(g,cap) for g in s['spread']['trend']['legs']]; return o
async def main():
    bad={}
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); p=await b.new_page(); er=[]; p.on('pageerror',lambda e:er.append(str(e))); await p.goto('file:///tmp/cmp.html'); await p.wait_for_timeout(300); assert not er,er
        for i in range(0,N,200):
            J=await p.evaluate("cs=>cs.map(([s,c,o])=>{__T.set(s,c,o);return __T.q()})",cases[i:i+200])
            for j,(s,cap,off) in zip(J,cases[i:i+200]):
                q=py(s,cap,off); j['gap']=[j['gap']['q'],j['gap'].get('s') if j['gap']['q'] else None]
                for k in q:
                    x,y=j[k],q[k]
                    if k=='third': f=lambda t:t.replace('約','').replace('，','').replace('元','').replace('.0萬','萬'); x,y=[f(t) for t in x],[f(t) for t in y]
                    if k=='post' and x[0]: x,y=x[0],y[0]
                    if k=='tk' or k=='mx': x,y=round(x,4),round(y,4)
                    if x!=y: bad.setdefault(k,[]).append((cap,off,s['lev8']['on'],s['tx']['close'],s['tx']['atr'],j[k],q[k]))
        sp=[["2026-03-03","2026-03-07"],["2026-04-01",None]]; s=json.loads(json.dumps(base)); s['lev8']['spans']=sp; await p.evaluate("s=>__T.set(s,1e6,0)",s)
        for d in("2026-03-03","2026-03-04","2026-03-07","2026-03-08","2026-04-01","2026-04-02"):
            if await p.evaluate("d=>__T.cut(d)",d)!=S.cut_at(s['lev8'],d): bad.setdefault('cutAt',[]).append(d)
        await b.close()
    print(N,'組，不一樣的：',{k:len(v) for k,v in bad.items()} or '沒有'); [print(k,v[:4]) for k,v in bad.items()]
asyncio.run(main())
