from shot import *
import re
D=lambda **k:{**copy.deepcopy(S),**k}
def mod(f):
    s=copy.deepcopy(S); f(s); return s
P=lambda cap=400000,us=0,**m:{"caps":{"TW":cap,"US":us},"myPos":({"dir":1,"mul":10,"qty":1,"etf":0,"mode":"half","px":39000,"date":"2026-12-10",**m} if m else None)}
def pend(act,why,sysn='txLong',sd='2026-12-17'):
    def f(s): s['systems'][sysn]['pending']={'action':act,'why':why,'signalDate':sd}; s['systems'][sysn]['status']=act
    return f
def z(v):
    def f(s): s['foreign']['z']=v
    return f
def bars(c,h=None,l=None):
    def f(s): s['tx']['close']=c; s['txBars'][-1]=[s['txBars'][-1][0],h or c+100,l or c-100,c,s['txBars'][-1][4]]
    return f
def slv(**k):
    def f(s): s['sleeves']['tw'].update(k); s['etf'].update(above=True,gap=3.2,close=104.7)
    return f
def both(*fs):
    def f(s): [g(s) for g in fs]
    return f
ps=lambda **k:(lambda s:s.update(postShort={'entryDate':'2026-12-16','entry':37900.0,'stop':41600.0,'close':38529,'pct':-1.66,**k}))
W='外資期貨 z +1.62 ≥ +1.5'; X='<img src=x onerror=alert(1)>'
SC=[('空手沒訊號',None,P()),('做多全倉 40萬，手上有0050',both(pend('enter',W),slv(held=.4,had=True,action='sell')),P()),('做多半倉 10萬',pend('enter',W+'；費半弱，口數減半'),P(cap=100000)),('做多 300萬',pend('enter',W),P(cap=3000000)),('做多 1萬',pend('enter',W),P(cap=10000)),
('外資轉空 有正2',z(-1.62),P(etf=80000,mode='full')),('碰停損',bars(33500,36000,33000),P(px=39000)),('接近停損',bars(33800,36000,33400),P(px=39000)),('外資接近出場',z(-1.2),P(px=39000)),
('補到全倉',both(bars(43500,43800,42000)),P(px=39000)),('補口數',bars(44500,44800,43000),P(mode='full',cap=640000,px=39000,etf=30000)),('補滿後等補口數',bars(40500,40800,39000),P(mode='full',cap=300000,px=39000)),('全倉、等補口數',None,P(mode='full',cap=250000)),('自己的單',None,P(mode='own',mul=50,qty=2)),('只有正2',None,P(qty=0,etf=160000)),
('放空2天 第1天',None,P(dir=-1,mode='post2',px=37700,date='2026-12-17')),('放空2天 到期',None,P(dir=-1,mode='post2',px=37900,date='2026-12-16')),('放空2天 碰停損',bars(41000,42000,38000),P(dir=-1,mode='post2',px=37900,date='2026-12-16')),('空單 又做多',pend('enter',W),P(dir=-1,mode='retail',px=39000,date='2026-12-14')),('散戶空單抱著',None,P(dir=-1,mode='retail',px=39000,date='2026-12-14')),('散戶空單 z轉多',z(1.7),P(dir=-1,mode='own',px=39000,date='2026-12-14')),
('規則放空待命',ps(status='pending',entry=None,entryDate=None,stopDist=3642),P()),('散戶放空',pend('enter','美國散戶 z +1.70 ≥ +1.5（散戶大買）且台指在季線下','txShort','2026-12-15'),P()),('規則有多單我空手',lambda s:s['systems']['txLong'].update(pos={'entryDate':'2026-12-15','entry':36500.0,'atr0':1880.0,'stop':33111,'ext':38575,'size':.5}),P()),('跟規則同日進場',lambda s:s['systems']['txLong'].update(pos={'entryDate':'2026-12-15','entry':36500.0,'atr0':1880.0,'stop':33111,'ext':38575,'size':.5}),P(px=36510,date='2026-12-15')),
('買0050',slv(want=True,action='buy',weight=.21,weightIf=.21,why='0050 在季線上（+3.2%）'),P()),('調0050',slv(want=True,action='adjust',held=.5,weight=.21,why='台指波動變大：50% → 21%'),P()),('抱0050',slv(want=True,action='hold',held=.25,weight=.25,why='x'),P()),('賣0050',slv(action='sell',held=.5,why='0050 在季線下（-0.5%）'),P()),
('接近訊號',lambda s:s['systems']['txLong'].update(near=['外資 z +1.21，接近進場線 +1.5']),P()),('美國帳戶買',pend('enter',W,'soxLong'),P(us=300000)),('美國帳戶抱',lambda s:s['systems']['soxLong'].update(pos={'entryDate':'2026-12-10','entry':9000.0,'stop':8300.0,'atr0':500}),P(us=300000)),
('濾網擋住',lambda s:s['usFilter'].update(spx20=-.061,skip=True),P()),('惡意文字',both(pend('enter',X),lambda s:s['systems']['txLong'].update(near=[X])),P()),('美國買EWT',lambda s:s['sleeves']['us'].update(action='buy',weight=.21,why='0050 在季線上（+3.2%）'),P(us=300000,px=39000)),('剛進場沒有K線',None,P(date='2026-12-18',px=38600))]
async def main2():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for i,(n,f,pr) in enumerate(SC):
            s=mod(f) if f else S
            p=await page(b,world(s,pr),w=360)
            t=await p.evaluate("""()=>({lv:hero.dataset.lv,h:vHead.textContent,s:vSub.textContent,st:[...document.querySelectorAll('#vSteps li')].map(x=>x.innerText.replace(/\\n/g,' | ')),r:[...document.querySelectorAll('#pos .rules li')].map(x=>x.innerText.replace(/\\n/g,' | ')),pnl:document.querySelector('#pos .big')?.textContent,sub:[...document.querySelectorAll('#pos>p')].map(x=>x.textContent).join(' ／ '),box:document.querySelector('#sig .box')?.innerText.replace(/\\n/g,' | '),us:usToday.hidden?'':usBox.innerText.replace(/\\n/g,' | '),img:document.querySelectorAll('img').length})""")
            print(f"\n### {n} [{t['lv']}] {t['h']}\n   {t['s']}"); [print('   步驟',x) for x in t['st']]
            if t['r']: print('   部位',t['sub'],t['pnl']); [print('     -',x) for x in t['r']]
            if n in('濾網擋住','空手沒訊號'): print('   ',t['box'])
            if t['us']: print('   美國',t['us'])
            o=await over(p)
            if o or p.errs or t['img']: print('   !!!',o,p.errs,t['img'])
            await p.screenshot(path=f'/tmp/s{i:02d}.png'); await p.context.close()
        await b.close()
if __name__=='__main__': asyncio.run(main2())
