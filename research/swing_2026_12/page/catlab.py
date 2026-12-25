"""小季的測試工具（要 playwright 和 Chrome；圖存在 /tmp）。改了 cat_*.js 之後用。
    python catlab.py clo all 250 8 calm      # 衣服總覽：all 或 hoodie,shark；格子寬、一列幾格、表情
    python catlab.py act flick,nod 12 200    # 動作拆成 12 格；格子寬、衣服
    python catlab.py food                    # 每種點心拿在手上的樣子
    python catlab.py face                    # 臉的特寫：35 種轉頭角度＋眨眼，看有沒有變形
    python catlab.py hand                    # 手的特寫：每種表情和幾個動作
    python catlab.py jump                    # 亂切表情和動作 8 分鐘，列出一格之內移動最大的地方
    python catlab.py monkey 200              # 整頁亂點 200 下 × 4 種日期和螢幕，找錯誤（先跑 build.py）
"""
import sys,asyncio,json,random,base64,os
from playwright.async_api import async_playwright
H=os.path.dirname(os.path.abspath(__file__)); rd=lambda f:open(os.path.join(H,f),encoding='utf-8').read(); LAB=f'/tmp/catlab_{os.getpid()}.html'
def lab():
    js=rd('cat_rig.js')+'\nconst {CLO,WEAR,MOODS,ACT,PROPS,catMake}=(()=>{\n'+rd('cat_art.js')+rd('cat_cloth.js')+rd('cat_move.js')+'return{CLO,WEAR,MOODS,ACT,PROPS,catMake}})();\nwindow.X={KR,catMake,CLO,WEAR,MOODS,ACT,PROPS};'
    open(LAB,'w',encoding='utf-8').write('<!DOCTYPE html><meta charset="utf-8"><canvas id="c"></canvas><script>\n'+js+'</script>')
SNAP='''({size,cols,items})=>{const {KR,catMake}=X,c=document.getElementById('c'),out=document.createElement('canvas'),w=size,h=Math.round(size*KR.VH/KR.VW),errs=[];out.width=w*cols;out.height=h*Math.ceil(items.length/cols);const o=out.getContext('2d');o.fillStyle='#7a2437';o.fillRect(0,0,out.width,out.height);const R=catMake(c);R.size(w,1);
items.forEach(([t,js],i)=>{try{new Function('R','X',js)(R,X);R.draw();o.drawImage(c,(i%cols)*w,Math.floor(i/cols)*h);o.fillStyle='#fff';o.font='15px sans-serif';o.fillText(t,(i%cols)*w+8,Math.floor(i/cols)*h+18)}catch(e){errs.push(t+': '+e.stack)}});return[out.toDataURL('image/png'),errs]}'''
# 特寫：cell＝要看的範圍（圖的座標 x,y,寬,高），W＝整張畫布的寬
CLOSE='''({W,cols,cell,items})=>{const {KR,catMake}=X,c=document.getElementById('c'),R=catMake(c);R.size(W,1);const K=W/KR.VW,out=document.createElement('canvas'),[cx,cy,cw,ch]=cell,errs=[];out.width=cols*cw*K;out.height=Math.ceil(items.length/cols)*ch*K;const o=out.getContext('2d');o.fillStyle='#8fb7ff';o.fillRect(0,0,out.width,out.height);
items.forEach(([t,js],i)=>{try{new Function('R','X',js)(R,X);R.draw();const x=(i%cols)*cw*K,y=Math.floor(i/cols)*ch*K;o.save();o.beginPath();o.rect(x,y,cw*K,ch*K);o.clip();o.drawImage(c,x-(cx-KR.VX)*K,y-(cy-KR.VY)*K);o.restore();o.fillStyle='#123';o.font='13px sans-serif';o.fillText(t,x+5,y+14)}catch(e){errs.push(t+': '+e.stack)}});return[out.toDataURL('image/png'),errs]}'''
async def close(items,cols,W,cell,out='/tmp/catlab.png'):
    r=await ev(CLOSE,dict(items=items,cols=cols,W=W,cell=cell)); open(out,'wb').write(base64.b64decode(r[0].split(',')[1])); print(out,r[1] or '沒有錯誤')
RUN=lambda n:f'for(let i=0;i<{n};i++)R.frame(1/60);'
JUMP='''()=>{const {catMake,CLO,MOODS,ACT,PROPS}=X,R=catMake(document.getElementById('c'));R.size(152,1);const ms=Object.keys(MOODS),as=Object.keys(ACT);let seed=11;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647,pk=a=>a[Math.floor(rnd()*a.length)];R.wear(CLO.hoodie,{});
const pts=()=>{const i=R.info(),j=R.J,o={'頭':[i.NX,i.NY],'左手':[j.L.wx,j.L.wy],'右手':[j.R.wx,j.R.wy]};R.TN.forEach((n,k)=>{if(k)o['尾巴'+k]=[n.x,n.y]});R.nodes.forEach((n,k)=>o['頭髮'+k]=[n.px,n.py]);return o},worst={};let last=null,ev=[],next=0,nan=0;
for(let f=0;f<28800;f++){if(f>=next){next=f+20+Math.floor(rnd()*80);const r=rnd();let e;if(r<.5){e='表情 '+pk(ms);R.setMood(e.slice(3))}else if(r<.93){e='動作 '+pk(as);R.setAct(e.slice(3),{food:pk(Object.keys(PROPS))})}else{e=r<.96?'收起':'出來';R.peek(r<.96?1:0)}ev.push(e);if(ev.length>3)ev.shift()}
R.frame(1/60);const p=pts();if(last)for(const k in p){const b=last[k];if(!b)continue;const d=Math.hypot(p[k][0]-b[0],p[k][1]-b[1]),g=k.replace(/\\d+/,'');if(!(d>=0)){nan++;continue}if(!(worst[g]?.[0]>=d))worst[g]=[+d.toFixed(1),ev.join(' → ')]}last=p}return{worst,nan}}'''
async def chrome(pw): return await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
async def ev(js,arg=None):
    lab()
    async with async_playwright() as pw:
        b=await chrome(pw); p=await b.new_page(); p.on('pageerror',lambda e:print('錯誤',e)); await p.goto('file://'+LAB); r=await p.evaluate(js,arg); await b.close(); return r
async def snap(items,size,cols,out='/tmp/catlab.png'):
    r=await ev(SNAP,dict(items=items,size=size,cols=cols)); open(out,'wb').write(base64.b64decode(r[0].split(',')[1])); print(out,r[1] or '沒有錯誤')
async def monkey(n):
    from shot import page,world,over
    async with async_playwright() as pw:
        b=await chrome(pw); seen=set(); bad=0
        for seed,w,now in ((1,390,'2026-12-25T10:20:00+08:00'),(2,430,'2026-12-25T21:20:00+08:00'),(3,1280,'2027-03-22T18:02:00+08:00'),(4,760,'2027-07-10T03:00:00+08:00')):
            random.seed(seed); p=await page(b,world(),w=w,h=860,dark=True,now=now)
            for _ in range(n):
                r=random.random()
                if r<.72: await p.evaluate("r=>{const b=document.querySelectorAll('#ktBtn button');b[Math.floor(r*b.length)]?.click()}",random.random())
                elif r<.92:
                    x0,y0,W,T=await p.evaluate("(()=>{const b=document.getElementById('ktPat').getBoundingClientRect();return[b.x,b.y,b.width,b.height]})()"); x=x0+random.random()*W; y=y0+random.random()*T
                    if random.random()<.3: await p.mouse.move(x,y); await p.mouse.down(); await p.mouse.move(x+random.randint(-60,60),y+random.randint(-60,60),steps=3); await p.clock.run_for(120); await p.mouse.up()
                    else: await p.mouse.click(x,y)
                elif r<.96: await p.evaluate("t=>{const f=document.getElementById('ktForm');if(!f.hidden){document.getElementById('ktIn').value=t;f.requestSubmit()}}",random.choice(['50','跳舞','換衣服','你好','今天漲還是跌','我好累','說故事','換上恐龍裝','資料更新了嗎','下次休市']))
                else: await p.evaluate("y=>scrollBy(0,y)",random.choice([200,-200,60,-60]))
                await p.clock.run_for(random.choice([60,200,700,1600])); seen.add(await p.evaluate("document.getElementById('ktSay').textContent"))
            o=await over(p); bad+=len(p.errs)+(o>0); print(now[:16],w,'錯誤',p.errs[:4],'超出畫面',o); await p.context.close()
        w=[x for x in seen if any(k in x for k in ('undefined','NaN','|','[object'))]; print('不同的台詞',len(seen),'怪字',w[:5],'→','有問題' if bad or w else '通過'); await b.close()
def main(a):
    k=a[0] if a else ''; g=lambda i,d:a[i] if len(a)>i else d
    if k=='clo':
        import re
        ks=re.findall(r"^ (\w+):\{n:'[^']*',k:\d",rd('cat_cloth.js'),re.M) if g(1,'all')=='all' else a[1].split(',')
        return snap([[c,f"R.wear(X.CLO.{c},X.WEAR[X.CLO.{c}.set||'']);R.setMood('{g(4,'calm')}');"+RUN(120)] for c in ks],int(g(2,250)),int(g(3,8)))
    if k=='act':
        n=int(g(2,12)); it=[]
        for x in a[1].split(','):
            for i in range(n): it.append([f'{x} {i}' if not i else str(i),("R.wear(X.CLO.%s,{});R.setMood('calm');%sR.setAct('%s',{s:1});R.fr=0;"%(g(4,'hoodie'),RUN(90),x) if not i else '')+"const N=Math.round(X.ACT.%s.d*67/%d);for(let i=0;i<N;i++)R.frame(1/60);"%(x,n)])
        return snap(it,int(g(3,200)),n)
    if k=='food':
        import re
        return snap([[f,"R.wear(X.CLO.hoodie,{});R.setMood('eat');%sR.setAct('chew',{food:'%s'});%s"%(RUN(50),f,RUN(36))] for f in re.findall(r"'(\w+)'\]",re.search(r'SNACK=\[.*?\]\];',rd('cat_talk.js'),re.S).group(0))],300,7)
    if k=='face':
        z="R.wear(X.CLO.hoodie,{});R.setMood('calm');R.settle();Object.assign(R.P,{hx:%s,hy:%s,gx:%s,gy:%s});for(const k in R.G)R.G[k]=R.P[k];R.blink=[%s,%s];for(let i=0;i<60;i++)R.step(1/120);"
        it=[[f'左右 {a} 上下 {b}',z%(a,b,a*1.6,-b*1.6,0,0)] for b in (.35,.18,0,-.18,-.35) for a in (-.55,-.35,-.18,0,.18,.35,.55)]+[[f'眨眼 {b}',z%(0,0,0,0,b,b)] for b in (0,.2,.4,.55,.7,.8,1)]
        return close(it,7,700,(80,20,240,300))
    if k=='hand':
        import re
        ms=[m for m in re.findall(r"^ (\w+):\{f:",rd('cat_move.js'),re.M) if m!='sleep']
        it=[[m,f"R.wear(X.CLO.hoodie,{{}});R.setMood('{m}');"+RUN(150)] for m in ms]+[[a,f"R.setMood('calm');{RUN(60)}R.setAct('{a}',{{s:1}});"+RUN(n)] for a,n in (('wave',60),('heart',80),('clap',50),('salute',70),('maneki',60),('punch',30))]
        return close(it,8,760,(20,150,360,290))
    if k=='jump':
        async def j():
            r=await ev(JUMP); [print(k,*v) for k,v in r['worst'].items()]; print('算不出來的格數',r['nan'])
        return j()
    if k=='monkey': return monkey(int(g(1,200)))
    print(__doc__)
if __name__=='__main__':
    c=main(sys.argv[1:])
    if c: asyncio.run(c)
