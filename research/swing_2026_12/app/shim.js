/* App 版專用：頁面原本向 Claude 要資料（window.claude），這裡改成直接向 GitHub 要。app.js 完全不用改。
   live_events.json、live_eps.json 還沒有的話就當作沒有資料，有了會自動用。 */
(()=>{
const RAW='https://raw.githubusercontent.com/Asutoreya/taifex-15m/refs/heads/main/data/',A=window.AndroidApp,R=document.documentElement,docs={},subs={};let last=0,busy=null;
const st=()=>{const h=document.getElementById('hero');if(h)R.classList.toggle('past',h.getBoundingClientRect().bottom-22<=(parseFloat(R.style.getPropertyValue('--st'))||0)+2)};
window.__app={insets(t,b){R.style.setProperty('--st',t+'px');R.style.setProperty('--sb',b+'px');st()},night(n){R.dataset.theme=n?'dark':'light'}};
R.classList.add('app');__app.insets(A?A.top():0,A?A.bottom():0);if(A)__app.night(A.night());
let bl=null;const bars=()=>{const u=R.dataset.ui||R.dataset.theme,x=u!=='dark'&&(R.classList.contains('past')||!R.classList.contains('skdark'));if(x!==bl){bl=x;A?.bars(x)}};new MutationObserver(bars).observe(R,{attributes:true,attributeFilter:['data-ui','data-theme','class']});bars();   // 淺色主題的晚上，天空是深的 → 狀態列用白字
addEventListener('scroll',st,{passive:true});addEventListener('hashchange',()=>setTimeout(st,60));
addEventListener('DOMContentLoaded',()=>{if(!CSS.supports('color','light-dark(#fff,#000)')){const d=document.createElement('div');d.id='oldWv';d.textContent='這支手機的「Android System WebView」太舊，畫面會跑掉。請到 Play 商店更新「Android System WebView」和「Chrome」，再打開一次。';document.body.append(d)}});
const snap=d=>({exists:d!=null,data:()=>d,metadata:{fromCache:false}}),emit=p=>(subs[p]||[]).forEach(f=>f(snap(docs[p])));
const get=async n=>{const c=new AbortController(),t=setTimeout(()=>c.abort(),20000);try{const r=await fetch(RAW+n+'?t='+Math.floor(Date.now()/6e4),{cache:'no-store',signal:c.signal});if(r.status===404)return null;if(!r.ok)throw Error('HTTP '+r.status);return await r.json()}finally{clearTimeout(t)}};
const put=(p,d,k)=>{docs[p]=d;if(k)try{localStorage.setItem(k,JSON.stringify(d))}catch(e){}emit(p)};
const old=(p,k)=>{try{const d=JSON.parse(localStorage.getItem(k)||'null');if(d)docs[p]=d}catch(e){}};
old('live/signals','appSig');old('live/events','appEv');old('live/eps','appEps');            // 沒網路時先用上次抓到的
const pull=()=>busy||(busy=(async()=>{try{const d=await get('signals.json');if(!d?.systems||!d.tx)throw Error('資料不完整');delete d.log;delete d.push;for(const s of Object.values(d.systems))s.trades=(s.trades||[]).slice(-5);
  last=Date.now();put('live/signals',{data:d,syncedAt:new Date().toISOString()},'appSig');
  for(const [n,p,k,f] of [['live_events.json','live/events','appEv','checkedAt'],['live_eps.json','live/eps','appEps','eps']])try{const x=await get(n);if(x?.[f])put(p,x,k)}catch(e){}}finally{busy=null}})());
const quiet=()=>pull().catch(()=>{});
const db={doc:p=>({onSnapshot(f){(subs[p]=subs[p]||[]).push(f);if(docs[p]||p.includes('/users/'))setTimeout(()=>f(snap(docs[p])),0);return()=>{subs[p]=subs[p].filter(x=>x!==f)}},get:async()=>snap(docs[p]),set:async()=>{}})};   // 淨值、部位頁面自己已經存在手機裡（swing2）
window.claude={use:async n=>n==='db'?db:n==='user'?{isOwner:async()=>true,id:async()=>'me'}:n==='mcp'?{server:async()=>({fire_trigger:pull})}:null};
quiet();document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-last>3e5)quiet()});setInterval(()=>{if(!document.hidden)quiet()},9e5);
})();
