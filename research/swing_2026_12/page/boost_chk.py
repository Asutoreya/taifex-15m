"""外資連買加大：頁面（JS）算的加大後倍數、口數，和 tools/swing.py、signals.py 用幾百組隨機部位比；再檢查「照做後按儲存」當天不會再提醒一次。先跑 build.py。"""
from scen import *
import random
REPO=os.environ.get('REPO') or HERE+'/../../..'; sys.path[:0]=[REPO+'/tools',REPO]; import signals as SG,swing
h=open(HERE+'/index.html',encoding='utf-8').read(); i=h.rindex('}\n</script>')
HOOK="""window.__T={set(s,cap,m){S=s;CAPS.TW=cap;MY=m},pos(){const c=calc();if(!c)return null;const x=c.want?c.to(c.want):null;return{eff:c.eff,mx:c.mx,bo:!!c.bo,done:c.boDone||'',full:!!c.boMx,top:!!c.top,add:!!c.add,want:c.want,target:c.target,fullL:c.full,q:x?.s.q,e:x?.s.e,none:x?/不用買/.test(x.buy):null,head:verdict().head}},
enter(){const p=S.tx.close;return[1,.5,1.5].map(k=>{const s=split(CPT(),p,szL(levT(p,S.tx.atr),k*EK()));return[s.q,s.e]})}};
"""
open('/tmp/boost_chk.html','w',encoding='utf-8').write(h[:i]+HOOK+h[i:])
async def main3():
    R=random.Random(5); bad=0; cnt=dict(加大=0,到頂=0,補倉再加=0,補口數再加=0,沒到=0,進場=0)
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); p=await b.new_page(); er=[]; p.on('pageerror',lambda e:er.append(str(e))); await p.goto('file:///tmp/boost_chk.html'); await p.wait_for_timeout(300)
        for n in range(600):
            cap=R.choice([R.randint(200000,999999),R.randint(1000000,6000000)]); c=round(R.uniform(34000,48000)); tk=1.5 if cap<1e6 else 1.
            s=mod(both(bars(c,c+100,min(c-100,40500)),bs(R.choice([8.1,7.5,7.49,3.]))))
            mode=R.choice(['half','half','full','boost']); m=dict(dir=1,mul=10,qty=0,etf=0,avg=0,mode=mode,px=R.choice([37000,38000,39000]),date=B2,tk=tk); m['qty']=max(1,int(cap*R.uniform(.6,3.6)/(c*10)))
            j=await p.evaluate("([s,c,m])=>{__T.set(s,c,m);return __T.pos()}",[s,cap,m])
            if j['head'].startswith('停損碰到') or j['want'] is None: continue
            mx=swing.SMALL_MAX if tk>1 else swing.MAX_LEV; eff=m['qty']*10*c/cap; hit=s['boost']['now']>=swing.BOOST_SUM
            pos=dict(n=eff/c,eq=1.,mk=c,mx=mx); full=swing.boost_lev(pos,c)<eff*swing.BOOST_MIN; base=j['fullL'] if j['top'] else j['target'] if j['add'] else eff      # 補倉、補口數的條件別的檢查比過了
            due=hit and not full; w=max(base,eff) if (j['top'] or j['add']) else eff
            want=(max(w,min(w*swing.BOOST_K,mx)) if (j['top'] or j['add']) else swing.boost_lev(pos,c)) if due else base
            sp=swing.split(cap,c,want); ok=abs(j['eff']-eff)<1e-6 and j['bo']==due and abs(j['want']-want)<1e-6 and (j['none'] or [j['q'],j['e']]==[sp['micro'],sp['etf2']])
            cnt['沒到' if not hit else '到頂' if full else '補倉再加' if j['top'] else '補口數再加' if j['add'] else '加大']+=1
            if not ok: bad+=1; bad<6 and print('不一樣',m,cap,c,j,want,sp)
        for n in range(200):
            cap=R.randint(60000,4000000); c=round(R.uniform(15000,60000)); a=round(c*R.uniform(.006,.05),1); s=mod(both(bs(),pb())); s['tx'].update(close=float(c),atr=a); cut=R.random()<.3; s['lev8'].update(on=cut)
            j=await p.evaluate("([s,c])=>{__T.set(s,c,null);return __T.enter()}",[s,cap]); q=[]
            for k in(1.,.5,1.5): s['usFilter']['size']=k; sp=swing.split(cap,c,swing.long_lev(c,a,cap,k*swing.BOOST_K,cut=cut)); q.append([sp['micro'],sp['etf2']]); assert SG.qty({**s,'usFilter':{'size':k}},cap,cut=cut)==swing.lots_text(sp)
            cnt['進場']+=1
            if j!=q: bad+=1; bad<6 and print('進場不一樣',cap,c,a,cut,j,q)
        print('比過',cnt,'不一樣',bad,'錯誤',er); assert not bad and not er and min(cnt.values())>5
        # 照做後儲存：隔天 08:45 以後改口數 → 記住這次處理過了；08:45 以前改口數（例如打錯）→ 還是要提醒
        s=mod(bs())
        for t,want in ((NX,False),(ND+'T08:00:00+08:00',True)):
            p=await page(b,world(s,P(cap=1500000,px=37000,qty=5)),now=t); h0=await p.inner_text('#vHead'); assert '加大' in h0,h0
            await p.click('#edit'); await p.fill('#mQty','7'); await p.click('#form .pri'); await p.clock.run_for(3000); await p.wait_for_timeout(150); h1=await p.inner_text('#vHead'); w=await p.evaluate("window.__w.at(-1)"); print(t[5:16],repr(h0),'→',repr(h1),w[1]['myPos'].get('bo') if 'myPos' in w[1] else w)
            assert ('加大' in h1)==want,h1; assert not p.errs,p.errs
            if not want:      # 重新打開也記得
                p2=await page(b,world(s,w[1]),now=t); assert '加大' not in await p2.inner_text('#vHead')
        # 突發消息：加大後會超過上限 → 先不要加大
        w=world(s,P(cap=1500000,px=37000,qty=5)); w['live/events']={'checkedAt':ND+'T05:00:00+08:00','items':[dict(title='測試事件',what='x',when='x',why='x',chance='中',dn=10,up=0)]}
        p=await page(b,w,now=ND+'T07:30:00+08:00'); print(repr(await p.inner_text('#vHead')),'｜',await p.inner_text('#vSub')); assert '先不要加大' in (await p.inner_text('#vHead')).replace('\n','')
        await b.close()
if __name__=='__main__': asyncio.run(main3())
