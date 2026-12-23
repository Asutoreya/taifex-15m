import json,sys,asyncio,copy,os
HERE=os.path.dirname(os.path.abspath(__file__))
from playwright.async_api import async_playwright
S=json.load(open(HERE+'/../../../data/signals.json'))
MYP={"caps":{"TW":500000,"US":0},"myPos":{"date":"2026-12-10","dir":1,"mul":10,"px":39000,"qty":2,"etf":0,"mode":"half"}}
MOCK="""(()=>{const W=__W__;window.__w=[];const sn=(e,d)=>({exists:e,data:()=>d,metadata:{fromCache:false}});
const db={doc:p=>({set:async d=>{window.__w.push([p,d])},get:async()=>sn(p in W,W[p]),onSnapshot:(f)=>{setTimeout(()=>f(sn(p in W,W[p])),30);return()=>{}}})};
window.claude={use:async n=>n==='db'?db:n==='user'?{isOwner:async()=>true,id:async()=>'u1'}:null};})()"""
async def page(b,world,w=390,h=844,dark=False,hash_='',now=None):
    c=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1.5,color_scheme='dark' if dark else 'light',timezone_id='Asia/Taipei',locale='zh-TW')
    p=await c.new_page(); p.errs=[]
    p.on('pageerror',lambda e:p.errs.append(str(e))); p.on('console',lambda m:p.errs.append(m.text) if m.type=='error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
    await p.clock.install(time=__import__('datetime').datetime.fromisoformat(now or S['tx']['date']+'T20:00:00+08:00'))
    await p.add_init_script(MOCK.replace('__W__',json.dumps(world)))
    await p.goto('file://'+HERE+'/index.html'+hash_); await p.clock.run_for(1500); await p.wait_for_timeout(250)
    return p
def world(sig=None,prefs=MYP):
    w={'live/signals':{'data':{**(sig or S),'updated':'2027-01-01T00:00:00Z'}}}
    if prefs is not None: w['data/users/u1/prefs']=prefs
    return w
async def over(p): return await p.evaluate("document.documentElement.scrollWidth-innerWidth")
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for nm,kw in (('a_today',{}),('b_rules',dict(hash_='#rules')),('c_results',dict(hash_='#results')),('d_wide',dict(w=1200,h=900)),('e_dark',dict(dark=True))):
            p=await page(b,world(),**kw); await p.screenshot(path=f'/tmp/{nm}.png',full_page=True); print(nm,await over(p),p.errs)
        await b.close()
if __name__=='__main__': asyncio.run(main())
