"""小季的回答檢查：每個「今天盤勢」的問題，在很多種資料狀態下都要講得出來（沒有 undefined、NaN）；問句要對到對的題目。"""
import asyncio,json,re,sys
from scen import *
h=open(HERE+'/index.html',encoding='utf-8').read(); i=h.rindex('}\n</script>'); open('/tmp/talk.html','w',encoding='utf-8').write(h[:i]+"window.__K={now(s,c){S=s;CAPS.TW=c;return NOW.map(([q,f])=>{try{return[q,f()]}catch(e){return[q,'!!! '+e.message]}})},teach(){return TEACH.map(([q,a])=>[q,typeof a==='function'?a():a])},m(t){const f=L=>L.find(([q,a,r])=>r&&new RegExp(r,'i').test(t));return[f(NOW)?.[0]||'',f(TEACH)?.[0]||'']}}\n"+h[i:])
ASK=['今晚有夜盤單嗎','夜盤單是什麼','現在幾倍','夜盤跌破怎麼辦','離暫停還多遠','要打 8 折嗎','行情差是什麼','今天有當沖單嗎','0050 可以買嗎','我可以買幾口','槓桿最多幾倍']
async def go():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); p=await b.new_page(); er=[]; p.on('pageerror',lambda e:er.append(str(e))); await p.goto('file:///tmp/talk.html'); await p.wait_for_timeout(300); n=bad=0; show={}
        for name,f,pr in SC:
            s=mod(f) if f else S
            for cap in(450000,3000000):
                for q,a in await p.evaluate("([s,c])=>__K.now(s,c)",[s,cap]):
                    n+=1
                    if not re.match(r'^[a-z+]+\|.+',a or '') or re.search(r'undefined|NaN|null|\[object|Infinity|!!!',a): bad+=1; print('不對',name,cap,q,a)
                    if q in('現在用幾倍？','離暫停還多遠？','今晚有夜盤單嗎？','我可以買多少？'): show.setdefault(q,{}).setdefault(re.sub(r'[\d,\.]+','#',a),a)
        print('回答',n,'次，不對',bad,'頁面錯誤',er); [print(q,*['\n   '+x for x in v.values()]) for q,v in show.items()]
        for t in ASK: print('問：',t,'→',await p.evaluate("t=>__K.m(t)",t))
        await b.close()
asyncio.run(go())
