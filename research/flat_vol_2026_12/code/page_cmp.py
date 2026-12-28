"""頁面（JS）和 tools/gap10.py 算的口數、停損版本、合計停用線：隨機情況逐一比對；順便截圖卡片。"""
import json,random,sys,asyncio,copy
sys.path.insert(0,'/home/user/taifex-15m/tools'); import gap10 as G,night as N
from playwright.async_api import async_playwright
h=open('/tmp/w/pg/new.html',encoding='utf-8').read(); i=h.rindex('}\n</script>') if '}\n</script>' in h else None
hook="\nObject.assign(window,{dayRisk,gapQ,dayQ});window.__T={set(s,c){S=s;CAPS.TW=c},q(){const a=S.tx.atr,g=gapQ(CAPS.TW,a),f=flat2();return{g:[g.q,g.q?g.s:.5],r:dayRisk(a),f:[f.n,f.cum,f.md,f.stop],k:dayStat(S.gap10)===S.gap10.statsS}}};\n"
h=h.replace('const dayRisk=','window.__h=1;const dayRisk=',1); j=h.index('const dayOff=g=>'); h=h[:j]+hook.strip()+'\n'+h[j:]
open('/tmp/w/pg/cmp.html','w',encoding='utf-8').write(h)
base=json.load(open('/home/user/taifex-15m/data/signals.json')); base.pop('log',None)
K=dict(vol=G.VOL_K,riskHi=G.RISK_HI,riskLo=G.RISK_LO); R=random.Random(3); C=[]
for n in range(4000):
    s=copy.deepcopy({k:base[k] for k in base}); c=float(R.randint(12000,60000)); a=round(c*(R.choice([.015,R.uniform(.006,.05)])),1); s['tx'].update(close=c,atr=a)
    def live():
        d,o=0,[]
        for _ in range(R.randint(0,25)): d+=R.randint(1,3); x=R.uniform(-.8,1); o.append([f'2027-{1+d//28:02d}-{1+d%28:02d}',round(R.uniform(200,2000),1),round(x,3),round(max(x,-.55),3)]+([R.choice([.02,.03,.015])] if R.random()<.9 else []))
        return o
    for k in('gap10','night'): s[k]['k'].update(K); s[k]['live']=live(); s[k]['stats']={'v':1}; s[k]['statsS']={'v':2}; s[k]['push']=None
    s['gap10']['k'].update(risk=G.risk_of(a,c)); C.append((s,R.choice([200000,300000,400000,450000,999999,1500000,3000000,R.randint(100000,5000000)])))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/opt/pw-browsers/chromium'); g=await b.new_page(viewport={'width':390,'height':844},device_scale_factor=1); er=[]; g.on('pageerror',lambda e:er.append(str(e))); await g.goto('file:///tmp/w/pg/cmp.html'); await g.wait_for_timeout(1500); print('頁面錯誤',er[:3])
        bad=0
        for i in range(0,len(C),200):
            J=await g.evaluate("cs=>cs.map(([s,c])=>{__T.set(s,c);return __T.q()})",C[i:i+200])
            for q,(s,c) in zip(J,C[i:i+200]):
                t=s['tx']; r=G.risk_of(t['atr'],t['close']); z=G.size(c,t['atr'],r); f=G.both(s,c)
                ok=q['r']==r and q['g']==list(z) and q['f'][0]==f['n'] and abs(q['f'][1]-f['cum'])<1e-4 and abs(q['f'][2]-f['maxDD'])<1e-4 and q['f'][3]==f['stop'] and q['k']==(G.mine(s['gap10'],c,t['atr'],t['close']).get('v')==2)
                if not ok:
                    bad+=1
                    if bad<4: print(q,r,z,f,c,t)
        print(len(C),'組，不一樣',bad)
        s=copy.deepcopy(base); [s[k]['k'].update(K,risk=.03) for k in('gap10','night')]
        for nm,atr in(('hi',base['tx']['atr']),('lo',500.0)):
            s['tx']['atr']=atr
            print(nm,await g.evaluate("([s,c])=>{__T.set(s,c);const d=document.createElement('div');d.innerHTML=dayQ({atr:s.tx.atr,sl:.75*s.tx.atr,slS:.5*s.tx.atr,tp:1.5*s.tx.atr});return d.innerText}",[s,400000]))
        # 舊的 signals.json（還沒上線新程式）→ 退回 2%
        print('old',await g.evaluate("([s,c])=>{__T.set(s,c);return JSON.stringify(gapQ(c,s.tx.atr))+dayRisk(s.tx.atr)}",[json.loads(json.dumps(base)),400000]))
        await b.close()
asyncio.run(main())
