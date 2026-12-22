{
const BT=__BT__;
let S=__SNAP__,SYNC=__SYNC__,OWN=false;
const TRIG='trig_019GEWUPbDeRevsCGeo3x1ZP';
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f0=x=>Math.round(+x).toLocaleString('en-US');
const sg=(x,d=2)=>(x<0?'−':'+')+Math.abs(+x).toFixed(d);
const pc=(x,d=1)=>sg(x,d)+'%';
const yuan=x=>(x<0?'−':'+')+f0(Math.abs(x))+' 元';
const wan=x=>{const v=Math.abs(x)/1e4;return v>=100?f0(v):String(Math.round(v*10)/10)};
const pad=n=>String(n).padStart(2,'0');
const ymd=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const pd=s=>{const [y,m,d]=String(s).split('-').map(Number);return new Date(y,m-1,d)};
const addD=(s,n)=>{const d=pd(s);d.setDate(d.getDate()+n);return ymd(d)};
const wk=s=>'日一二三四五六'[pd(s).getDay()];
const nextWd=s=>{let d=addD(s,1);while([0,6].includes(pd(d).getDay()))d=addD(d,1);return d};
const md=s=>s?+String(s).slice(5,7)+'/'+ +String(s).slice(8,10):'—';
const now=()=>{const d=new Date();return new Date(d.getTime()+(d.getTimezoneOffset()+480)*6e4)};   // 一律用台北時間（看的人在日本也一樣）
const today=()=>ymd(now());
const num=s=>+String(s).replace(/[^\d.]/g,'')||0;
const LEV=2.5,RISK=.15;
const MAXLEV=()=>S.maxLev||3,szL=(L,k)=>Math.min(L*k,MAXLEV()),NIGHTK=()=>S.postNightK??.5;   // 多單總槓桿上限 3 倍；空單夜盤緊急停損＝停損＋0.5 ATR（2026/12/20 起）

/* ---------- 個人設定（只存在自己的帳號底下） ---------- */
const CAPS={TW:400000,US:0};let MY=null,save=()=>{},editing=false,loaded=false;
const keep=()=>{try{localStorage.setItem('swing2',JSON.stringify({caps:CAPS,myPos:MY}))}catch(e){}save()};
function take(d){if(!d)return;if(d.caps)for(const k of ['TW','US'])if(Number.isFinite(+d.caps[k])&&(+d.caps[k]>0||k==='US'))CAPS[k]=+d.caps[k];
  if('myPos' in d){const m=d.myPos;MY=m&&+m.px>0&&m.date?{dir:+m.dir<0?-1:1,mul:+m.mul||10,qty:Math.max(0,+m.qty||0),px:+m.px,date:String(m.date),etf:Math.max(0,+m.etf||0),avg:Math.max(0,+m.avg||0),mode:m.mode||'own'}:null}}
try{take(JSON.parse(localStorage.getItem('swing2')||'null'))}catch(e){}
const showCaps=()=>{for(const k of ['TW','US'])if(document.activeElement!==$('cap'+k))$('cap'+k).value=f0(CAPS[k])};

/* ---------- 口數：和 tools/swing.py 的 lev_cap、split 一樣 ---------- */
const levCap=(p,a,l=LEV,r=RISK)=>a?Math.min(l,r/(2*a/p)):l;
function split(C,p,L){const one=p*10,q=Math.floor(C*L/one+1e-9),cash=Math.max(0,C*.9-q*one*.1);let e=Math.min((C*L-q*one)/2,cash);e=e>=10000?Math.round(e/1000)*1000:0;return{q,e,lev:C?(q*one+2*e)/C:0}}
const lots=s=>[s.q?`微台 <b class="nw">${f0(s.q)} 口</b>`:'',s.e?`正2 <b class="nw">約 ${wan(s.e)} 萬元</b>`:''].filter(Boolean).join('＋')||'資金太少，買不到';
const POSTK=()=>S.postK||1.25,shortQ=(C,p,a)=>Math.floor(C*levCap(p,a)*POSTK()/(p*10)+1e-9);
const shortTxt=()=>{const q=shortQ(CAPS.TW,S.tx.close,S.tx.atr);return q?`微台 <b class="nw">${f0(q)} 口</b>`:`00632R <b class="nw">約 ${wan(CAPS.TW)} 萬元</b>（不夠 1 口微台）`};
function retailQ(){const C=CAPS.TW,p=S.tx.close,a=S.tx.atr;let q=Math.floor(C*levCap(p,a,1.25,.075)/(p*10));if(!q&&2*a*10<=.15*C)q=1;return q}

/* ---------- 這個金額，每種情況買多少、放空多少（算法和下單步驟同一套） ---------- */
function planHtml(){const C=CAPS.TW,p=S.tx.close,a=S.tx.atr,L=levCap(p,a),f=S.usFilter||{},ps=S.postShort,e=S.etf,tw=S.sleeves?.tw,cur=f.skip?'skip':f.boost?'boost':f.half?'half':'full';
  const st=l=>`約 ${l.toFixed(1)} 倍，碰一次停損約虧 ${wan(l*C*2*a/p)} 萬元（${(l*200*a/p).toFixed(0)}%）`,row=(n,q,w,tag)=>`<li${tag?' class="on"':''}><b>${n}${tag?`<span class="pill ok">${tag}</span>`:''}</b><span class="q">${q}</span><small>${w}</small></li>`,ul=(h,r)=>`<div><h3>${h}</h3><ul class="plan">${r.join('')}</ul></div>`;
  const lg=(n,k,key,w)=>{const s=split(C,p,szL(L,k));return row(n,lots(s),`${w}。${s.q||s.e?st(s.lev):''}`,cur===key?'有訊號就買這個':'')};
  const long=[lg('全倉',1,'full','台指在 200 日線上，費半離 200 日線 +10% 以上'),lg('半倉',.5,'half','台指在 200 日線下，或費半離 200 日線不到 +10%'),lg('VIX 加大',1.5,'boost','VIX 25 以上，而且台指在季線和 200 日線上'),row('不買','0','標普 500 二十天跌超過 5%，有訊號也不進場',cur==='skip'?'現在有訊號也不買':'')];
  const q=shortQ(C,p,a),rq=retailQ(),pt={pending:'下一個開盤要做',hold:'規則正在放空',cover:'下一個開盤回補'}[ps?.status]||'';
  const sh=[row('放空 2 天',shortTxt(),`外資期貨 z ≤ −1.5，規則的多單出場，同一個開盤放空。${st(q?q*p*10/C:1)}`,pt),row('美國散戶放空',rq?`微台 <b class="nw">${f0(rq)} 口</b>`:'不夠 1 口，不做',`美國散戶 z ≥ +1.5，而且台指在季線下。${rq?st(rq*p*10/C):''}`,S.systems?.txShort?.pos?'規則正在放空':'')];
  const w=tw?.weightIf??0,on=+tw?.held>0,et=e&&tw?ul('沒有台指部位時',[row('0050',e.above||on?`約 <b class="nw">${wan(C*(on?tw.held:w))} 萬元</b>`:'先不買',`0050 收盤在季線上才買，隔天 09:00 買帳戶的 ${Math.round((on?tw.held:w)*100)}%。${e.above?'':`現在在季線下，放現金。站上季線的話約買 ${wan(C*w)} 萬元`}`,on?'規則正抱著':'')]):'';
  const us=CAPS.US>0?ul('美國帳戶',[row('USD（費半兩倍）',`約 <b class="nw">${wan(CAPS.US)} 萬元</b>`,'外資期貨 z ≥ +1.5，或美國散戶 z ≤ −1.5。全部買，美股開盤下單')]):'';
  return `<div class="two">${ul('做多：外資轉多，隔天 08:45 買',long)}<div>${ul('放空',sh)}${et}${us}</div></div><p class="sm mut" style="margin-top:10px">停損設在成交價的 ${f0(2*a)} 點外（多單在下面、空單在上面）。正2＝00631L，09:00 開盤買。用 ${md(S.tx.date)} 收盤和波動算，每天會變；要下單那天以最上面那句話為準。${evItems().length&&!evOld()?'<b>現在有突發消息，倍數可能要再減，看下面那張卡。</b>':''}</p>`}

/* ---------- 日期 ---------- */
function whenOf(sig,retail,us){const ex=nextWd(retail?addD(sig,3):sig),t=today(),d=ex===t?(us?'今晚':'今天'):ex===nextWd(t)?(us?'明晚':ex===addD(t,1)?'明天':`${md(ex)}（${wk(ex)}）`):`${md(ex)}（${wk(ex)}）`;return{ex,past:ex<t,day:d}}
const mins=()=>now().getHours()*60+now().getMinutes();
function expTW(){let e=today();if([0,6].includes(now().getDay())||mins()<1050)e=addD(e,-1);while([0,6].includes(pd(e).getDay()))e=addD(e,-1);return e}   // 台股資料：17:30 以後算今天
function expUS(){let e=addD(today(),-1);if(mins()<370)e=addD(e,-1);while([0,6].includes(pd(e).getDay()))e=addD(e,-1);return e}   // 美股收盤：台北 06:10 以後算昨天的美股
function stale(){const e=expTW();return S.tx.date<e?e:null}
function usOpen(d){const y=+d.slice(0,4),sun=(m,n)=>{const x=new Date(y,m-1,1);x.setDate(1+(7-x.getDay())%7+7*(n-1));return ymd(x)};return d>=sun(3,2)&&d<sun(11,1)?'21:30':'22:30'}
const usDay=s=>{const x=nextWd(s);return{d:x,t:usOpen(x),txt:`${x===today()?'今晚':x===nextWd(today())&&x===addD(today(),1)?'明晚':`${md(x)}（${wk(x)}）晚上`} ${usOpen(x)}`}};
const twDay=s=>{const x=nextWd(s);return x===today()?'今天':x===addD(today(),1)?'明天':`${md(x)}（${wk(x)}）`};
const stamp=s=>{if(!s)return'—';let d=new Date(s);d=new Date(d.getTime()+(d.getTimezoneOffset()+480)*6e4);return isNaN(d)?String(s).slice(5,16).replace('T',' '):`${d.getMonth()+1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`};
function dates(){const e=expTW(),u=expUS(),R=[],late=(d,x)=>d&&d<x?` <b class="neg">晚了，應有 ${md(x)}</b>`:'';
  R.push(['台指收盤',`${md(S.tx.date)}（${wk(S.tx.date)}）${late(S.tx.date,e)}`],['外資期貨 z',`${md(S.foreign?.date)}${late(S.foreign?.date,e)}`],['外資選擇權 z',`${md(S.optForeign?.date)}${late(S.optForeign?.date,e)}`]);
  R.push(['費半收盤',`${md(S.sox?.date)} 美股${late(S.sox?.date,u)}`],['美股濾網',`${md(S.usFilter?.usDate)} 美股（看訊號日前一晚）`],['VIX',`${md(S.usFilter?.vixDate)} 美股`],['0050',`${md(S.etf?.date)}${late(S.etf?.date,e)}`],['美國散戶 z',`${md(S.retail?.report)} 的部位，${md(S.retail?.release)} 公布`]);
  if(S.fair?.date)R.push(['公道價',md(S.fair.date)]);if(evAt())R.push(['突發消息檢查',`${stamp(EV.checkedAt)}${evOld()?' <b class="neg">晚了</b>':''}`]);
  return{rows:R,bad:R.filter(r=>/晚了/.test(r[1])).map(r=>r[0])}}
function mkHtml(){const L=S.systems?.txLong||{},X=S.systems?.soxLong||{},H=S.systems?.txShort||{},ps=S.postShort,z=S.foreign?.z,c=S.tx.close,x=S.sox?.close,blk=[];
  const row=(k,v,w)=>`<li><div class="c">${k}</div><div class="a">${v}</div>${w?`<div class="w">${w}</div>`:''}</li>`,TW='日盤 08:45–13:45',US=`台北 ${usOpen(today())}–${usOpen(today())==='22:30'?'05:00':'04:00'}`;
  // 台指
  let st,r=[];const p=L.pos,pe=L.pending;
  if(p){st=`抱多單：${md(p.entryDate)} 進場 ${f0(p.entry)}${p.size<1?'（半倉）':p.size>1?'（VIX 加大）':''}，現在 ${f0(c)}（${pc((c/p.entry-1)*100)}）`;
    r.push(row(`日盤盤中跌到 <b class="num">${f0(p.stop)}</b>`,`馬上賣（${TW}；正2 只能 09:00–13:30 賣）`,'停損只看日盤：夜盤跌破不用動，隔天 08:45 開盤還在停損外才賣'));
    r.push(row(`外資期貨 z ≤ −1.5（現在 ${sg(z)}）`,pe?.action==='exit'?`<b>${twDay(S.tx.date)} 08:45 賣出</b>，同一開盤放空 2 天`:'隔天 08:45 賣出，同一開盤放空 2 天'));
    if(pe&&['topup','add'].includes(pe.action))r.push(row(pe.action==='topup'?'半倉補滿條件到了':'補口數條件到了',`<b>${twDay(S.tx.date)} 08:45 補</b>`));}
  else if(pe?.action==='enter'){st=`空手，<b>${twDay(S.tx.date)} 要進場</b>`;r.push(row(esc(pe.why),`<b>${twDay(S.tx.date)} 08:45 買微台、09:00 買正2</b>`))}
  else if(ps&&['pending','hold','cover'].includes(ps.status)){st=ps.status==='pending'?`<b>${twDay(S.tx.date)} 08:45 放空 2 天</b>`:`放空 2 天中：${md(ps.entryDate)} 進場 ${f0(ps.entry)}`;
    if(ps.stop)r.push(row(`日盤盤中漲到 <b class="num">${f0(ps.stop)}</b>`,`馬上回補（${TW}）`,`夜盤漲過這裡先不用動，隔天 08:45 開盤還在停損外才回補${ps.nightStop?'；漲到下面的緊急停損才在夜盤回補':''}`));if(ps.nightStop)r.push(row(`夜盤漲到 <b class="num">${f0(ps.nightStop)}</b>`,'夜盤就回補（緊急停損，夜盤 15:00–05:00）'));r.push(row('第 2 個交易日收盤',ps.status==='cover'?`<b>${twDay(S.tx.date)} 08:45 回補</b>`:'隔天 08:45 回補'))}
  else if(H.pos){st=`抱空單：${md(H.pos.entryDate)} 進場 ${f0(H.pos.entry)}`;r.push(row(`日盤盤中漲到 <b class="num">${f0(H.pos.stop)}</b>`,`馬上回補（${TW}）`),row('外資期貨 z ≥ +1.5 或美國散戶 z ≤ −1.5','下一個 08:45 回補'))}
  else{st='空手';r.push(row(`外資期貨 z ≥ +1.5（現在 ${sg(z)}），或選擇權 z ≥ +1.5 且在季線上`,'隔天 08:45 買微台、09:00 買正2'))}
  blk.push(`<div><h3>台指</h3><p class="sm">${st}</p><ul class="rules">${r.join('')}</ul></div>`);
  // 費半
  r=[];const q=X.pos,qe=X.pending,ex=q&&qe?.action==='exit',en=!q&&qe?.action==='enter';
  if(q){st=`抱 USD：${md(q.entryDate)} 進場，費半 ${f0(q.entry)}，現在 ${f0(x)}（${pc((x/q.entry-1)*100)}）`;
    r.push(row(`費半盤中跌到 <b class="num">${f0(q.stop)}</b>`,`馬上賣 USD（美股盤中，${US}）`));
    r.push(row(`外資期貨 z ≤ −1.5（現在 ${sg(z)}）`,ex?`<b>${usDay(qe.signalDate).txt} 美股開盤賣</b>`:'訊號隔天晚上美股開盤賣，不放空'))}
  else if(en){const w=usDay(/散戶/.test(qe.why)?addD(qe.signalDate,3):qe.signalDate);st=`空手，<b>${w.txt} 美股開盤要買</b>`;r.push(row(esc(qe.why),`<b>${w.txt} 美股開盤買 USD</b>`))}
  else{st='空手';r.push(row(`外資期貨 z ≥ +1.5（現在 ${sg(z)}）`,`訊號隔天晚上 ${usOpen(today())} 美股開盤買 USD`),row(`美國散戶 z ≤ −1.5（現在 ${sg(S.retail?.z)}）`,`週五公布，下週一晚上 ${usOpen(today())} 買`))}
  blk.push(`<div><h3>費半（USD）</h3><p class="sm">${st}</p><ul class="rules">${r.join('')}</ul></div>`);
  return blk.join('')+`<p class="sm mut">這是規則的部位，從 2026/6 連續算下來；你自己的單看「我的部位」。時間都是台北時間（日本快 1 小時）。美股開盤冬天 22:30、夏天 21:30。</p>`}


/* ---------- 我的部位 ---------- */
function calc(){const m=MY;if(!m)return null;
  const B=(S.txBars||[]).map(b=>({d:b[0],h:+b[1],l:+b[2],c:+b[3],a:+b[4]||0}));if(!B.length)return null;
  const side=m.dir,post=m.mode==='post2',rp=side>0&&m.mode!=='own'&&S.systems?.txLong?.pos,same=!!rp&&rp.entryDate===m.date;
  const prior=B.filter(b=>b.d<=m.date).pop()||B[0],before=B.filter(b=>b.d<m.date).pop()||prior;
  const a0=same?+rp.atr0:post?before.a:prior.a||S.tx.atr,stop0=m.px-side*2*a0,first=same||post;   // 照規則開盤進場的單，當天就算；其他的從隔天開始（和手機推播一樣）
  let stop=stop0,ext=m.px,hit=null;const rows=[];
  for(const b of B.filter(b=>b.d>=m.date)){const d0=b.d===m.date,live=!d0||first,prev=stop;
    if(live&&(side>0?b.l<=stop:b.h>=stop)){hit=b;rows.push({...b,stop,hit:true,moved:0});break}
    if(live&&!post&&b.a){ext=side>0?Math.max(ext,b.h):Math.min(ext,b.l);const t=ext-side*3*b.a;stop=side>0?Math.max(stop,t):Math.min(stop,t)}
    rows.push({...b,stop,moved:stop-prev,hit:false})}
  const px=S.tx.close,atr=S.tx.atr,u=m.mul*m.qty,C=CAPS.TW,k=side>0?2:1;
  const co=m.avg||m.px,val=p=>m.etf*(1+k*side*(p/co-1)),pnlAt=p=>(p-co)*side*u+val(p)-m.etf,px1=hit?stop:px;
  const expo=p=>u*p+k*val(p),c={m,side,post,a0,stop0,stop,ext,hit,rows,px,atr,u,C,val,pnlAt,pnl:pnlAt(px1),atStop:pnlAt(stop),R:(px1-m.px)*side/(2*a0),dist:(px-stop)*side,eff:C?expo(px)/C:0,days:rows.length};
  c.near=!hit&&c.dist<.5*atr;c.nstop=side<0&&!hit?stop+NIGHTK()*(post?a0:atr):null;   // 放空 2 天：緊急停損固定＝進場價＋2.5×進場時 ATR（同 signals.py）
  const z=S.foreign?.z,zu=S.retail?.z;
  c.zx=z!=null&&(side>0?z<=-1.5:z>=1.5);c.zn=z!=null&&!c.zx&&(side>0?z<=-1:z>=1);c.ux=m.mode==='retail'&&zu!=null&&zu<=-1.5&&S.retail.release>=m.date;
  c.cover=post&&!hit&&c.days>=2;
  if(side>0&&!hit&&(m.mode==='half'||m.mode==='full'||m.mode==='boost')){const L=levCap(m.px,a0);c.full=L;c.target=szL(L,m.mode==='half'?.5:m.mode==='boost'?1.5:1);
    if(m.mode==='half'){c.topP=m.px+2*a0;c.topStop=stop>=m.px;c.topClose=px>=c.topP;c.top=c.topStop&&c.topClose&&!c.zx}
    const T=c.target*.9,w=u+k*val(px)/px;                        // 收盤漲到 P 時：槓桿＝w×P ÷（C＋w×(P−px)）
    c.low=c.eff<T;c.add=!c.top&&!c.zx&&c.low&&px>m.px;
    c.addP=c.low?m.px:T>1.0001&&w?Math.max(m.px,T*(w*px-C)/(w*(T-1))):null;
    c.to=(L2,P=px)=>{const s=split(C+pnlAt(P)-pnlAt(px),P,L2),now=val(P),dq=s.q-u/10,de=s.e-now;const b=[];if(dq>0)b.push(`再買微台 <b class="nw">${f0(dq)} 口</b>`);if(de>=10000)b.push(`再買正2 <b class="nw">約 ${wan(de)} 萬元</b>`);if(dq>0&&de<=-10000)b.push(`賣掉正2 約 ${wan(de)} 萬元`);return{s,buy:b.join('、')||'已經夠了，不用買'}}}
  return c}
const UNIT={10:'微台',50:'小台',200:'大台'};
const posName=c=>`${[c.m.qty?`${UNIT[c.m.mul]||'台指'} ${f0(c.m.qty)} 口`:'',c.m.etf?`${c.side>0?'正2':'反1'} ${wan(c.m.etf)} 萬元`:''].filter(Boolean).join('＋')}`;
const MODES={1:[['half','照規則的多單・半倉'],['full','照規則的多單・全倉'],['boost','照規則的多單・VIX 加大'],['own','自己另外下的單（不補倉）']],'-1':[['post2','放空 2 天'],['retail','美國散戶訊號的空單'],['own','自己另外下的單']]};
const modeName=m=>({half:'半倉，之後可以補滿',full:'全倉',boost:'VIX 加大（1.5 倍，最多 3 倍）',own:'自己另外下的單',post2:'放空 2 天',retail:'美國散戶訊號'}[m]||'');

/* ---------- 突發消息：只管倍數，不管方向（live/events，每天 17:41 由排程寫入） ---------- */
let EV=null;const EVMAX=15;                               // 跳空一次最多虧帳戶的 15%
const evAt=()=>{const t=Date.parse(EV?.checkedAt);return isNaN(t)?0:t},evOld=()=>!evAt()||Date.now()-evAt()>54*36e5;   // 週五到週日隔 48 小時
const evItems=()=>(Array.isArray(EV?.items)?EV.items:[]).map(x=>({...x,up:Math.min(10,Math.max(0,+x?.up||0)),dn:Math.min(10,Math.max(0,+x?.dn||0))})).filter(x=>x.up||x.dn);
function evPos(){const c=calc(),p=S.tx.close,a=S.tx.atr,C=CAPS.TW,T=S.systems?.txLong||{},H=S.systems?.txShort||{},ps=S.postShort,pe=T.pending?.action,he=H.pending?.action;
  if(c)return c.hit||!C?null:{mine:true,who:'你的部位',side:c.side,lev:c.eff,c};
  if(pe==='enter')return{plan:true,who:'規則要進場的多單',side:1,lev:split(C,p,szL(levCap(p,a),S.usFilter?.size||1)).lev};
  if(ps&&['pending','hold'].includes(ps.status)){const q=shortQ(C,p,a);return{plan:ps.status==='pending',who:'規則的放空 2 天',side:-1,lev:q?q*p*10/C:1}}
  if(T.pos&&pe!=='exit'&&T.lev)return{who:'規則的多單',side:1,lev:+T.lev.eff};
  if(he==='enter'||H.pos&&he!=='exit')return{plan:he==='enter',who:'規則的空單',side:-1,lev:retailQ()*p*10/C};
  return null}
function evAct(){const P=evPos();if(!P||evOld())return null;let g=0,it=null;for(const x of evItems()){const v=P.side>0?x.dn:x.up;if(v>g){g=v;it=x}}
  if(!it)return null;const cap=EVMAX/g,C=CAPS.TW,p=S.tx.close,m=P.mine?P.c.m:null,n=Math.floor(C*cap/((m?m.mul:10)*p)+1e-9),unit=UNIT[m?m.mul:10]||'台指',alt=P.side>0?['正2',2]:['00632R',1],e=Math.round(C*Math.min(cap/alt[1],1)/1e3)*1e3;
  return{P,g,it,cap,n,alt:alt[0],need:P.lev*g>EVMAX+.05,plan:P.side>0?lots(split(C,p,cap)):n?`微台 <b class="nw">${f0(n)} 口</b>`:`00632R <b class="nw">約 ${wan(e)} 萬元</b>`,keep:n>0?`${unit}最多留 <b class="nw">${f0(n)} 口</b>${m?.etf?`，${P.side>0?'正2':'反1'}先賣掉`:''}`:`${unit} 1 口就太大，改用 ${alt[0]} <b class="nw">約 ${wan(e)} 萬元</b>`}}
function evHtml(){const P=evPos(),A=evAct(),I=evItems(),h=[],box=(k,b,s='')=>h.push(`<div class="box ${k}"><b>${b}</b>${s?`<br><span class="sm">${s}</span>`:''}</div>`);
  if(!evAt())box('y','還沒有檢查結果','每天 17:41 會自動查一次。');
  else if(evOld())box('y',`檢查停在 ${stamp(EV.checkedAt)}，已經過期`,'不要當成沒事，先自己看一下新聞。');
  else if(A?.need)box('r',`要減倍數，方向不變：${esc(P.who)}最多 ${A.cap.toFixed(1)} 倍`,`現在 ${P.lev.toFixed(1)} 倍，「${esc(A.it.title)}」${P.side>0?'往下':'往上'}跳 ${A.g}% 就會虧掉帳戶的 ${(P.lev*A.g).toFixed(0)}%。${P.mine?A.keep:'照這個帳戶，只做'+A.plan}。`);
  else if(I.length)box('g',P?'不用減倍數':'沒有台指部位，不用動作',P?`有 ${I.length} 件要留意，但${esc(P.who)} ${P.lev.toFixed(1)} 倍，跳一次最多約虧 ${(P.lev*(A?.g||0)).toFixed(0)}%。`:`有 ${I.length} 件要留意。之後進場的倍數不要超過下面寫的上限。`);
  else box('g','沒有需要防的單一消息','照規則做。');
  if(P&&P.lev>0){const t=EVMAX/P.lev;h.push(`<p class="sm mut" style="margin-top:8px">${esc(P.who)}約 ${P.lev.toFixed(1)} 倍：台指反向一次跳 ${t.toFixed(1)}%，就會虧帳戶的 15%。</p>`);
    if(P.mine&&P.lev>MAXLEV()+.15)h.push(`<p class="sm neg">你的倍數超過規則上限 ${MAXLEV()} 倍，不用等消息也有風險：2015 年以來，台指跳空 3% 以上有 40 次。</p>`)}
  if(I.length&&!evOld())h.push(`<ul class="rules" style="margin-top:6px">${I.map(x=>`<li><div class="c"><b>${esc(x.title)}</b>：${esc(x.what)}</div><span class="pill near">機會${esc(['低','中','高'].includes(x.chance)?x.chance:'不明')}</span><div class="a">${[EVMAX/x.dn<MAXLEV()+.15?`多單最多 ${(EVMAX/x.dn).toFixed(1)} 倍`:'',EVMAX/x.up<MAXLEV()+.15?`空單最多 ${(EVMAX/x.up).toFixed(1)} 倍`:''].filter(Boolean).join('，')||`${MAXLEV()} 倍以內的部位不用減`}</div><div class="w">可能跳空：${[x.dn?`往下 ${x.dn}%`:'',x.up?`往上 ${x.up}%`:''].filter(Boolean).join('、')}。${esc(x.when)}。${esc(x.why)}${(Array.isArray(x.src)?x.src:[]).filter(s=>/^https:\/\//.test(s?.u||'')).slice(0,3).map(s=>` <a href="${esc(s.u)}" target="_blank" rel="noopener">${esc(s.t||'來源')}</a>`).join('')}</div></li>`).join('')}</ul>`);
  const n=(Array.isArray(EV?.seen)?EV.seen:[]).slice(0,4);if(n.length&&!evOld())h.push(`<details class="in2" id="dSeen"><summary>看過但不用防的<span class="x">${n.length} 件</span></summary><div class="bd sm"><ul>${n.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></div></details>`);
  if(evAt())h.push(`<p class="sm mut" style="margin-top:8px">上次檢查 ${stamp(EV.checkedAt)}。跳空幅度是估的，會估錯。<a href="#rules">標準寫在規則頁</a></p>`);
  return h.join('')}

/* ---------- 最上面那句話 ---------- */
const stopLine=(e,s=1)=>`成交價 ${s>0?'−':'+'} ${f0(2*S.tx.atr)} 點（照今天收盤估約 ${f0(e-s*2*S.tx.atr)}）`;
function verdict(){const c=calc(),sy=S.systems||{},L=sy.txLong||{},H=sy.txShort||{},ps=S.postShort,tw=S.sleeves?.tw,p=S.tx.close,C=CAPS.TW;
  const W=whenOf(S.tx.date),T=`${W.day} 08:45`,T9=`${W.day} 09:00`,pe=L.pending,ent=pe?.action==='enter',z=S.foreign?.z;
  const enterSteps=()=>{const half=/減半|最多半倉/.test(pe.why),big=/×1\.5/.test(pe.why),s=split(C,p,szL(levCap(p,S.tx.atr),half?.5:big?1.5:1)),st=[];
    if(tw&&+tw.held>0)st.push(['先賣掉 0050','09:00 開盤賣。期貨戶要先有足夠的保證金']);
    if(s.q)st.push([`${T} 買進微台 <b>${f0(s.q)} 口</b>`,'開盤就買，不用等價位']);
    if(s.e)st.push([`${T9} 買進正2（00631L）<b>約 ${wan(s.e)} 萬元</b>`,s.q?'補不夠 1 口的零頭':'資金不夠 1 口微台，全部用正2']);
    if(s.q||s.e)st.push([`成交後馬上掛停損：${stopLine(p)}`,`觸價單只掛日盤。碰到一次大約虧 ${wan(s.lev*C*2*S.tx.atr/p)} 萬元`],['回來這頁按「填寫部位」','之後停損和補倉會自動幫你算']);
    return{st,half,big,none:!s.q&&!s.e}};
  const postStep=(t,n=0)=>{const q=shortQ(C,p,S.tx.atr);return[`${t} 放空${shortTxt()}，抱 2 天`,`${n&&q?`跟上面一起下，就是賣出 ${f0(n+q)} 口。`:''}停損：${stopLine(p,-1)}，日盤觸價單。夜盤另外掛緊急停損：成交價 + ${f0((2+NIGHTK())*S.tx.atr)} 點`]};
  if(c){const sell=[c.m.qty?`${T} ${c.side>0?'賣出':'回補'}全部${UNIT[c.m.mul]} <b>${f0(c.m.qty)} 口</b>`:'',c.m.etf?`${T9} 賣掉全部${c.side>0?'正2':'反1'}`:''].filter(Boolean).map(x=>[x,'']);
    if(c.hit)return{lv:'out',head:'停損碰到了，|全部出場',sub:`${md(c.hit.d)} 已經碰到停損 ${f0(c.stop)}。還沒${c.side>0?'賣掉':'回補'}的話，下一個開盤就全部${c.side>0?'賣出':'回補'}。`,steps:[['確認部位都出掉了',c.side>0?'停損出場不放空':''],['按「填寫部位」→「已經出場，清除」','頁面就會改成找下一個訊號']]};
    if(c.side<0&&ent&&!W.past){const e=enterSteps();return{lv:'go',head:`${T}| |空單回補，|改做多`,sub:esc(pe.why),steps:[...sell,...e.st]}}
    if(c.zx)return c.side>0?{lv:'out',head:`${T}| |全部賣出，|反手放空 2 天`,sub:`外資期貨 z ${sg(z)}，已經到 −1.5 的出場線。`,steps:[...sell,postStep(T,c.m.mul===10?c.m.qty:0),['回來這頁更新部位','方向選空單、種類選「放空 2 天」']]}:{lv:'out',head:`${T}| |回補空單`,sub:`外資期貨 z ${sg(z)}，已經到 +1.5。`,steps:sell};
    if(c.ux)return{lv:'out',head:'下一個開盤|回補空單',sub:`美國散戶 z ${sg(S.retail.z)}，已經到 −1.5。`,steps:sell};
    if(c.cover)return{lv:'out',head:`${T}| |回補空單`,sub:'放空 2 天到期了。',steps:[...sell,['按「填寫部位」→「已經出場，清除」','']]};
    if(c.top||c.add){const x=c.to(c.top?c.full:c.target);return{lv:'go',head:c.top?`${T}| |補到全倉`:`${T}| |補口數`,sub:c.top?`停損已經在成本以上，而且賺到 ${sg(c.R,1)}R。`:`賺錢後實際槓桿只剩 ${c.eff.toFixed(2)} 倍，目標是 ${c.target.toFixed(2)} 倍。`,steps:[['先確認下面的「台灣帳戶淨值」是最新的',`現在填 ${f0(C)} 元`],[x.buy,`補完總共${lots(x.s)}`],[`停損不變：<b>${f0(c.stop)}</b>`,'新買的也用同一個停損，觸價單口數記得改'],['回來這頁更新口數',`${c.top?'種類改成「全倉」，':''}補買過的平均成本也填上`]]}}
    const gl=`現在 ${yuan(c.pnl)}。`;
    if(c.near)return{lv:'near',head:`繼續抱，|離停損|只剩 ${f0(c.dist)} 點`,sub:`停損單掛在 ${f0(c.stop)}（只掛日盤），碰到就出，不要往${c.side>0?'下':'上'}移。${c.nstop?`夜盤緊急停損 ${f0(c.nstop)}。`:''}${gl}`};
    if(c.zn)return{lv:'near',head:'繼續抱，|外資快到|出場線了',sub:`外資期貨 z ${sg(z)}，到 ${c.side>0?'−1.5':'+1.5'} 就隔天出場。停損掛 ${f0(c.stop)}（只掛日盤）。${gl}`};
    return{lv:'calm',head:c.post?`繼續放空，|今天第 ${Math.max(1,c.days)} 天`:c.side>0?'繼續抱，|不用動作':'空單繼續抱，|不用動作',sub:`停損單掛在 ${f0(c.stop)}（只掛日盤）${c.nstop?`，夜盤緊急停損 ${f0(c.nstop)}（夜盤漲到就回補）`:''}。${c.days?gl:'損益等收盤後開始算。'}`}}
  if(ent){const e=enterSteps();if(e.none)return{lv:'near',head:'有做多訊號，|但資金太少|買不到',sub:`${esc(pe.why)}。淨值 ${f0(C)} 元不夠買 1 萬元的正2。`};return{lv:'go',head:`${T}| |做多${e.half?'（半倉）':e.big?'（VIX 加大）':''}`,sub:`${esc(pe.why)}。`,steps:e.st}}
  if(ps?.status==='pending')return{lv:'go',head:`${T}| |放空 2 天`,sub:'外資轉空，規則的多單在同一個開盤出場。你沒有多單也可以做這筆。',steps:[postStep(T),['回來這頁按「填寫部位」','種類選「放空 2 天」，到期會提醒你回補']]};
  if(H.pending?.action==='enter'){const w=whenOf(H.pending.signalDate,true),q=retailQ();return{lv:'go',head:`${w.day}| |08:45 放空`,sub:`${esc(H.pending.why)}。`,steps:q?[[`放空微台 <b>${f0(q)} 口</b>`,'是做多的一半'],[`停損：${stopLine(p,-1)}`,'']]:[['資金不夠 1 口微台，這次不做','']]}}
  if(L.pos)return{lv:'calm',head:'規則抱著多單，|你目前空手',sub:`${md(L.pos.entryDate)} 在 ${f0(L.pos.entry)} 進場。想跟的話照常進場就好，停損用自己的進場價算；已經有單就按「填寫部位」。`};
  if(tw&&['buy','adjust','sell'].includes(tw.action)){const a=tw.action,amt=C*tw.weight;return{lv:a==='sell'?'out':'go',head:`${T9}| |${a==='buy'?'買進':a==='sell'?'賣掉':'調整'} 0050`,sub:`${esc(tw.why)}。`,steps:a==='sell'?[['全部賣掉，放現金','']]:[[`${a==='buy'?'買進':'調整到'}<b>約 ${wan(amt)} 萬元</b>（帳戶的 ${Math.round(tw.weight*100)}%）`,a==='buy'?'波動越大買越少':'和原本差 2 成以上才需要調']]}}
  const near=(L.near||[]).concat(H.near||[]);
  if(near.length)return{lv:'near',head:'還不用動作，|但快有訊號了',sub:near.map(esc).join('；')+'。'};
  return{lv:'calm',head:'今天不用動作',sub:tw?.action==='hold'?`沒有進場訊號，0050 繼續抱著（帳戶的 ${Math.round(tw.held*100)}%）。`:'沒有進場訊號，空手等就好。'}}

/* ---------- 我的部位卡 ---------- */
const PILL={go:'條件成立',bad:'條件成立',near:'接近了',far:'還沒到'};
const rule=(st,cond,act,w)=>`<li class="${st==='bad'?'go bad':st}"><div class="c">${cond}</div><span class="pill ${st}">${PILL[st]||'現在'}</span><div class="a">${act}</div>${w?`<div class="w">${w}</div>`:''}</li>`;
function ladder(c){const t=c.topP||(c.addP&&!c.low&&c.addP<c.px*1.15?c.addP:null),P=[c.stop,c.m.px,c.px].concat(t?[t]:[]),lo=Math.min(...P),hi=Math.max(...P),X=v=>((v-lo)/((hi-lo)||1)*100).toFixed(1);
  const x=+X(c.px),a=Math.min(+X(c.m.px),x),w=Math.abs(+X(c.m.px)-x),tr=x<14?'0':x>86?'-100%':'-50%';
  return `<div class="lad" role="img" aria-label="停損 ${f0(c.stop)}，進場 ${f0(c.m.px)}，現在 ${f0(c.px)}${t?`，補倉 ${f0(t)}`:''}"><div class="tr"><i class="${c.pnl<0?'l':''}" style="left:${a}%;width:${w}%"></i><u class="s" style="left:${X(c.stop)}%"></u><u style="left:${X(c.m.px)}%"></u>${t?`<u class="t" style="left:${X(t)}%"></u>`:''}<b style="left:${x}%"></b><span class="num" style="left:${x}%;transform:translateX(${tr})">現在 ${f0(c.px)}</span></div>
  <div class="keys"><span><i class="s"></i>停損 <b class="num">${f0(c.stop)}</b></span><span><i></i>進場 <b class="num">${f0(c.m.px)}</b></span>${t?`<span><i class="t"></i>${c.topP?'補到全倉':'補口數'} <b class="num">${f0(t)}</b></span>`:''}</div></div>`}
function posHtml(){const c=calc();if(!c)return `<p>你還沒有填部位，頁面先當作空手。</p><p class="mut sm" style="margin-top:6px">有微台、正2 的部位就按「填寫部位」，這裡會算出停損、列出每種情況要做什麼，最上面那句話也會跟著你的部位改。</p>`;
  const z=S.foreign?.z,L=c.side>0,R=[],at=c.dist/c.atr,out=L?'賣出':'回補';
  if(c.hit)R.push(rule('bad',`${md(c.hit.d)} 盤中碰到停損 <b class="num nw">${f0(c.stop)}</b>`,`還沒出場的話，下一個開盤全部${out}`,''));
  else{
    R.push(rule(c.near?'near':'far',`日盤盤中${L?'跌到':'漲到'} <b class="num nw">${f0(c.stop)}</b>（停損）`,`馬上全部${out}`,`${c.nstop?`夜盤漲到 ${f0(c.nstop)} 才在夜盤回補（緊急停損）`:'夜盤跌破不用動，隔天 08:45 開盤還在停損外才賣'}。還差 ${f0(c.dist)} 點，約 ${at.toFixed(1)} 天的波動。碰到的話這筆${c.atStop<0?'虧':'賺'} ${f0(Math.abs(c.atStop))} 元`));
    if(c.post)R.push(rule(c.cover?'bad':'far','第 2 個交易日收盤','隔天 08:45 全部回補',`今天是第 ${Math.max(1,c.days)} 天`));
    else R.push(rule(c.zx?'bad':c.zn?'near':'far',`外資期貨 z ${L?'≤ −1.5':'≥ +1.5'}`,L?'隔天 08:45 全部賣出，同時放空 2 天':'隔天 08:45 全部回補',`現在 ${sg(z)}${c.zx?'':`，還差 ${Math.abs((L?-1.5:1.5)-z).toFixed(2)}`}${L?`。到時候放空${shortTxt()}`:''}`));
    if(c.m.mode==='retail')R.push(rule(c.ux?'bad':'far','美國散戶 z ≤ −1.5','下一個開盤全部回補',`現在 ${sg(S.retail.z)}`));
    const est=(L2,P)=>{const b=c.to(L2,P).buy;return /不用買/.test(b)?'到時候差額太小，可能不用買':`到時候大約${b}`};
    if(c.topP){const x=c.to(c.full),i1=c.topStop?'已達成':`還差 ${f0(c.m.px-c.stop)} 點`,i2=c.topClose?'已達成':`還差 ${f0(c.topP-c.px)} 點`;
      R.push(rule(c.top?'go':c.topStop||c.topClose?'near':'far',`停損移到 <b class="num nw">${f0(c.m.px)}</b> 以上，而且收盤 ≥ <b class="num nw">${f0(c.topP)}</b>`,'隔天開盤補到全倉',`停損${i1}；收盤${i2}。${c.top?x.buy:est(c.full,Math.max(c.topP,c.px))}`))}
    if(c.add||(c.target&&!c.topP)){const x=c.to(c.target),far=!c.addP||c.addP>c.px*1.15;R.push(rule(c.add?'go':'far',c.low&&!c.add?`收盤高於進場價 <b class="num nw">${f0(c.m.px)}</b>`:c.add||far?'賺錢後，實際槓桿低於目標的 9 成':`收盤 ≥ <b class="num nw">${f0(c.addP)}</b>`,'隔天開盤補口數，停損不變',`實際 ${c.eff.toFixed(2)} 倍，目標 ${c.target.toFixed(2)} 倍。${c.add?x.buy:c.low?`到時候大約${x.buy}`:far?'還很遠，先不用管':est(c.target,c.addP)}`))}
    if(!R.some(x=>/pill (go|bad)/.test(x)))R.push(rule('ok','以上都沒有',c.post?'繼續放空，不用看盤':'繼續抱，不用看盤',c.post?'停損固定不動':`${L?'最高價':'最低價'}${L?'超過':'低於'} ${f0(c.stop+c.side*3*c.atr)}，停損才會再往${L?'上':'下'}移`))}
  const tb=c.rows.slice().reverse().map(r=>`<tr><td>${md(r.d)}（${wk(r.d)}）</td><td class="n">${f0(r.c)}</td><td class="n">${f0(r.a)}</td><td class="n">${f0(r.stop)}${r.hit?' 碰到':r.moved?`（${r.moved>0?'+':'−'}${f0(Math.abs(r.moved))}）`:''}</td><td class="n ${c.pnlAt(r.hit?r.stop:r.c)<0?'neg':'pos'}">${yuan(c.pnlAt(r.hit?r.stop:r.c)).replace(' 元','')}</td></tr>`).join('');
  return `<p class="mut sm">${L?'多單':'空單'}・${posName(c)}・${md(c.m.date)} 進場・${modeName(c.m.mode)}</p>
  ${c.days?'':'<p class="sm" style="margin-top:4px">剛進場，損益等收盤後開始算。</p>'}<p style="margin-top:4px"${c.days?'':' hidden'}><span class="big num ${c.pnl<0?'neg':'pos'}">${yuan(c.pnl)}</span></p><p class="mut sm"${c.days?'':' hidden'}>${c.hit?'碰到停損時的結果':`照 ${md(S.tx.date)} 收盤算`}，約淨值的 ${pc(c.pnl/c.C*100)}（${sg(c.R)}R），實際槓桿 ${c.eff.toFixed(2)} 倍</p>
  ${c.hit?'':ladder(c)}<h3 style="margin-top:14px">什麼情況要做什麼</h3><ul class="rules">${R.join('')}</ul>
  <details class="in2" id="dDay"><summary>停損怎麼算、每天的紀錄</summary><div class="bd sm"><p>一開始的停損＝進場價 ${f0(c.m.px)} ${L?'−':'+'} 2 × ATR ${f0(c.a0)} ＝ ${f0(c.stop0)}。${c.post?'放空 2 天的停損固定不動。':`之後每天收盤算「進場後${L?'最高':'最低'}價 ${f0(c.ext)} ${L?'−':'+'} 3 × 當天 ATR」，比較${L?'高':'低'}就移過去。`}</p>
  <div class="scroll"><table><tr><th>日期</th><th class="n">收盤</th><th class="n">ATR</th><th class="n">停損</th><th class="n">損益（元）</th></tr>${tb}</table></div></div></details>`}

/* ---------- 下一個訊號卡 ---------- */
function meter(v,lo,hi,zones,marks,lab){const X=x=>Math.max(0,Math.min(100,(x-lo)/(hi-lo)*100)).toFixed(1);
  return `<div class="mt" role="img" aria-label="${esc(lab)}">${zones.map(([a,b,k])=>`<i class="${k}" style="left:${X(a)}%;width:${(X(b)-X(a)).toFixed(1)}%"></i>`).join('')}${marks.map(([m,t])=>`<u style="left:${X(m)}%"></u><em style="left:${X(m)}%">${t}</em>`).join('')}<b style="left:${X(v)}%"></b></div>`}
const sig=(t,v,st,txt,m,w,dd)=>`<div class="sig"><div class="t"><span><b>${t}</b><b class="v">${v}</b>${dd?`<span class="dt">${dd}</span>`:''}</span><span class="pill ${st}">${txt}</span></div>${m}<p class="sm mut">${w}</p></div>`;
function sigHtml(){const z=S.foreign?.z,o=S.optForeign?.z,f=S.usFilter||{},tx=S.tx,up=tx.close>tx.ma60,zu=S.retail?.z,h=[],e=S.etf,tw=S.sleeves?.tw,c=calc();
  const Z=[[-3,-1.5,'r'],[1.5,3,'g']],zm=[[-1.5,'−1.5'],[1.5,'+1.5']];
  h.push(`<p class="sm mut">${c&&c.side>0?'你已經有多單，新訊號不加碼。這裡先看看就好。':'兩個訊號，任何一個成立就隔天 08:45 做多。'}</p>`);
  if(z!=null)h.push(sig('外資期貨 z',sg(z),z>=1.5?'go':z>=1||z<=-1?'near':'',z>=1.5?'成立':z<=-1.5?'轉空':z<0?`離出場線差 ${(z+1.5).toFixed(2)}`:`還差 ${(1.5-z).toFixed(2)}`,meter(z,-3,3,Z,zm,`外資期貨 z ${sg(z)}`),'到 +1.5 就做多，到 −1.5 就出場',`${md(S.foreign.date)} 收盤`));
  if(o!=null)h.push(sig('外資選擇權 z',sg(o),o>=1.5&&up&&!(z<=-1.5)?'go':o>=1&&up?'near':'',o>=1.5?(up?(z<=-1.5?'期貨轉空，不算':'成立'):'在季線下，不算'):!up?'在季線下，不算':`還差 ${(1.5-o).toFixed(2)}`,meter(o,-3,3,[[1.5,3,'g']],[[1.5,'+1.5']],`外資選擇權 z ${sg(o)}`),`到 +1.5，而且台指要在季線上。台指 ${f0(tx.close)}，季線 ${f0(tx.ma60)}（${up?'高':'低'} ${f0(Math.abs(tx.close-tx.ma60))} 點）`,`${md(S.optForeign.date)} 收盤`));
  h.push(`<h3 style="margin-top:12px">進場前的檢查</h3><p class="sm mut">美股看訊號日前一晚的收盤，台指看訊號日收盤。費半現在 ${md(S.sox?.date)} 收 ${f0(S.sox?.close)}</p>`);
  if(f.spx20!=null){const v=f.spx20*100;h.push(sig('標普 500 二十天',sg(v,v<-4.5&&v>-5.5?2:1)+'%',v<-5?'bad':v<-4?'near':'ok',v<-5?'擋住，不進場':v<-4?'快擋住了':'可以進場',meter(v,-12,12,[[-12,-5,'r']],[[-5,'−5%']],`標普 500 二十天 ${sg(v)}%`),'跌超過 5% 就不進場',`${md(f.usDate)} 美股收盤`))}
  if(tx.ma200){const v=(tx.close/tx.ma200-1)*100,lo=v<0;h.push(sig('台指離 200 日線',pc(v),f.skip?'':lo?'near':'ok',f.skip?'標普擋住，不看':lo?'最多半倉':'沒擋',meter(v,-30,30,[[-30,0,'y'],[0,30,'g']],[[0,'0%']],`台指離 200 日線 ${sg(v)}%`),`在 200 日線下，做多最多半倉、也不加大。台指 ${f0(tx.close)}，200 日線 ${f0(tx.ma200)}`,`${md(tx.date)} 收盤`))}
  if(f.vix!=null){const v=f.vix,dn=f.twAbove===false;h.push(sig('VIX',v.toFixed(1),f.skip||dn||f.below200?'':v>=25?'go':v>=22?'near':'ok',f.skip?'標普擋住，不看':f.below200?'200 日線下，不加大':dn?'季線下，不加大':v>=25?'加大':`還差 ${(25-v).toFixed(1)}`,meter(v,10,45,[[25,45,'g']],[[25,'25']],`VIX ${v.toFixed(1)}`),`標普沒擋住、台指在 200 日線和季線上時，25 以上就不減半、槓桿加大 1.5 倍（總槓桿最多 3 倍）${dn?`。台指 ${f0(tx.close)} 在季線 ${f0(tx.ma60)} 下，現在 VIX 再高也不加大`:''}`,`${md(f.vixDate)} 美股收盤`))}
  if(f.soxGap!=null){const v=f.soxGap*100,ma=S.sox?.date===f.usDate?S.sox.close/(1+f.soxGap):0;h.push(sig('費半離 200 日線',pc(v),f.boost||f.below200?'':v<10?'near':'ok',f.boost?'VIX 高，不看':f.below200?'台指已經半倉':v<10?'只買半倉':'可以買全倉',meter(v,-40,40,[[-40,10,'y'],[10,40,'g']],[[10,'+10%']],`費半離 200 日線 ${sg(v)}%`),`不到 +10% 就只買一半${ma&&v<10?`。費半要到約 ${f0(ma*1.1)}，現在 ${f0(S.sox.close)}`:''}`,`${md(f.usDate)} 美股收盤`))}
  if(f.spx20==null&&f.soxGap==null)h.push('<p class="sm mut">美股資料抓不到，這次不套用檢查。</p>');
  const L=levCap(tx.close,tx.atr),k=f.skip?0:f.boost?1.5:f.half?.5:1,s=split(CAPS.TW,tx.close,szL(L,k||1));
  h.push(k?`<div class="box"><b>如果現在出現訊號，要買：</b><br>${lots(s)}${k<1?'（半倉）':k>1?`（VIX 加大，最多 ${MAXLEV()} 倍）`:''}<br><span class="sm mut">合計 ${s.lev.toFixed(2)} 倍，碰一次停損約虧 ${wan(s.lev*CAPS.TW*2*tx.atr/tx.close)} 萬元（${(s.lev*200*tx.atr/tx.close).toFixed(1)}%）</span></div>`:`<div class="box r"><b>現在就算有訊號也不進場。</b><br><span class="sm">標普 500 二十天跌超過 5%，先躲大跌。</span></div>`);
  const sk=(S.systems?.txLong?.skipped||[]).slice(-1)[0];if(sk)h.push(`<p class="sm mut" style="margin-top:8px">最近被擋掉的訊號：${md(sk.date)}，${esc(sk.filter)}</p>`);
  if(e&&tw){const on=+tw.held>0,w=Math.round((on?tw.held:tw.weightIf??1)*100),my=c?'你有台指部位，0050 先不買。':'';
    h.push(`<details class="in2" id="dEtf"><summary>沒訊號時的 0050<span class="x">${c?'先不買':on?`抱著 ${w}%`:e.above?'可以買':'不買'}</span></summary><div class="bd"><p>${my||(on?`繼續抱著，帳戶的 ${w}%（約 ${wan(CAPS.TW*w/100)} 萬元）。收盤跌破季線 ${(+e.ma60).toFixed(2)} 就賣。`:e.above?esc(tw.why)+'。':'0050 在季線下，放現金就好。')}</p><p class="sm mut" style="margin-top:6px">${md(e.date)} 收盤：0050 收 ${(+e.close).toFixed(2)}，季線 ${(+e.ma60).toFixed(2)}（${pc(e.gap)}）。${e.above?'':`收盤站上季線，隔天 09:00 買帳戶的 ${w}%，約 ${wan(CAPS.TW*w/100)} 萬元。`}</p></div></details>`)}
  if(zu!=null){const dn=!up,R=S.retail,X=S.systems?.soxLong,Ft=zu<=-1.5,Fs=zu>=1.5;h.push(`<details class="in2" id="dRet"><summary>美國散戶訊號<span class="x">${Ft||Fs&&dn?'有訊號':'沒訊號'}</span></summary><div class="bd">${sig('美國散戶 z',sg(zu),Ft||Fs?'near':'',Ft?'散戶大賣':Fs?'散戶大買':'中性',meter(zu,-3,3,[[-3,-1.5,'g'],[1.5,3,'r']],[[-1.5,'−1.5'],[1.5,'+1.5']],`美國散戶 z ${sg(zu)}`),`${md(R.report)} 的部位，${md(R.release)} 公布`)}
  <ul class="rules"><li><div class="c">z ≤ −1.5（散戶大賣）</div><div class="a">費半兩倍：下週一晚上 ${usOpen(today())} 美股開盤買 USD</div><div class="w">${X?.pos?'規則現在已經抱著 USD，不會加買':'規則現在空手，到了就買'}；台指不受影響。抱著台指空單時也是回補訊號</div></li>
  <li><div class="c">z ≥ +1.5（散戶大買），而且台指收盤在季線下</div><div class="a">台指：下一個 08:45 放空微台 ${retailQ()||0} 口</div><div class="w">一年約 1 次。台指現在${dn?'在':'不在'}季線下</div></li></ul>
  <p class="sm" style="margin-top:8px"><b>這是什麼</b>：美國期貨主管機關 CFTC 每週公布的「交易人持倉報告」裡，那斯達克 100 期貨的「非報告部位」——部位小到不用向 CFTC 申報的交易人，大多是散戶。z＝他們的淨多單最近 2 週變化 ÷ 過去 52 週「2 週變化」的標準差。看反向：散戶一窩蜂賣，常常是低點。</p>
  <p class="sm mut" style="margin-top:6px"><b>什麼時候公布</b>：通常是週二的部位，美國週五下午 3:30 公布＝台北週六清晨 04:30（夏天 03:30），頁面週六 06:13 更新。遇到假期會提前或延後，例如 ${md(R.report)} 的部位這次 ${md(R.release)} 就出來了。所以費半要等到下週一晚上才買。</p></div></details>`)}
  return h.join('')}

/* ---------- 美國帳戶 ---------- */
function usHtml(){const s=S.systems?.soxLong;if(!s)return'';const C=CAPS.US,px=S.sox.close,a=S.sox.atr,sl=S.sleeves?.us,o=[];const pe=s.pending;
  if(pe){const w=whenOf(pe.signalDate,/散戶/.test(pe.why)&&pe.action==='enter',true);o.push(`<div class="box ${pe.action==='enter'?'g':'r'}"><b>${w.day}美股開盤${pe.action==='enter'?`買進 USD 約 ${wan(C)} 萬元`:'賣掉全部 USD'}</b><br><span class="sm">${esc(pe.why)}${pe.action==='enter'?`。停損看費半：成交時指數 − ${f0(2*a)} 點`:''}</span></div>`)}
  else if(s.pos)o.push(`<div class="box"><b>USD 繼續抱。</b><br><span class="sm">${md(s.pos.entryDate)} 費半 ${f0(s.pos.entry)} 進場，現在 ${f0(px)}（${pc((px/s.pos.entry-1)*100)}）。費半跌到 <b>${f0(s.pos.stop)}</b> 就賣；外資期貨 z ≤ −1.5 也賣</span></div>`);
  else o.push('<p>USD 沒有訊號。</p>');
  if(sl)o.push(`<p style="margin-top:8px">${sl.action==='buy'||sl.action==='adjust'?`<b>今晚${sl.action==='buy'?'買進':'調整'} EWT 到約 ${wan(C*sl.weight)} 萬元</b>（帳戶的 ${Math.round(sl.weight*100)}%）。`:sl.action==='sell'?'<b>今晚賣掉 EWT。</b>':sl.action==='hold'?`EWT 繼續抱（帳戶的 ${Math.round(sl.held*100)}%）。`:'EWT 不買，放現金。'}<span class="mut sm">${esc(sl.why)}</span></p>`);
  const T=CAPS.TW+C,sh=CAPS.TW/T*100;if(now().getMonth()===0&&C>0)o.push(`<p class="sm mut" style="margin-top:8px">年初可以把兩邊調回原本的比例。現在台灣 ${sh.toFixed(0)}%、美國 ${(100-sh).toFixed(0)}%。</p>`);
  return o.join('')}

/* ---------- 公道價 ---------- */
let EPS=null;
function fair(){const f=S.fair;if(!f||f.error||f.y10==null||!f.eps||!f.index)return null;let eps=f.eps,upd=f.inputsUpdated;
  if(EPS?.eps&&String(EPS.updated||'')>=String(upd||'')){eps=EPS.eps;upd=EPS.updated}
  const bp=+f.basePE||17.06,by=+f.baseY||2.69,y=+f.y10,t=pd(f.date),Y=t.getFullYear(),l=(new Date(Y,11,31)-t)/864e5/365;
  const fw=k=>{const a=eps[Y],b=eps[Y+1];return b?(a?+a[k]:+b[k])*l+b[k]*(1-l):a?+a[k]:null},pe=p=>100/(100/bp+p*(y-by)),m=fw('mid');if(!m)return null;
  return{f,y,by,bp,upd,m,idx:+f.index,lo:pe(1)*m,mid:pe(.5)*m,hi:pe(0)*m,pe:+f.index/m}}
function fairShow(){const c=fair();if(!c){$('fairX').textContent='';$('fair').innerHTML='<p class="mut">公道價還沒算好，下一次收盤後更新。</p>';return}
  const v=(c.idx/c.mid-1)*100,zone=c.idx>c.hi?'偏貴':c.idx<c.lo?'偏便宜':'合理';$('fairX').textContent=`${zone}，比中間值 ${pc(v)}`;
  const a=Math.min(c.lo,c.idx)*.96,b=Math.max(c.hi,c.idx)*1.04;
  $('fair').innerHTML=`<div class="kpi"><div><b>${f0(c.idx)}</b><span>加權指數 ${md(c.f.date)}</span></div><div><b>${f0(c.mid)}</b><span>公道價（中間）</span></div><div><b>${f0(c.lo)}</b><span>合理範圍，到 ${f0(c.hi)}</span></div></div>
  ${meter(c.idx,a,b,[[c.lo,c.hi,'g']],[[c.mid,'中間']],`加權指數 ${f0(c.idx)}，合理範圍 ${f0(c.lo)} 到 ${f0(c.hi)}`)}
  <p class="sm">公道價＝合理本益比 × 未來一年 EPS。EPS 用市場預估 ${f0(c.m)} 元，現在的本益比是 ${c.pe.toFixed(1)} 倍；2016～2025 平均 ${c.bp} 倍。美國 10 年債 ${c.y.toFixed(2)}%，比那時的平均 ${c.by}% 高，所以合理本益比要往下調。</p><p class="sm mut">只看長期貴不貴，不影響進出場。EPS ${esc(c.upd||'')} 整理，景氣好時常常偏樂觀。</p>`}

/* ---------- 規則、績效 ---------- */
const LAMP={ok:['正常','ok'],check:['要檢查','near'],half:['要檢查','near'],stop:['先暫停','bad'],fail:['規則失效','bad']},NAME={txLong:'台指做多',txShort:'台指放空（美國散戶）',soxLong:'費半兩倍做多'};
function trkHtml(k){const s=S.systems?.[k],t=s?.track;if(!t)return'';const [n,c]=LAMP[t.level]||LAMP.ok,hs=t.hist||{},ac=t.mode==='acct'&&t.acct,dv=ac?t.acct.dd*100:t.ddR,sl=ac?t.stopPct:t.stopLine,hl=ac?t.checkPct:t.halfLine,w=Math.min(100,Math.max(0,dv/sl*100)),h=Math.min(100,hl/sl*100);
  return `<div><h3>${NAME[k]}<span class="pill ${c}">${n}</span></h3><p class="sm mut">${t.n?`${t.n} 筆，贏 ${t.wins} 筆，累積 <b>${sg(t.nowR)}R</b>，平均 ${sg(t.avgR??0)}R（回測 ${sg(hs.avgR??0)}R）`:`還沒有平倉的單${t.openR?`，持有中 ${sg(t.openR)}R`:''}。回測平均一筆 ${sg(hs.avgR??0)}R，一年約 ${hs.perYear<1?'1':Math.round(hs.perYear)} 筆`}</p><div class="dd" role="img" aria-label="目前回檔 ${ac?`${Math.abs(dv).toFixed(1)}%`:`${sg(t.ddR,1)}R`}"><i class="${esc(t.level)}" style="width:${w}%"></i><u style="left:${h}%"></u></div><p class="sm mut">${ac?`台灣帳戶照規則（${md(t.acct.start)} 起，含放空與 0050）從高點回檔 ${Math.abs(dv).toFixed(1)}%。${Math.abs(hl)}% 提醒檢查，${Math.abs(sl)}% 暫停${hs.acctDD!=null?`（回測最大 ${Math.abs(hs.acctDD)}%）`:''}`:`現在回檔 ${Math.abs(t.ddR).toFixed(1)}R。${Math.abs(t.halfLine)}R 提醒檢查，${Math.abs(t.stopLine)}R 暫停`}${t.level!=='ok'?`<br><b>${esc(t.text)}</b>`:''}${k==='txLong'&&s.gap&&['watch','warn'].includes(s.gap.level)?`<br>${esc(s.gap.text)}`:''}</p></div>`}
function states(){const c=calc(),sy=S.systems||{},ps=S.postShort;const st=c?(c.side>0?'long':c.m.mode==='post2'?'post':'short'):'flat';
  for(const k of ['flat','long','post','short']){const d=$('s-'+k),on=k===st;d.classList.toggle('now',on);d.querySelector('summary .x').textContent=on?'你現在在這裡':'';if(on&&!d.dataset.o&&loaded){d.open=true;d.dataset.o='1'}}
  $('wNow').textContent=S.sleeves?.tw?.weightIf!=null?`${Math.round(S.sleeves.tw.weightIf*100)}%（照現在的波動）`:'一部分'}
function sizeShow(){const p=S.tx.close,a=S.tx.atr,L=levCap(p,a),r=k=>{const s=split(CAPS.TW,p,szL(L,k));return `<tr><td>${k===1?'全倉':k>1?'VIX 加大':'半倉'}</td><td class="n">${s.q} 口</td><td class="n">${s.e?wan(s.e)+' 萬':'—'}</td><td class="n">${s.lev.toFixed(2)} 倍</td><td class="n">${f0(s.lev*CAPS.TW*2*a/p)}</td></tr>`},q=shortQ(CAPS.TW,p,a);
  $('sizeX').textContent=`淨值 ${wan(CAPS.TW)} 萬`;
  $('sizeT').innerHTML=`<p class="sm mut">用淨值 ${f0(CAPS.TW)} 元、台指 ${f0(p)}、ATR ${f0(a)} 算：</p><div class="scroll"><table><tr><th>做多</th><th class="n">微台</th><th class="n">正2</th><th class="n">槓桿</th><th class="n">停損一次虧（元）</th></tr>${r(1)}${r(.5)}${r(1.5)}</table></div><p class="sm mut">放空 2 天（做多全倉的 ${POSTK()} 倍）：${q?`微台 ${q} 口`:`不夠 1 口，買 00632R 約 ${wan(CAPS.TW)} 萬元`}。美國散戶放空：${retailQ()?`微台 ${retailQ()} 口`:'不夠 1 口，不做'}。</p>`}
function results(){const b=BT,d=(x,n=0)=>Math.abs(x).toFixed(n);
  $('nbC').textContent=`約 ${d(b.nb.cagr[2])}%`;$('nbD').textContent=`−${d(b.nb.dd[2])}%`;$('nbW').textContent=`−${d(b.nb.dd[0])}%`;
  $('btH').textContent=`40 萬變 ${f0(b.s.fin)} 萬`;$('btC').textContent=d(b.s.cagr)+'%';$('btD').textContent='−'+d(b.s.dd)+'%';$('btS').textContent=b.s.sh.toFixed(2);$('b5C').textContent=d(b.s50.cagr)+'%';$('b5D').textContent='−'+d(b.s50.dd)+'%';$('b5S').textContent=b.s50.sh.toFixed(2);
  const ys=Object.keys(b.yr.new),mx=Math.max(...ys.map(y=>Math.max(b.yr.new[y],b.yr.h50[y]))),mn=Math.min(0,...ys.map(y=>Math.min(b.yr.new[y],b.yr.h50[y]))),X=v=>(v-mn)/(mx-mn)*100,bar=(v,e)=>`<div class="tk"><i class="${e?'e ':''}${v<0?'m':''}" style="left:${Math.min(X(0),X(v))}%;width:${Math.abs(X(v)-X(0))}%"></i></div><span class="n">${pc(v,0)}</span>`;
  $('yrs').innerHTML='<div class="lg"><span><i></i>這套規則</span><span><i class="e"></i>0050</span></div>'+ys.map(y=>`<div class="yr"><b style="grid-row:span 2">${y}</b>${bar(b.yr.new[y])}${bar(b.yr.h50[y],1)}</div>`).join('')+'<p class="sm mut">2018 從 8 月算，2026 算到 ${md(b.asof)}。</p>';
  $('steps').innerHTML='<tr><th>做法</th><th class="n">40 萬變</th><th class="n">年化</th><th class="n">回檔</th><th class="n">Sharpe</th></tr>'+b.steps.map((r,i)=>`<tr${i===b.steps.length-1?' class="pick"':''}><td class="wr">${r[0]}</td><td class="n">${f0(r[1])} 萬</td><td class="n">${r[2].toFixed(1)}%</td><td class="n">−${d(r[3],1)}%</td><td class="n">${r[4].toFixed(2)}</td></tr>`).join('');
  const K={topup:'補滿',add:'補口數'};
  $('trL').innerHTML='<tr><th>進場</th><th>出場</th><th class="n">台指漲跌</th><th class="n">R</th></tr>'+b.trades.slice().reverse().map(t=>`<tr><td>${t[0].slice(2)}<br><span class="mut">${t[1]}</span></td><td>${md(t[2])}<br><span class="mut">${t[5]}${t[6].length?'、'+[...new Set(t[6])].map(k=>K[k]+(t[6].filter(x=>x===k).length>1?` ${t[6].filter(x=>x===k).length} 次`:'')).join('、'):''}</span></td><td class="n ${t[3]<0?'neg':'pos'}">${pc(t[3])}</td><td class="n ${t[4]<0?'neg':'pos'}">${sg(t[4])}</td></tr>`).join('');
  $('trN').textContent=`8 年共 ${b.n} 筆，${b.win}% 賺錢，平均 +${b.avgR}R。抱的天數中間值是 14 天。12/8 那筆（${f0(38800)} 半倉）還沒出場，沒算在表裡。`;
  $('trP').innerHTML='<tr><th>放空</th><th>回補</th><th class="n">損益</th><th>說明</th></tr>'+b.posts.slice().reverse().map(t=>`<tr><td>${t[1].slice(2)}</td><td>${md(t[2])}</td><td class="n ${t[3]<0?'neg':'pos'}">${pc(t[3])}</td><td>${t[4].replace('放空 2 天到期','到期').replace('多單進場，提早回補','改做多')}</td></tr>`).join('');
  $('trS').innerHTML='<tr><th>放空</th><th>回補</th><th class="n">損益</th><th class="n">R</th></tr>'+b.shorts.slice().reverse().map(t=>`<tr><td>${t[0].slice(2)}</td><td>${t[1].slice(2)}</td><td class="n ${t[2]<0?'neg':'pos'}">${pc(t[2])}</td><td class="n ${t[3]<0?'neg':'pos'}">${sg(t[3])}</td></tr>`).join('');
  $('rsA').textContent=f0(b.s.fin);$('rsB').textContent=f0(b.sr.fin);$('usFin').textContent=f0(b.us.fin);$('usCagr').textContent=b.us.cagr.toFixed(0);$('usDd').textContent='−'+d(b.us.dd)}
let HX=null;
function draw(){const v=$('chart'),W=v.clientWidth,H=v.clientHeight;if(!W)return;const l=46,r=14,t=12,bt=26,A=BT.eq,h=new Map(BT.h50),D=A.map(x=>+pd(x[0])),x0=D[0],x1=D[D.length-1];
  const tk=[40,100,300,1000,3000,6000].filter(x=>W>0),lo=Math.log(28),hi=Math.log(9000),X=d=>l+(d-x0)/(x1-x0)*(W-l-r),Y=w=>t+(hi-Math.log(w))/(hi-lo)*(H-t-bt);
  const path=a=>a.map((p,i)=>(i?'L':'M')+X(+pd(p[0])).toFixed(1)+' '+Y(p[1]*40).toFixed(1)).join('');
  const ys=[];for(let y=2019;y<=2026;y+=W<520?2:1)ys.push(y);
  v.innerHTML=tk.map(w=>`<line x1="${l}" x2="${W-r}" y1="${Y(w)}" y2="${Y(w)}" stroke="var(--line)"/><text x="${l-8}" y="${Y(w)+4}" text-anchor="end">${f0(w)}</text>`).join('')+ys.map(y=>`<text x="${X(+new Date(y,0,1))}" y="${H-6}" text-anchor="middle">${y}</text>`).join('')+`<path d="${path(BT.h50)}" fill="none" stroke="var(--ch2)" stroke-width="2"/><path d="${path(A)}" fill="none" stroke="var(--chart)" stroke-width="2.5"/><line id="cx" y1="${t}" y2="${H-bt}" stroke="var(--mute)" visibility="hidden"/>`;
  HX={X,A,D,h,W}}
function hover(e){if(!HX)return;const b=$('chart').getBoundingClientRect(),x=e.clientX-b.left;let i=0,m=1e9;HX.D.forEach((d,k)=>{const q=Math.abs(HX.X(d)-x);if(q<m){m=q;i=k}});const a=HX.A[i],cx=HX.X(HX.D[i]);let o=BT.h50[0][1];for(const q of BT.h50){if(q[0]>a[0])break;o=q[1]}
  const c=document.getElementById('cx');c.setAttribute('x1',cx);c.setAttribute('x2',cx);c.setAttribute('visibility','visible');const p=$('tip');p.hidden=false;p.innerHTML=`${a[0].replaceAll('-','/')}<br>規則 <b>${f0(a[1]*40)}</b> 萬<br>0050 <b>${f0(o*40)}</b> 萬`;p.style.left=Math.max(0,Math.min(HX.W-p.offsetWidth,cx+(cx>HX.W/2?-p.offsetWidth-10:10)))+'px'}
const unhover=()=>{$('tip').hidden=true;document.getElementById('cx')?.setAttribute('visibility','hidden')};

/* ---------- 小季（貓娘）：只看上面那句話的狀態說話，不算任何規則 ---------- */
const LN='#5a3340',HA='#fdeedd',HB='#e8c3a8',CHO='#7a5358',ORG='#f4a45c',SK='#fff0e6',SS='#f6c4b2',MI='#a4eadb',MS='#6cc9bb';
const BANG='M117 192C106 128 138 74 200 68c62 6 94 56 83 124-1 14-4 24-9 34 0-18-4-35-11-50-1 14-5 25-12 33 1-17-2-33-10-49-2 8-6 14-12 19 0-13-3-25-10-35-2 22-9 42-19 58-6-16-9-34-9-54-5 14-11 24-20 32 0-10-2-19-5-28-10 14-16 32-17 54-7-10-11-22-12-34-5 18-7 34-9 54-6-12-10-22-11-34Z';
const LOCKL='M126 160c-16 44-22 98-13 152 4 22 12 34 19 44-1-15 3-26 7-41 8-34 6-76-3-112Z',LOCKR='M274 160c16 44 22 98 13 152-4 22-12 34-19 44 1-15-3-26-7-41-8-34-6-76 3-112Z';
const EARL='M126 122C112 88 104 52 110 18c28 11 56 33 74 62Z',EARR='M274 122c14-34 22-70 16-104-28 11-56 33-74 62Z';
const EZ=x=>`translate(${x} 202) scale(.79) translate(${-x} -202)`;   // 眼睛大小
const eye=(k,m)=>`<g transform="${m?'matrix(-1 0 0 1 400 0) ':''}${EZ(171)}"><clipPath id="${k}s${m}"><path d="M148 192c2-16 14-22 26-21 11 1 17 10 17 22 0 15-7 26-20 26-14 0-23-11-23-27Z"/></clipPath><g clip-path="url(#${k}s${m})"><path d="M140 160h60v64h-60Z" fill="#fff"/><g class="ball"${m?' data-m="1"':''}><ellipse cx="171" cy="196" rx="16" ry="21.500" fill="url(#${k}i)"/><ellipse cx="171" cy="194" rx="6.500" ry="10" fill="#12323f"/><path d="M157 205c4 14 24 14 28 0-3 6-25 6-28 0Z" fill="#dcfff3" opacity=".9"/><path d="M160 186c6-8 16-8 22 0" fill="none" stroke="#5fd9cc" stroke-width="2" opacity=".7"/></g><path d="M140 160h60v22c-14-9-38-8-52 8Z" fill="#3c2036" opacity=".28"/></g></g>`;
const shine=(x,s=1)=>`<g transform="${EZ(x)}"><g class="ball" fill="#fff"><ellipse cx="${x-6}" cy="185" rx="${5.4*s}" ry="${7*s}" transform="rotate(18 ${x-6} 185)"/><circle cx="${x+7}" cy="206" r="${3*s}"/></g></g>`;
const lash=m=>`<g transform="${m?'matrix(-1 0 0 1 400 0) ':''}${EZ(171)}"><path d="M137 184l10 2c4-13 16-20 29-19 12 1 18 10 18 23-5-9-11-14-20-14-11 0-20 7-23 20-6-2-11-6-14-12Z" fill="#43212f"/><path d="M153 167c9-6 25-8 35 0M160 219c6 3 15 2 20-3" fill="none" stroke="${LN}" stroke-width="2" stroke-linecap="round"/></g>`;
const mir=s=>{s=`<g transform="${EZ(169)}">${s}</g>`;return s+`<g transform="matrix(-1 0 0 1 400 0)">${s}</g>`};
const catHead=k=>`<defs><linearGradient id="${k}i" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f4a58"/><stop offset=".45" stop-color="#1c9c96"/><stop offset="1" stop-color="#a5f5d6"/></linearGradient><linearGradient id="${k}h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${HA}"/><stop offset=".7" stop-color="#fbe2cb"/><stop offset="1" stop-color="${HB}"/></linearGradient><radialGradient id="${k}b"><stop offset="0" stop-color="#ff8f8a" stop-opacity=".75"/><stop offset="1" stop-color="#ff8f8a" stop-opacity="0"/></radialGradient><clipPath id="${k}f"><path d="M133 168c0 28 4 48 17 65 14 18 36 30 50 34 14-4 36-16 50-34 13-17 17-37 17-65 0-40-30-66-67-66s-67 26-67 66Z"/></clipPath><clipPath id="${k}g"><path d="${BANG}"/></clipPath><clipPath id="${k}l"><path d="${LOCKL}"/></clipPath><clipPath id="${k}r"><path d="${LOCKR}"/></clipPath></defs>
<g class="earL"><path d="${EARL}" fill="${CHO}" stroke="${LN}" stroke-width="2.600" stroke-linejoin="round"/><path d="M129 108c-9-24-13-48-11-70 18 9 34 23 45 42Z" fill="#ffb9b4"/><path d="M124 118c0-20 5-34 10-44 1 10 4 14 9 12 0-8 3-14 6-18 1 10 4 15 9 14 1-5 4-8 7-10 0 18-10 34-22 46Z" fill="#fff6ec"/></g>
<g class="earR"><path d="${EARR}" fill="${ORG}" stroke="${LN}" stroke-width="2.600" stroke-linejoin="round"/><path d="M271 108c9-24 13-48 11-70-18 9-34 23-45 42Z" fill="#ffb9b4"/><path d="M276 118c0-20-5-34-10-44-1 10-4 14-9 12 0-8-3-14-6-18-1 10-4 15-9 14-1-5-4-8-7-10 0 18 10 34 22 46Z" fill="#fff6ec"/></g>
<path d="M133 168c0 28 4 48 17 65 14 18 36 30 50 34 14-4 36-16 50-34 13-17 17-37 17-65 0-40-30-66-67-66s-67 26-67 66Z" fill="${SK}" stroke="${LN}" stroke-width="2.400"/>
<g clip-path="url(#${k}f)"><path d="${BANG}" transform="translate(3 11)" fill="${SS}" opacity=".7"/><ellipse cx="152" cy="228" rx="19" ry="11" fill="url(#${k}b)"/><ellipse cx="248" cy="228" rx="19" ry="11" fill="url(#${k}b)"/></g>
<path d="M199 229l3 2" stroke="#d98f80" stroke-width="2.200" stroke-linecap="round"/>
<g class="v calm go worry"><g class="blink">${eye(k,0)+eye(k,1)+shine(171)+shine(229)+lash(0)+lash(1)}</g></g>
<g class="v shock">${[171,229].map(x=>`<ellipse cx="${x}" cy="199" rx="16" ry="18" fill="#fff" stroke="#43212f" stroke-width="3"/><ellipse cx="${x}" cy="199" rx="5" ry="6.500" fill="#1c9c96" stroke="#12323f" stroke-width="2.500"/>`).join('')}</g>
<g class="v happy" fill="none" stroke="#43212f" stroke-width="4.200" stroke-linecap="round" stroke-linejoin="round">${mir('<path d="M147 203c8-20 34-22 43 0M146 203l-7-4"/>')}</g>
<g class="v sleep" fill="none" stroke="#43212f" stroke-width="3.800" stroke-linecap="round">${mir('<path d="M147 196c9 16 33 17 43 2M152 204l-6 5M161 209l-3 6"/>')}</g>
<g fill="none" stroke="#8c3f4a" stroke-width="2.400" stroke-linecap="round" stroke-linejoin="round"><path class="v calm sleep" d="M189 243q5.500 6 11 0 5.500 6 11 0"/><path class="v worry" d="M191 247q4.500-5 9 0t9-1"/><path class="v shock" d="M200 239c7 0 8 15 0 15s-7-15 0-15Z" fill="#c24a55"/><g class="v go happy"><path d="M184 238c10 5 22 5 32 0 0 14-7 21-16 21s-16-7-16-21Z" fill="#c9505b"/><path d="M191 254c4-7 14-7 18 0-5 6-13 6-18 0Z" fill="#ff9d98" stroke="none"/><path d="M187 240l4 7 4-5Z" fill="#fff" stroke="none"/></g></g>
<path d="${LOCKL}" fill="url(#${k}h)" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><g clip-path="url(#${k}l)"><path d="M108 150h16c-8 60-8 110 6 210h-30Z" fill="${CHO}"/></g><path d="${LOCKR}" fill="url(#${k}h)" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><g clip-path="url(#${k}r)"><path d="M292 150h-14c8 60 8 110-6 210h30Z" fill="${ORG}"/></g>
<path d="${BANG}" fill="url(#${k}h)"/><g clip-path="url(#${k}g)"><path d="M176 60C128 84 112 140 116 230l18-2c-4-60 14-116 56-164Z" fill="${CHO}"/><path d="M226 60c44 22 62 78 58 170l-22-2c4-56-12-118-50-164Z" fill="${ORG}"/><path d="M198 66c-24 30-34 66-34 118l10-6c4-50 10-80 24-112ZM202 66c14 34 22 70 20 126l8-10c0-44-8-84-28-116Z" fill="${HB}" opacity=".55"/><path d="M140 118c14-9 24-13 36-15l-4 13 14-9c10-2 22-2 32 0l10 10-1-13c12 3 22 8 32 15-14-14-30-24-60-24s-46 10-59 23Z" fill="#fff" opacity=".85"/></g>
<path d="${BANG}" fill="none" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/>
<path d="M200 66c-10-14-10-30 6-42-4 14 2 22 12 30-6 0-10 4-10 13Z" fill="${HA}" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><path d="M194 73c-14 15-23 32-28 50M209 74c12 13 20 28 25 45M150 176c2-14 7-28 14-40M262 182c-2-15-6-29-13-41M203 186c4-12 7-26 7-40" fill="none" stroke="${LN}" stroke-width="1.500" stroke-linecap="round" opacity=".55"/>
<g fill="none" stroke="${LN}" stroke-width="2.600" stroke-linecap="round" opacity=".75"><path class="v calm go happy sleep shock" d="M152 155c9-6 22-7 32-3M248 155c-9-6-22-7-32-3"/><path class="v worry" d="M152 159c8-7 18-12 31-14M248 159c-8-7-18-12-31-14"/></g>
<g class="v worry shock"><path d="M286 118c9 13 12 19 12 25a12 12 0 0 1-24 0c0-6 3-12 12-25Z" fill="#b9e6ff" stroke="${LN}" stroke-width="2.400"/><path d="M280 144c1 5 4 7 7 7" fill="none" stroke="#fff" stroke-width="2.500" stroke-linecap="round"/></g>`;
const catFull=()=>`<svg class="kt" id="kt" data-mood="calm" viewBox="0 0 400 420" aria-hidden="true"><defs><linearGradient id="bk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eccbb0"/><stop offset="1" stop-color="#d9a68c"/></linearGradient><linearGradient id="hd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b6f1e4"/><stop offset="1" stop-color="#86dccb"/></linearGradient><clipPath id="tl"><path d="M112 430C52 430 20 388 34 338c7-24-2-42-20-54 32-8 58 14 54 52-4 36 14 58 50 62Z"/></clipPath></defs>
<path d="M200 58C132 58 96 106 94 176 92 242 78 292 60 334c-8 20-2 34-12 54 14-2 22-8 28-16-2 20-8 36-18 56h268c6-32 16-56 12-84-16-48-30-104-32-168C304 106 268 58 200 58Z" fill="url(#bk)" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><path d="M104 220c-4 60-16 110-32 150M300 214c3 42 13 82 26 118M94 250c-6 40-18 80-30 106" fill="none" stroke="${LN}" stroke-width="1.500" opacity=".4"/>
<g class="tail"><path d="M112 430C52 430 20 388 34 338c7-24-2-42-20-54 32-8 58 14 54 52-4 36 14 58 50 62Z" fill="${HA}" stroke="${LN}" stroke-width="2.600" stroke-linejoin="round"/><path clip-path="url(#tl)" d="M0 270h90v44c-12-4-16 6-26 2s-16 8-26 6-24 4-38 0Z" fill="${ORG}"/></g>
<path d="M181 244v44c0 14 38 14 38 0v-44Z" fill="${SK}" stroke="${LN}" stroke-width="2.200"/><path d="M182 252c10 14 26 16 36 6v16c-12 6-26 4-36-6Z" fill="${SS}"/>
<path d="M180 288c-20 14-56 16-76 40-16 20-22 58-24 100h240c-2-42-8-80-24-100-20-24-56-26-76-40-8 10-32 10-40 0Z" fill="url(#hd)" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/>
<path d="M181 278c-18 0-34 10-32 28 10 20 30 32 51 34 21-2 41-14 51-34 2-18-14-28-32-28 2 14-8 24-19 28-11-4-21-14-19-28Z" fill="${MI}" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><path d="M154 310c12 14 28 24 46 26 18-2 34-12 46-26-12 9-28 17-46 18-18-1-34-9-46-18Z" fill="${MS}" opacity=".7"/>
<path d="M181 276c10 9 28 9 38 0v10c-10 9-28 9-38 0Z" fill="#4b2a3a"/><circle cx="200" cy="293" r="9" fill="#ffd05e" stroke="${LN}" stroke-width="2.200"/><path d="M192 292h16M200 295v5" stroke="${LN}" stroke-width="2" stroke-linecap="round"/>
<path d="M180 332c-2 16-3 28-1 42M220 332c2 14 3 24 2 36" stroke="#fff" stroke-width="4.500" stroke-linecap="round" fill="none"/><path d="M178 374v8M222 368v8" stroke="#4b2a3a" stroke-width="5" stroke-linecap="round"/>
<g stroke="${LN}" stroke-width="2.200" stroke-linecap="round"><path d="M188 352v24M200 346v26M212 338v28"/><rect x="184.500" y="358" width="7" height="12" rx="1" fill="#fff"/><rect x="196.500" y="352" width="7" height="13" rx="1" fill="#ffd05e"/><rect x="208.500" y="344" width="7" height="14" rx="1" fill="#fff"/></g>
<g class="hd2"><g transform="rotate(-4 200 262) translate(200 262) scale(1.09 .97) translate(-200 -262)">${catHead('a')}</g></g>
<path d="M232 408c12-4 26-2 30 3 4 4 3 8-1 9 4 3 3 10-1 12h-30Z" fill="${SK}" stroke="${LN}" stroke-width="2.200" stroke-linejoin="round"/><path d="M246 420h14" stroke="${LN}" stroke-width="1.800" stroke-linecap="round"/>
<path d="M66 432c-6-32 8-56 40-56 44 0 92 10 124 22 12 6 14 22 10 34Z" fill="url(#hd)" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><path d="M212 393c8 10 10 26 7 39" fill="none" stroke="${LN}" stroke-width="2" stroke-linecap="round"/><path d="M92 398c24 2 46 8 66 17M112 386c18 1 32 4 46 9M196 404c3 8 4 16 3 24" fill="none" stroke="${MS}" stroke-width="4" stroke-linecap="round"/>
<g class="paw"><g transform="rotate(-5 300 420) translate(-4 0)"><path d="M266 432c0-38 8-76 18-106l44-4c10 34 14 74 10 110Z" fill="url(#hd)" stroke="${LN}" stroke-width="2.400" stroke-linejoin="round"/><path d="M294 420c-2-28 2-52 8-74" fill="none" stroke="${MS}" stroke-width="4" stroke-linecap="round"/><path d="M280 334c12-10 34-14 50-10 4-8 4-16 0-24-18-4-38 0-52 10-2 8-1 16 2 24Z" fill="${MI}" stroke="${LN}" stroke-width="2.200" stroke-linejoin="round"/><path d="M282 298c-6-24 6-42 24-42 20 0 32 16 28 40-2 11-10 14-16 10-4 6-13 6-17 1-7 5-17 1-19-9Z" fill="${SK}" stroke="${LN}" stroke-width="2.200" stroke-linejoin="round"/><path d="M301 307c-2-6-2-11 0-17M318 306c1-6 1-11-1-16" fill="none" stroke="${LN}" stroke-width="2" stroke-linecap="round"/></g></g>
<g class="v sleep" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"><path d="M326 120h24l-24 28h24M362 66h18l-18 21h18"/></g></svg>`;
const HEART='<svg viewBox="0 0 26 26"><path d="M13 23C4 16 2 12 2 8.500a5.500 5.500 0 0 1 11-1 5.500 5.500 0 0 1 11 1C24 12 22 16 13 23Z" fill="#ff7d93" stroke="#3a2733" stroke-width="2"/></svg>',FISH='<svg viewBox="0 0 26 26"><path d="M2 13c5-8 13-8 17-1l5-4v10l-5-4c-4 7-12 7-17-1Z" fill="#9fc6e8" stroke="#3a2733" stroke-width="2" stroke-linejoin="round"/><circle cx="7" cy="12" r="1.500" fill="#3a2733"/></svg>';
const QZ=[   // 題目和答案都照「規則」分頁；第一個選項是正解
 ['外資期貨 z 到 +1.5 了，什麼時候進場？',['隔天 08:45 開盤','等跌回來再買','馬上追夜盤'],'不用等跌回來：67 筆裡有 28 筆不會回來。'],
 ['抱多單，夜盤跌破停損，怎麼辦？',['不動，隔天開盤還在停損外才出','馬上全部賣掉','加碼攤平'],'多單的停損只看日盤。'],
 ['多單碰到停損出場，要反手放空嗎？',['不用','要，放空 2 天','看心情'],'只有外資期貨 z ≤ −1.5 讓多單出場，才放空 2 天。'],
 ['有做多訊號，但標普二十天跌超過 5%？',['這次不進場','買半倉','VIX 高就加大'],'標普這條最優先，VIX 再高也不進場。'],
 ['已經抱著多單，又出現一次做多訊號？',['不加碼，繼續抱','再買一份','先賣再買'],'新訊號不加碼。補倉只看補滿和補口數那兩條。'],
 ['台指在 200 日線下，做多最多買多少？',['半倉','全倉','1.5 倍'],'長空頭裡外資訊號常常失靈，所以最多半倉、也不加大。'],
 ['放空 2 天，沒碰停損的話什麼時候回補？',['第 2 個交易日收盤後，隔天 08:45','賺錢就先補','等外資轉多'],'到期就補。中間出現做多訊號，也是隔天 08:45 回補。'],
 ['多單的移動停損，會往下移嗎？',['不會，只往上','會，跟著價格走','波動變大就往下'],'用「最高價 − 3×ATR」算，比較高才移。'],
 ['做多的總槓桿，最多幾倍？',['3 倍','2.5 倍','3.75 倍'],'目標 2.5 倍，VIX 加大和補口數都不超過 3 倍。'],
 ['晚了兩天才看到進場訊號，單子還沒出場？',['照常進場，停損用自己的進場價','等跌回來才買','買兩倍補回來'],'回測晚 1～5 天進，平均還有 +0.65～+0.84R。']];
const PATS=['呼嚕呼嚕……','耳朵可以，尾巴不行喵。','摸我比一直看盤好喵。','嗯，再左邊一點。','再摸下去要收保證金了喵。'],FEED=['小魚乾！謝謝喵。','好吃。再一條就好，真的。','這條算補口數喵。','吃飽了。跟倉位一樣，有上限的喵。'];
const CT={base:'calm',key:null,line:'',pat:0,fish:0,q:-1,run:0,tm:0,deck:[]};let CM={};try{CM=JSON.parse(localStorage.getItem('swingCat')||'{}')||{}}catch(e){}
const cmSave=()=>{try{localStorage.setItem('swingCat',JSON.stringify(CM))}catch(e){}};
const mood=(m,ms)=>{$('kt').dataset.mood=m;clearTimeout(CT.tm);if(ms)CT.tm=setTimeout(()=>{$('kt').dataset.mood=CT.base},ms)};
const say=(t,b)=>{$('ktSay').textContent=t;$('ktBtn').innerHTML=(b||[['fish','小魚乾'],['quiz','考我'],['hide','收起','off']]).map(([a,x,c])=>`<button type="button" data-a="${a}" class="${c||''}">${esc(x)}</button>`).join('')};
const fx=(h,c='')=>{const s=document.createElement('span');s.className='kfx '+c;s.innerHTML=h;s.style.setProperty('--dx',Math.round(Math.random()*70-35)+'px');s.addEventListener('animationend',()=>s.remove());$('ktPat').append(s)};
const replay=c=>{const k=$('kt');k.classList.remove(c);void k.getBoundingClientRect();k.classList.add(c);setTimeout(()=>k.classList.remove(c),1300)};
function catLine(v){const h=v.head.replaceAll('|','');
  if(stale())return['worry','資料還沒更新完，先不要看著舊資料下單喵。'];
  if(v.lv==='go')return['go','有單要下！照上面的 1、2、3 慢慢做，做完記得更新部位喵。'];
  if(v.lv==='out')return['worry','該出場了。先把上面的步驟做完，再來摸我。'];
  const P=evPos();if(P?.mine&&P.lev>MAXLEV()+.15)return['worry',`你的部位約 ${P.lev.toFixed(1)} 倍，超過規則上限 ${MAXLEV()} 倍了。去下面拉拉看，跳一下會虧多少。`];
  if(/離停損/.test(h))return['worry','離停損有點近。單子掛好，就不用一直盯著喵。'];
  if(/外資快到/.test(h))return['worry','外資快到出場線了。還沒到就先抱著，明天傍晚再看喵。'];
  if(/快有訊號/.test(h))return['calm','快有訊號了，但還沒成立。先不要搶喵。'];
  if(v.lv==='near')return['worry','照上面那句話做就好喵。'];
  const H=now().getHours();if(H>=23||H<6)return['sleep','單子掛好就去睡喵……Zzz'];
  if(/繼續|空單/.test(h))return['calm','照規則抱著就好。停損單掛好，今天沒你的事喵。'];
  return['calm','今天沒事，什麼都不用做。會等的貓才吃得到魚喵。']}
function catSync(v){const [m,t]=catLine(v);CT.base=m;if(t===CT.key)return;const first=CT.key===null;CT.key=t;if(CT.q>=0)return;mood(m);say(first&&!CM.hi?`我是小季，住在季線上的貓。${t}`:t);if(first){CM.hi=1;cmSave()}}
const peek=on=>{$('cat').classList.toggle('peek',on);$('ktPat').setAttribute('aria-label',on?'叫小季出來':'摸摸小季');CM.peek=on?1:0;cmSave()};
function ask(){if(!CT.deck.length)CT.deck=QZ.map((_,i)=>i).sort(()=>Math.random()-.5);CT.q=CT.deck.pop();const q=QZ[CT.q];mood('go');say(q[0],q[1].map((x,i)=>['a'+i,x,'wide']).sort(()=>Math.random()-.5))}
function act(a){if(a==='fish'){const n=CT.fish++;say(FEED[Math.min(n,3)]);if(n<3){fx(FISH,'fish');setTimeout(()=>{replay('chew');mood('happy',1900)},480)}else mood('sleep',2400)}
  else if(a==='quiz')ask();
  else if(a==='hide'){peek(true);mood(CT.base);$('ktPat').focus({preventScroll:true})}
  else if(a==='end'){CT.q=-1;CT.run=0;mood(CT.base);say(CT.key||'喵。')}
  else if(/^a\d$/.test(a)&&CT.q>=0){const q=QZ[CT.q],ok=a==='a0';CT.run=ok?CT.run+1:0;if(ok){mood('happy');fx(HEART);fx(HEART)}else mood('worry');
    say(ok?`答對了！${q[2]}${CT.run>1?`連對 ${CT.run} 題喵。`:''}`:`不對喵，是「${q[1][0]}」。${q[2]}`,[['quiz','再一題'],['end','先這樣','off']])}}
$('ktPat').innerHTML=catFull();$('jpCat').innerHTML=`<svg class="kt" id="kt2" data-mood="calm" viewBox="88 6 224 276" aria-hidden="true">${catHead('b')}</svg>`;if(CM.peek)peek(true);
$('ktBtn').addEventListener('click',e=>{const b=e.target.closest('button');if(b){const k=b.dataset.a;act(k);if(k!=='hide')$('ktBtn').querySelector('button')?.focus({preventScroll:true})}});
$('ktPat').addEventListener('click',e=>{if($('cat').classList.contains('peek')){peek(false);mood('happy',1500);return}
  if(e.target.closest?.('.tail')){replay('flick');mood('shock',900);if(CT.q<0)say('尾巴不行喵！');return}
  mood('happy',1600);replay('wave');fx(HEART);if(CT.q<0)say(PATS[CT.pat++%PATS.length])});
addEventListener('pointermove',e=>{const k=$('kt'),b=k.getBoundingClientRect();if(b.bottom<0||!b.width)return;const x=e.clientX-b.left-b.width*.5,y=e.clientY-b.top-b.height*.45,d=Math.hypot(x,y)||1,r=Math.min(1,d/120);k.querySelectorAll('.ball').forEach(g=>g.setAttribute('transform',`translate(${(x/d*3.6*r*(g.dataset.m?-1:1)).toFixed(1)} ${(y/d*2.8*r).toFixed(1)})`))},{passive:true});

/* ---------- 拉拉看：台指一次跳 x%，帳戶約變動 倍數 × x%（倍數和突發消息那張卡用同一個） ---------- */
let jpSet=false;const GAPS={dn:[[8,1],[5,5],[3,23]],up:[[8,2],[5,4],[3,17]]};   // 2015 年以來台指日盤開盤跳空次數
function jpPos(){const P=evPos(),p=S.tx.close,a=S.tx.atr,ps=S.postShort,L=S.systems?.txLong||{},H=S.systems?.txShort||{};
  if(!P||!(P.lev>0))return{who:calc()?.hit?'你的單已經碰到停損。下面先假設照規則做多':'沒有台指部位。先假設照規則做多',side:1,lev:split(CAPS.TW,p,szL(levCap(p,a),S.usFilter?.size||1)).lev,stop:p-2*a};
  const st=P.mine?P.c.stop:P.plan?0:P.side>0?L.pos?.stop:ps?.status==='hold'?ps.stop:H.pos?.stop;return{who:P.who,side:P.side,lev:P.lev,stop:st||p-P.side*2*a}}
function jumpShow(){const J=jpPos(),p=S.tx.close,C=CAPS.TW,el=$('jpIn');if(!jpSet)el.value=J.side>0?-3:3;
  const x=+el.value,t=J.lev>0?EVMAX/J.lev:99,r=J.side*J.lev*x,np=p*(1+x/100),bad=x*J.side<0,ax=Math.abs(x),over=bad&&(J.side>0?np<=J.stop:np>=J.stop),big=r<=-EVMAX+.001;
  $('jpWho').textContent=`${J.who}，約 ${J.lev.toFixed(1)} 倍。拉小季的頭，紅色那段是一次虧超過帳戶 15%。`;
  const w=Math.max(0,(10-t)/20*100);$('jpBad').style.cssText=J.side>0?`left:0;width:${w}%`:`right:0;width:${w}%`;
  $('jpCat').style.left=`calc(32px + (100% - 64px)*${(x+10)/20})`;$('kt2').dataset.mood=r>0?'happy':r===0?'calm':big?'shock':'worry';
  const g=(x<0?GAPS.dn:GAPS.up).find(q=>ax>=q[0]),tx=`台指${x<0?'跌':'漲'} ${ax}%，帳戶約 ${pc(r)}`;el.setAttribute('aria-valuetext',x?tx:'不動');
  $('jpOut').innerHTML=`<p class="sm mut">台指 <span class="num">${f0(p)}</span> → <span class="num">${f0(np)}</span>（${x?pc(x):'不動'}）</p><p><span class="big num ${r<0?'neg':r>0?'pos':''}">${r?yuan(C*r/100):'0 元'}</span> <span class="nw">約帳戶的 ${r?pc(r):'0%'}</span></p>
  ${r<=-100?'<p class="sm neg">會虧掉整個帳戶，還要補錢。</p>':''}<p class="sm" style="margin-top:4px">${!x?`停損在 <b class="num">${f0(J.stop)}</b>。往左是跌，往右是漲。`:!bad?'方向對的時候不用做什麼，照規則抱。':over?`會直接跳過停損 <b class="num">${f0(J.stop)}</b>，只能用開盤價出場，虧得比停損多。`:`還沒碰到停損 <b class="num">${f0(J.stop)}</b>，還差 ${f0(Math.abs(np-J.stop))} 點。`}</p>
  <p class="sm mut">${g?`2015 年以來，台指開盤往${x<0?'下':'上'}跳 ${g[0]}% 以上有 ${g[1]} 次，約 2,900 個交易日。`:x?'不到 3% 的跳空比較常見，口數已經把平常的波動算進去了。':''}</p>`}
$('jpIn').addEventListener('input',()=>{jpSet=true;jumpShow()});

/* ---------- 畫面 ---------- */
const OPEN={};                                            // 重畫時保留折疊狀態
document.addEventListener('toggle',e=>{if(e.target.id&&e.target.isConnected)OPEN[e.target.id]=e.target.open},true);
const put=(id,h)=>{$(id).innerHTML=h;$(id).querySelectorAll('details[id]').forEach(d=>{if(OPEN[d.id])d.open=true})};
function usAct(){if(!(CAPS.US>0))return null;const s=S.systems?.soxLong,pe=s?.pending,sl=S.sleeves?.us,C=CAPS.US;
  if(pe&&(pe.action==='enter'||s.pos)){const w=whenOf(pe.signalDate,/散戶/.test(pe.why),true);return{day:w.day,st:[pe.action==='enter'?`${w.day}美股開盤買進 USD <b>約 ${wan(C)} 萬元</b>${+sl?.held>0?'（先賣掉 EWT）':''}`:`${w.day}美股開盤賣掉全部 USD`,esc(pe.why)]}}
  if(sl&&['buy','sell','adjust'].includes(sl.action))return{day:'今晚',st:[sl.action==='sell'?'今晚美股開盤賣掉 EWT':`今晚美股開盤把 EWT ${sl.action==='buy'?'買到':'調整到'}<b>約 ${wan(C*sl.weight)} 萬元</b>`,esc(sl.why)]};return null}
function render(){let v=verdict();const s=stale(),u=usAct(),ev=evAct();
  if(ev){const w=`「${esc(ev.it.title)}」可能讓台指${ev.P.side>0?'往下':'往上'}跳 ${ev.g}%`,c=ev.P.c,st=[`這次只${ev.P.side>0?'買':'放空'}${ev.plan}`,`突發消息：${w}，最多做 ${ev.cap.toFixed(1)} 倍。<b>口數以這一步為準</b>，不要照下面寫的`];
    if(c&&(c.top||c.add)&&(c.top?c.full:c.target)>ev.cap+.05&&/補/.test(v.head))v={lv:'near',head:'先不要補口數，|等消息有結果',sub:`${w}，現在補會超過 ${ev.cap.toFixed(1)} 倍的上限。停損不變：${f0(c.stop)}。`,steps:ev.need?[[ev.keep,'方向不變']]:[]};
    else if(ev.need&&(c||ev.P.plan))v=v.lv==='go'||v.lv==='out'?(c?v:{...v,steps:[st,...(v.steps||[])]}):!c?v:{lv:'go',head:'先減倍數，|方向不變',sub:`${w}，${esc(ev.P.who)} ${ev.P.lev.toFixed(1)} 倍會虧掉帳戶的 ${(ev.P.lev*ev.g).toFixed(0)}%。`,steps:c?[[ev.keep,ev.n?'夜盤就可以減，不用等明天開盤':`微台夜盤就可以平倉，${ev.alt} 等下一個 09:00 開盤買`],[`停損不變：<b>${f0(c.stop)}</b>`,'觸價單口數記得改'],['回來這頁更新口數','']]:[st]}}
  if(u)v=v.lv==='go'||v.lv==='out'?{...v,steps:[...(v.steps||[]),['美國帳戶：'+u.st[0],u.st[1]]]}:{lv:'go',head:`${u.day}|美國帳戶|要下單`,sub:`台灣帳戶：${esc(v.head.replaceAll('|',''))}。${v.sub||''}`,steps:[u.st]};
  $('hero').dataset.lv=v.lv;$('vHead').innerHTML=v.head.split('|').map(x=>x===' '?x:`<span style="display:inline-block">${esc(x)}</span>`).join('');$('vSub').innerHTML=v.sub||'';$('vSteps').innerHTML=(v.steps||[]).map(([a,b])=>`<li><div>${a}${b?`<small>${b}</small>`:''}</div></li>`).join('');$('vSteps').hidden=!(v.steps||[]).length;
  const dt=dates();$('vMeta').innerHTML=`資料：台指和外資 ${md(S.tx.date)}（${wk(S.tx.date)}）收盤・費半 ${md(S.sox?.date)} 美股收盤・頁面同步 ${stamp(SYNC)}${dt.bad.length?`<br><b>還沒更新：${dt.bad.join('、')}</b>`:''}`;
  $('dates').innerHTML=`<ul class="dl">${dt.rows.map(([k,v])=>`<li><span>${k}</span><span>${v}</span></li>`).join('')}</ul>`;$('datesX').textContent=dt.bad.length?`${dt.bad.length} 項還沒更新`:'都是最新的';
  $('plan').innerHTML=planHtml();put('mkBox',mkHtml());put('evBox',evHtml());autoSync(dt);
  const late=!s&&(v.steps||[]).length&&nextWd(S.tx.date)===today()&&now().getHours()>=9;$('stale').hidden=!s&&!late;if(late)$('stale').textContent='這是今天早上開盤的單。還沒做的話現在補做也可以，做完記得更新部位。';if(s)$('stale').textContent=`資料停在 ${md(S.tx.date)}，還沒有 ${md(s)} 的。休市的話不用管，不然請先更新資料再下單。`;
  put('pos',posHtml());put('sig',sigHtml());$('edit').textContent=MY?'修改部位':'填寫部位';$('edit').hidden=editing;
  $('usToday').hidden=!(CAPS.US>0);$('usX').textContent=CAPS.US>0?`淨值 ${wan(CAPS.US)} 萬`:'沒有使用';if(CAPS.US>0)$('usBox').innerHTML=usHtml();
  fairShow();states();sizeShow();$('trk').innerHTML=['txLong','txShort'].concat(CAPS.US>0?['soxLong']:[]).map(trkHtml).join('');catSync(v);jumpShow()}
function modes(v){const d=$('mDir').value;$('mMode').innerHTML=MODES[d].map(([k,t])=>`<option value="${k}">${t}</option>`).join('');$('mMode').value=MODES[d].some(x=>x[0]===v)?v:d==='1'?(S.usFilter?.boost?'boost':S.usFilter?.half?'half':'full'):'post2';$('lEtf').textContent=d==='1'?'正2 買進金額（元，沒有就留空）':'反1 買進金額（元，沒有就留空）'}
function openForm(){editing=true;const m=MY||{dir:S.postShort&&['pending','hold'].includes(S.postShort.status)?-1:1,mul:10,qty:1,px:'',date:'',etf:0,avg:0,mode:''};
  $('mDir').value=String(m.dir);modes(m.mode);$('mMul').value=String(m.mul);$('mQty').value=m.qty;$('mPx').value=m.px||'';$('mEtf').value=m.etf?f0(m.etf):'';$('mAvg').value=m.avg||'';$('mErr').textContent='';
  const ds=(S.txBars||[]).map(b=>b[0]).slice(-45),nx=nextWd(S.tx.date);ds.push(nx);if(m.date&&!ds.includes(m.date))ds.unshift(m.date);ds.reverse();
  $('mDate').innerHTML=ds.map(d=>`<option value="${esc(d)}">${md(d)}（${wk(d)}）</option>`).join('');$('mDate').value=m.date||(today()>=nx?nx:S.tx.date);
  $('mClear').hidden=!MY;$('form').hidden=false;$('edit').hidden=true;$('mDir').focus()}
function closeForm(){editing=false;$('form').hidden=true;render();$('edit').focus()}
$('edit').addEventListener('click',openForm);$('mCancel').addEventListener('click',closeForm);$('mDir').addEventListener('change',()=>modes(''));
$('mClear').addEventListener('click',()=>{MY=null;keep();closeForm()});
$('form').addEventListener('submit',e=>{e.preventDefault();const m={dir:+$('mDir').value,mul:+$('mMul').value,qty:Math.floor(num($('mQty').value)),px:num($('mPx').value),date:$('mDate').value,etf:Math.round(num($('mEtf').value)),avg:num($('mAvg').value),mode:$('mMode').value};
  const er=!(m.px>0)?'請填進場價。':!m.qty&&!m.etf?'口數和 ETF 金額至少要填一個。':Math.abs(m.px/S.tx.close-1)>.6||m.avg&&Math.abs(m.avg/m.px-1)>.6?'進場價和現在的台指差太多，請再確認一次。':'';if(er){$('mErr').textContent=er;return}MY=m;keep();closeForm();$('hPos').scrollIntoView({block:'start'})});
for(const k of ['TW','US']){const el=$('cap'+k);el.addEventListener('input',()=>{const r=el.value.replace(/[^\d]/g,''),v=+r;if(v>=10000||(k==='US'&&r!=='')){CAPS[k]=v;keep();render()}});el.addEventListener('blur',showCaps)}
const TAB={today:'today',rules:'rules',results:'results',long:'rules',short:'rules'};
function route(){const t=TAB[location.hash.slice(1)]||'today';for(const k of ['today','rules','results']){$('p-'+k).hidden=k!==t;k===t?$('t-'+k).setAttribute('aria-current','page'):$('t-'+k).removeAttribute('aria-current')}if(t==='results')draw()}
addEventListener('hashchange',()=>{route();const n=document.querySelector('.tabs').offsetTop;if(scrollY>n)scrollTo(0,n)});
$('fig').addEventListener('pointermove',hover);$('fig').addEventListener('pointerdown',hover);$('fig').addEventListener('pointerleave',unhover);
const ro=new ResizeObserver(()=>draw());ro.observe($('chart'));
showCaps();results();route();render();
setInterval(()=>{if(!editing&&!document.querySelector('#capTW:focus,#capUS:focus'))render()},6e4*5);

(async()=>{const use=n=>Promise.resolve(window.claude?.use?.(n)).catch(()=>null);
  const [db,user]=await Promise.all([use('db'),use('user')]);
  const own=user?await user.isOwner().catch(()=>false):false;if(own){$('refresh').hidden=false;OWN=true}
  if(!db){loaded=true;render();return}
  db.doc('live/signals').onSnapshot(s=>{if(!s.exists)return;const d=s.data()?.data;if(d?.systems&&d.tx&&d.updated>=S.updated){S=d;SYNC=s.data().syncedAt||SYNC;if(!editing)render();if($('refresh').dataset.w){$('refresh').dataset.w='';$('refresh').disabled=false;$('refresh').textContent='已更新'}}},()=>{});
  db.doc('live/eps').onSnapshot(s=>{if(s.exists&&s.data()?.eps){EPS=s.data();fairShow()}},()=>{});
  db.doc('live/events').onSnapshot(s=>{if(s.exists&&s.data()?.checkedAt){EV=s.data();if(!editing)render()}},()=>{});
  const id=user?await user.id().catch(()=>null):null;if(!id){loaded=true;render();return}
  const P=db.doc('data/users/'+id+'/prefs');let tm=null,busy=false,ok=false;
  const flush=async()=>{if(busy){tm=setTimeout(flush,400);return}busy=true;try{await P.set({caps:{TW:CAPS.TW,US:CAPS.US},myPos:MY})}catch(e){}busy=false;tm=null};
  P.onSnapshot(s=>{if(s.metadata?.fromCache&&!s.exists)return;if(!ok){ok=true;save=()=>{clearTimeout(tm);tm=setTimeout(flush,600)}}
    loaded=true;if(s.exists&&!tm&&!busy&&!editing){take(s.data());try{localStorage.setItem('swing2',JSON.stringify({caps:CAPS,myPos:MY}))}catch(e){}showCaps()}if(!editing)render()},()=>{loaded=true;render()});
})();
function autoSync(dt){   // 打開頁面時資料舊了（有新資料該出來了）就自動同步一次；每 30 分鐘最多一次
  if(!OWN||!dt.bad.some(k=>['台指收盤','外資期貨 z','費半收盤'].includes(k))||$('refresh').dataset.w)return;
  let t=0;try{t=+localStorage.getItem('swingAuto')||0}catch(e){}if(Date.now()-t<18e5)return;try{localStorage.setItem('swingAuto',String(Date.now()))}catch(e){}sync()}
$('refresh').addEventListener('click',()=>sync());
async function sync(){const b=$('refresh');b.disabled=true;b.textContent='更新中，約 2 分鐘';b.dataset.w='1';
  try{const m=await window.claude?.use?.('mcp');if(!m)throw 0;const s=await m.server('Claude Code Remote');await s.fire_trigger({trigger_id:TRIG})}catch(e){b.dataset.w='';b.disabled=false;b.textContent='更新失敗，再試一次';return}
  setTimeout(()=>{if(b.dataset.w){b.dataset.w='';b.disabled=false;b.textContent='更新資料'}},24e4)}
}
