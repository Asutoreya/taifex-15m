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
const HOL=u=>S.hol?.[u?'us':'tw']||[],isTd=(d,u)=>![0,6].includes(pd(d).getDay())&&!HOL(u).includes(d);   // 休市日由 tools/mktdays.py 帶進來（颱風假沒有）
const nextWd=(s,u)=>{let d=addD(s,1);while(!isTd(d,u))d=addD(d,1);return d},prevWd=(s,u)=>{let d=addD(s,-1);while(!isTd(d,u))d=addD(d,-1);return d};
const friOf=s=>addD(s,(12-pd(s).getDay())%7);                                   // CFTC 部位那週的週五：下一個開盤執行
const md=s=>s?+String(s).slice(5,7)+'/'+ +String(s).slice(8,10):'—';
const now=()=>{const d=new Date();return new Date(d.getTime()+(d.getTimezoneOffset()+480)*6e4)};   // 一律用台北時間（看的人在日本也一樣）
const today=()=>ymd(now());
const num=s=>+String(s).replace(/[^\d.]/g,'')||0;
const LEV=2.5,RISK=.15;
/* 小帳戶倍數（signals.json 的 small；2026/12/25 起進場的單）：淨值低於 100 萬 → 倍數 ×1.5、總槓桿最多 3.75 倍，做多和外資轉空後放空都算。進場時決定，抱到出場不換。算法同 tools/swing.py 的 tier() */
let SMOFF=false;const inSmall=()=>!!S.small&&CAPS.TW>0&&CAPS.TW<S.small.cap,small=()=>inSmall()&&!SMOFF;   // small：平常用 1.5 倍（行情差時也先關掉）
/* 倍數（同 tools/swing.py 的 tier()）：行情差＝0.8 倍、最多 2.4 倍；不然帳戶低於 100 萬＝1.5 倍、最多 3.75 倍；其他＝1 倍、最多 3 倍。
   行情差＝規則帳戶（標準倍數）從最高點回檔 15% 以上，回到 5% 以內恢復（signals.json 的 lev8；2026/12/25 起是正式規則）。cutAt：那天開盤進場的單是不是（同 signals.py cut_at） */
const K8=()=>S.lev8?.k||.8,on8=()=>!!S.lev8?.on,cutAt=d=>(S.lev8?.spans||[]).some(([a,b])=>a<d&&(!b||d<=b));
const TK=()=>on8()?K8():small()?S.small.k:1,mxOf=k=>k>1&&S.small?S.small.max:+((S.maxLev||3)*Math.min(1,k)).toFixed(2);
const parts=()=>1,CPT=()=>CAPS.TW/parts();   // 2026/12/28 起不分三份、不做避險三腳，不論資金多少（同 tools/swing.py 的 SPLIT＝False）；要恢復才改回 S.spread&&CAPS.TW>=S.spread.cap?3:1
const MAXLEV=()=>mxOf(TK()),szL=(L,k,mx=MAXLEV())=>Math.min(L*k,mx),NIGHTK=()=>S.postNightK??.5;   // 多單總槓桿上限 3 倍；空單夜盤緊急停損＝停損＋0.5 ATR（2026/12/20 起）

/* 外資連買加大（signals.json 的 boost；2026/12/30 起，算法同 tools/swing.py 的 z_sum、want_boost、boost_lev）：抱多單或明天要進場時，外資期貨 z 最近 5 個交易日（含今天）加起來 ≥ +7.5
   → 下一個開盤實際槓桿 ×1.5，總槓桿上限不變，一筆單只加一次，停損不變；和補倉、補口數同一天就先補再加。BSN＝現在的加總（外資資料還沒到＝null） */
const BO=()=>S.boost?.sum?S.boost:null,BSN=()=>{const b=BO();return b&&b.now!=null&&b.date===S.tx.date?+b.now:null},BSW=()=>`最近 ${BO().n} 個交易日加起來 <b class="nw">≥ +${BO().sum}</b>`;
const EK=()=>{const p=S.systems?.txLong?.pending;return p?.action==='enter'&&p.boost&&BO()?BO().k:1};   // 進場的訊號日就到了：一進場就用 1.5 倍

/* ---------- 個人設定（只存在自己的帳號底下） ---------- */
const CAPS={TW:400000,US:0};let MY=null,save=()=>{},editing=false,loaded=false;
const keep=()=>{try{localStorage.setItem('swing2',JSON.stringify({caps:CAPS,myPos:MY,noSmall:SMOFF}))}catch(e){}save()};
function take(d){if(!d)return;if('noSmall' in d)SMOFF=!!d.noSmall;if(d.caps)for(const k of ['TW','US'])if(Number.isFinite(+d.caps[k])&&(+d.caps[k]>0||k==='US'))CAPS[k]=+d.caps[k];
  if('myPos' in d){const m=d.myPos;MY=m&&+m.px>0&&m.date?{dir:+m.dir<0?-1:1,mul:+m.mul||10,qty:Math.max(0,+m.qty||0),px:+m.px,date:String(m.date),etf:Math.max(0,+m.etf||0),avg:Math.max(0,+m.avg||0),mode:m.mode||'own',...(+m.tk>0?{tk:+m.tk}:{}),...(m.bo?{bo:String(m.bo)}:{})}:null}}
try{take(JSON.parse(localStorage.getItem('swing2')||'null'))}catch(e){}
const showCaps=()=>{for(const k of ['TW','US'])if(document.activeElement!==$('cap'+k))$('cap'+k).value=f0(CAPS[k])};

/* ---------- 口數：和 tools/swing.py 的 lev_cap、split 一樣 ---------- */
const levCap=(p,a,l=LEV,r=RISK)=>a?Math.min(l,r/(2*a/p)):l,levT=(p,a,k=TK())=>levCap(p,a,LEV*k,RISK*k);   // levT：這個帳戶的全倉目標槓桿
function split(C,p,L){const one=p*10,q=Math.floor(C*L/one+1e-9),cash=Math.max(0,C*.9-q*one*.1);let e=Math.min((C*L-q*one)/2,cash);e=e>=10000?Math.round(e/1000)*1000:0;return{q,e,lev:C?(q*one+2*e)/C:0}}
const lots=s=>[s.q?`微台 <b class="nw">${f0(s.q)} 口</b>`:'',s.e?`正2 <b class="nw">約 ${wan(s.e)} 萬元</b>`:''].filter(Boolean).join('＋')||'資金太少，買不到';
const POSTK=()=>S.postK||1.25,postL=(p,a)=>{const x=levT(p,a)*POSTK();return TK()>1?Math.min(x,S.small.max):x},shortQ=(C,p,a)=>Math.floor(C*postL(p,a)/(p*10)+1e-9);
/* 外資轉空後放空：進場那天外資單日回補超過門檻（前 60 天單日變化標準差的 0.5 倍）→ 只放空 1 天（2026/12/23 起，同 signals.py 的 POST_CUT_K） */
const CUTK=()=>S.postCutK??.5,dayOf=d=>{const r=(S.foreignDay?.rows||[]).find(x=>x[0]===d);return r?{chg:+r[1],line:+r[2],cut:!!r[3]}:null},cutLine=()=>S.foreignDay?.next?`${f0(S.foreignDay.next)} 口`:'門檻';
const chgTxt=x=>`外資單日${x.chg>=0?'回補':'加空'} ${f0(Math.abs(x.chg))} 口`,cutWhy=x=>`放空第 1 天${chgTxt(x)}，${x.cut?`超過門檻 ${f0(x.line)} 口，所以只放空 1 天`:`沒有超過回補門檻 ${f0(x.line)} 口，抱滿 2 天`}`;
const shortTxt=()=>{const p=S.tx.close,a=S.tx.atr,q=shortQ(CPT(),p,a);return q?`微台 <b class="nw">${f0(q)} 口</b>`:`00632R <b class="nw">約 ${wan(CPT()*Math.min(1,postL(p,a)))} 萬元</b>（不夠 1 口微台）`};
function retailQ(){const C=CAPS.TW,p=S.tx.close,a=S.tx.atr;let q=Math.floor(C*levCap(p,a,1.25,.075)*Math.min(1,TK())/(p*10)+1e-9);if(!q&&2*a*10<=.15*C)q=1;return q}   // 同 signals.py retail_lots
/* 抱 0050 用小型 0050 期貨：一口＝1,000 股，四捨五入（同 signals.py srf_lots） */
const srfQ=(C,w)=>{const p=+S.etf?.close;return p?Math.floor(C*w/(p*1000)+.5):0},srf=(C,w)=>{const q=srfQ(C,w);return q?`小型 0050 期貨 <b class="nw">${f0(q)} 口</b>`:`0050 零股 <b class="nw">約 ${wan(C*w)} 萬元</b>（不夠 1 口小型 0050 期貨）`};

/* ---------- 行情差（0.8 倍）、檢查線、暫停線 ---------- */
const TRK=()=>{const t=S.systems?.txLong?.track||{};return small()&&t.small?{...t,...t.small,mine:true}:t};   // 檢查線、暫停線看哪個規則帳戶：低於 100 萬看 1.5 倍那一份
function l8Html(){const v=S.lev8;if(!v||v.dd==null)return'';const d=Math.abs(v.dd*100),X=x=>Math.min(100,x/40*100),on=!!v.on,t=TRK(),a=t.mode==='acct'&&t.acct,q=a?Math.abs(a.dd*100):0,ck=Math.abs(t.checkPct||25),sp=Math.abs(t.stopPct||35),lv={stop:['先暫停','bad'],fail:['規則失效','bad'],check:['要檢查','near']}[t.level]||['正常','ok'],m=(id,x,z,lab)=>`<div class="mt" role="img" aria-label="${lab}">${z.map(([l,r,c])=>`<i class="${c}" style="left:${X(l)}%;${r>=40?'right:0':`width:${X(r)-X(l)}%`}"></i>`).join('')}${z.slice(1).map(([l])=>`<em style="left:${X(l)}%">${l}%</em>`).join('')}<b style="left:${X(x)}%"></b></div>`;
  return `<div class="sig" id="l8"><div class="t"><span>規則帳戶離最高點<b class="v">${d.toFixed(1)}%</b><span class="dt">${md(v.date)} 收盤，標準倍數。最高點在 ${md(v.peakDate)}${v.lowDate&&d+1<Math.abs(v.low*100)?`，中間最多掉過 ${Math.abs(v.low*100).toFixed(1)}%（${md(v.lowDate)}）`:''}</span></span><span class="pill ${on?'near':'ok'}">${on?`只用 ${K8()} 倍`:'正常'}</span></div>
${m('a',d,[[0,15,'g'],[15,40,'y']],`離最高點 ${d.toFixed(1)}%，15% 起下一筆只用 ${K8()} 倍`)}
${on?`<div class="box y" style="margin-top:0"><b>行情差：下一筆進場起只用 ${K8()} 倍${inSmall()&&!SMOFF?`，小帳戶的 ${S.small.k} 倍先關掉`:''}。</b><br><span class="sm">口數都已經算好。回到離最高點 ${-v.offAt}% 以內就恢復</span></div>`:`<p><b>掉到 ${-v.onAt}% 以上，下一筆只用 ${K8()} 倍。</b></p>`}</div>
${a?`<div class="sig" id="l8s"><div class="t"><span>暫停線${t.mine?`（用你的 ${S.small.k} 倍算）`:''}<b class="v">${q.toFixed(1)}%</b><span class="dt">${md(S.ruleAccount?.start||a.start)} 起照規則做，離最高點掉了多少</span></span><span class="pill ${lv[1]}">${lv[0]}</span></div>
${m('b',q,[[0,ck,'g'],[ck,sp,'y'],[sp,40,'r']],`離最高點 ${q.toFixed(1)}%，${ck}% 要檢查，${sp}% 暫停`)}
${t.level&&t.level!=='ok'?`<div class="box ${lv[1]==='bad'?'r':'y'}" style="margin-top:0"><b>${esc(t.text)}</b></div>`:`<p><b>掉到 ${ck}% 要檢查，掉到 ${sp}% 就先暫停進場。</b></p>`}</div>`:''}`}
const l8How=()=>S.lev8?`<details class="in2" id="l8How"><summary>什麼時候只用 0.8 倍、什麼時候暫停</summary><div class="bd sm"><p><b>只用 0.8 倍</b>：規則帳戶（標準倍數）收盤從最高點掉 15% 以上，下一筆台指進場起只用 0.8 倍，做多、放空都算。小帳戶的 1.5 倍也先關掉，所以一樣是 0.8 倍。<br><b>恢復</b>：回到離最高點 5% 以內，下一筆就恢復。<br>已經抱著的單不動；0.8 倍時進場的單，之後補口數也只補到 0.8 倍。0050、當沖單、夜盤單、美國帳戶都不變。</p>
<p><b>暫停線看你自己的倍數。</b>帳戶 100 萬以上看標準倍數的規則帳戶：掉 25% 要檢查，掉 35% 先暫停。低於 100 萬看 1.5 倍的：掉 30% 要檢查，掉 35% 先暫停。以前只看標準倍數，等它掉 35%，1.5 倍的帳戶已經掉約 43%。<br>用 81 組鄰近參數算，訊號有效的話，1.5 倍這條暫停線約 100 年才會誤停一次；訊號沒用的話，平均 3 年就會停下來。</p>
<p><b>0.8 倍能做什麼</b>：規則慢慢失效、一筆接一筆賠的時候少賠。模擬 50 萬開始、每月存 2 萬、做 5 年，帳戶掉 35% 以上的機率：訊號剩六成時 9% → 3%，大盤也普通時 36% → 12%，訊號完全沒用時 48% → 23%。<br><b>它擋不住</b>：前面的 15%，還有突然大跌。</p>
<p>2018 年 8 月起回測，年化從 ${BT.steps.at(-2)[2].toFixed(1)}% 變 ${BT.steps.at(-1)[2].toFixed(1)}%，最大回檔一樣是 ${Math.abs(BT.steps.at(-1)[3])}%。只成立過 ${BT.spans.length} 次：${BT.spans.map(([a,b])=>`${a.slice(0,4)}/${md(a)}～${b?md(b):'現在'}`).join('、')}，影響 ${BT.cutN} 筆單。</p><p>為什麼不看大盤：試過 26 種看大盤的標準（均線、VIX、波動等），都沒有比不挑時機、少做一樣多好。</p><p class="mut">看的是照規則做的帳戶（0.8 倍從 2026/6/1 算起、暫停線從 12/10 算起，不含成本），不是你自己的淨值。開始、恢復、要檢查、要暫停都會推播。</p></div></details>`:'';

/* ---------- 這個金額，每種情況買多少、放空多少（算法和下單步驟同一套） ---------- */
function smHtml(){const q=S.small;if(!q||!inSmall())return q?`<p class="sm mut" style="margin-top:6px">帳戶 ${wan(q.cap)} 萬以上，用標準倍數。</p>`:'';const on=small();
  return `<div class="sw"><label><span><b>小帳戶倍數</b><small>${on?on8()?`開著，但現在是行情差，先關掉：只用 ${K8()} 倍`:`開著：倍數乘 ${q.k}，最多 ${q.max} 倍`:'關著：標準倍數，最多 '+(S.maxLev||3)+' 倍'}</small></span><input type="checkbox" role="switch" id="smT"${on?' checked':''}></label>
<details class="in2" id="smHow"><summary>誰適合開、會多冒多少險</summary><div class="bd sm"><p><b>適合</b>：每個月固定存錢進來的人。帳戶小的時候，存進來的錢占比大，虧了比較補得回來。沒有固定存錢就關掉。</p><p><b>代價</b>：碰一次停損，全倉最多虧帳戶的 22.5%（標準 15%），VIX 加大那種最多約 34%。跳空也虧更多：台指一次跳 10%，3.75 倍會虧掉 37.5%。</p><p><b>模擬</b>：50 萬開始、每月存 2 萬，5 年後的中間結果多約 2～6%。帳戶掉 35% 以上的機率也多一點：大盤普通時 11% → 12%，訊號完全沒用時 19% → 23%。真正拉開的是前面幾年，後面資金過了 ${wan(q.cap)} 萬就一樣了。</p><p>規則帳戶離最高點 15% 以上（行情差）時會自動先關掉，恢復後再打開。到了 ${wan(q.cap)} 萬，下一筆自動用標準倍數；已經抱著的單不改。美國散戶放空、0050、當沖單、夜盤單、美國帳戶都不加大。</p></div></details></div>`}
function planHtml(){const C=CPT(),p=S.tx.close,a=S.tx.atr,L=levT(p,a),f=FNOW(),ps=S.postShort,e=S.etf,tw=S.sleeves?.tw,cur=f.skip?'skip':f.boost?'boost':f.half?'half':'full';
  const st=l=>`約 ${l.toFixed(1)} 倍，碰一次停損約虧 ${wan(l*C*2*a/p)} 萬元（${(l*200*a/p).toFixed(0)}%）`,row=(n,q,w,tag)=>`<li${tag?' class="on"':''}><b>${n}${tag?`<span class="pill ok">${tag}</span>`:''}</b><span class="q">${q}</span><small>${w}</small></li>`,ul=(h,r)=>`<div><h3>${h}</h3><ul class="plan">${r.join('')}</ul></div>`;
  const ek=DN()?1:EK(),lg=(n,k,key,w)=>{const s=split(C,p,szL(L,k*ek));return row(n+(ek>1?'（外資連買，已加大）':''),lots(s),`${w}。${s.q||s.e?st(s.lev):''}`,cur===key?'有訊號就買這個':'')};
  const long=[lg('全倉',1,'full','台指在 200 日線上，費半離 200 日線 +10% 以上'),lg('半倉',.5,'half','台指在 200 日線下，或費半離 200 日線不到 +10%'),lg('VIX 加大',1.5,'boost','VIX 25 以上，而且台指在季線和 200 日線上'),row('不買','0','標普 500 二十天跌超過 5%，有訊號也不進場',cur==='skip'?'現在有訊號也不買':'')];
  if(BO()){const c=calc(),my=c&&c.boTo&&!c.zx&&!c.hit,n=BSN();long.push(row('抱著時外資連買',!my?'現有口數 × 1.5':c.boDone?'加過了，不再加':c.boMx?'已經在上限，不用買':c.top||c.add?'和補倉一起買，看最上面':c.to(c.boTo()).buy.replace('已經夠了，',''),`外資期貨 z ${BSW()}${n==null?'':`（現在 ${sg(n)}）`}，隔天 08:45 加大 1.5 倍。停損不變，總槓桿最多 ${my?c.mx:MAXLEV()} 倍，一筆單只加一次`,my&&c.bo?`${whenOf(S.tx.date).day}加大`:''))}
  const q=shortQ(C,p,a),rq=retailQ(),D=DN(),pt=(D?{pending:'規則正在放空',hold:'規則正在放空'}:{pending:`規則${twDay(S.tx.date)}放空`,hold:'規則正在放空',cover:`規則${twDay(S.tx.date)}回補`})[ps?.status]||'';
  const sh=[row('外資轉空後放空',shortTxt(),`外資期貨 z ≤ −1.5，規則的多單出場，同一個開盤放空，抱 1～2 天。${st(q?q*p*10/C:1)}`,pt),row('美國散戶放空',rq?`微台 <b class="nw">${f0(rq)} 口</b>`:'不夠 1 口，不做',`美國散戶 z ≥ +1.5，而且台指在季線下。${rq?st(rq*p*10/CAPS.TW):''}`,S.systems?.txShort?.pos&&!(D&&S.systems.txShort.pending?.action==='exit')?'規則正在放空':'')];
  const w=tw?.weightIf??0,on=+tw?.held>0,et=e&&tw?ul('沒有台指部位時',[row('0050',e.above||on?srf(C,on?tw.held:w):'先不買',`0050 收盤在季線上才買，隔天 08:45 用小型 0050 期貨買到帳戶的 ${Math.round((on?tw.held:w)*100)}%。${e.above||on?`1 口約 ${wan(e.close*1000)} 萬元`:`現在在季線下，放現金。站上季線的話買${srf(C,w)}`}`,on?'規則正抱著':'')]):'';
  const us=CAPS.US>0?ul('美國帳戶',[row('USD（費半兩倍）',`約 <b class="nw">${wan(CAPS.US)} 萬元</b>`,'外資期貨 z ≥ +1.5，或美國散戶 z ≤ −1.5。全部買，美股開盤下單')]):'';
  const v8=S.lev8,h8=!v8||v8.dd==null?'':v8.on?`<div class="box y"><b>行情差：下一筆只用 ${K8()} 倍</b><br><span class="sm">規則帳戶離最高點 ${Math.abs(v8.dd*100).toFixed(1)}%，超過 ${-v8.onAt}%。回到 ${-v8.offAt}% 以內恢復。下面的口數都已經算好，已經抱著的單不動。</span></div>`:`<p class="sm mut" style="margin-top:6px">現在用<b>${small()?` ${S.small.k} 倍`:'標準倍數'}</b>。規則帳戶離最高點 ${Math.abs(v8.dd*100).toFixed(1)}%，掉到 ${-v8.onAt}% 以上，下一筆只用 ${K8()} 倍。</p>`,p3=parts()>1?`<div class="box"><b>帳戶 100 萬以上分三份，下面是一份（${wan(C)} 萬）買多少</b><br><span class="sm">看 5 天的這一份照最上面那句話做；看 4 天、6 天的在<a href="#secSp" data-j="secSp">「另外兩份」</a>。美國散戶放空用整個帳戶算。</span></div>`:'';
  return `${smHtml()}${h8}${p3}<p id="eq2" style="margin-top:10px">微台 1 口約等於 <b class="nw">${wan(p*5)} 萬元</b>的正2<br><span class="sm mut">台指 ${f0(p)} 點 × 5（${md(S.tx.date)} 收盤，每天會變）</span></p><div class="two">${ul('做多：外資轉多，隔天 08:45 買',long)}<div>${ul('放空',sh)}${et}${us}</div></div><p class="sm mut" style="margin-top:10px">停損設在成交價的 ${f0(2*a)} 點外（多單在下面、空單在上面）。正2＝00631L，09:00 開盤買。用 ${md(S.tx.date)} 收盤和波動算，每天會變；要下單那天以最上面那句話為準。${evItems().length&&!evOld()?'<b>現在有突發消息，倍數可能要再減，看下面那張卡。</b>':''}</p>`}

/* ---------- 日期 ---------- */
function whenOf(sig,retail,us){const ex=nextWd(retail?friOf(sig):sig,us),t=today(),d=ex===t?(us?'今晚':'今天'):ex===addD(t,1)?(us?'明晚':'明天'):`${md(ex)}（${wk(ex)}）${us?'晚上':''}`;return{ex,past:ex<t,day:d}}
/* 那個開盤過了沒：過了就不能再寫「下一個開盤要做」。台指 08:45，美股 22:30／21:30 */
const did=(sig,us,retail)=>{const w=whenOf(sig,retail,us);return w.past||w.ex===today()&&mins()>=(us?(usOpen(w.ex)==='22:30'?1350:1290):525)},DN=()=>did(S.tx.date);
/* 下一個訊號日的美股濾網（最新美股收盤）；S.usFilter 是最後一個訊號日的，只給還沒執行的單用 */
const NX=()=>S.usNext||S.usFilter||{},FNOW=()=>S.systems?.txLong?.pending?.action==='enter'&&!DN()?S.usFilter||{}:NX();
const mins=()=>now().getHours()*60+now().getMinutes();
function expTW(){let e=today();if(!isTd(e)||mins()<1050)e=prevWd(e);return e}   // 台股資料：17:30 以後算今天
function expUS(){let e=addD(today(),-1);if(mins()<370)e=addD(e,-1);while(!isTd(e,1))e=addD(e,-1);return e}   // 美股收盤：台北 06:10 以後算昨天的美股
function stale(){const e=expTW();return S.tx.date<e?e:null}
function usOpen(d){const y=+d.slice(0,4),sun=(m,n)=>{const x=new Date(y,m-1,1);x.setDate(1+(7-x.getDay())%7+7*(n-1));return ymd(x)};return d>=sun(3,2)&&d<sun(11,1)?'21:30':'22:30'}
const usDay=s=>{const x=nextWd(s,1);return{d:x,t:usOpen(x),txt:`${x===today()?'今晚':x===addD(today(),1)?'明晚':`${md(x)}（${wk(x)}）晚上`} ${usOpen(x)}`}};
const twDay=s=>{const x=nextWd(s);return x===today()?'今天':x===addD(today(),1)?'明天':`${md(x)}（${wk(x)}）`};
const stamp=s=>{if(!s)return'—';let d=new Date(s);d=new Date(d.getTime()+(d.getTimezoneOffset()+480)*6e4);return isNaN(d)?String(s).slice(5,16).replace('T',' '):`${d.getMonth()+1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`};
// 規則每週用一份 CFTC：週六 06:13 以後應該要有這週的，之前是上週的
const retLate=()=>{const t=today(),w=pd(t).getDay(),k=w===6&&mins()>=375?5:w===6?12:w===0?6:w+6;return!!S.retail?.report&&S.retail.report<addD(t,-k)};
// 已經公布、規則還沒用到的那份 CFTC（signals.json 的 retail.next）：先顯示預估，週六早上才算進規則
const RN=()=>{const n=S.retail?.next;return n&&n.z!=null&&n.useAt>=today()?n:null};
const rnHit=n=>n.z<=-1.5||n.z>=1.5&&S.tx.close<S.tx.ma60;
function rnHtml(){const n=RN();if(!n)return'';const X=S.systems?.soxLong,w=`${md(n.useAt)}（${wk(n.useAt)}）早上`,d=x=>`${md(x)}（${wk(x)}）`;
  const hit=n.z<=-1.5?(X?.pos?'過了 −1.5，但規則已經抱著 USD，不會加買。':`過了 −1.5：${d(n.act)}晚上 ${usOpen(n.act)} 美股開盤買 USD。`)+(S.systems?.txShort?.pos?`台指空單 ${d(n.actTw)} 08:45 回補。`:''):n.z>=1.5?(S.tx.close<S.tx.ma60?`過了 +1.5，而且台指在季線下：${d(n.actTw)} 08:45 放空。`:'過了 +1.5，但台指在季線上，不做。'):'沒有過門檻。';
  return `<div class="box ${rnHit(n)?'y':''}" style="margin-top:0;margin-bottom:12px"><b>新報告已收到，預估 z ${sg(n.z)}</b><br><span class="sm">${md(n.report)} 的部位。${w}才算進規則，${n.final?'這週五不出報告，就用這份':'週六清晨還會再出一份，以那份為準'}。照這份算，${hit}${rnHit(n)?'現在先不用動作。':''}</span></div>`}
function dates(){const e=expTW(),u=expUS(),R=[],late=(d,x)=>d&&d<x?` <b class="neg">晚了，應有 ${md(x)}</b>`:'';
  R.push(['台指收盤',`${md(S.tx.date)}（${wk(S.tx.date)}）${late(S.tx.date,e)}`],['外資期貨 z',`${md(S.foreign?.date)}${late(S.foreign?.date,e)}`],['外資選擇權 z',`${md(S.optForeign?.date)}${late(S.optForeign?.date,e)}`]);
  R.push(['費半收盤',`${md(S.sox?.date)} 美股${late(S.sox?.date,u)}`],['標普 500、費半離 200 日線',`${md(NX().usDate)} 美股${late(NX().usDate,u)}`],['VIX',`${md(NX().vixDate)} 美股${late(NX().vixDate,u)}`],['0050',`${md(S.etf?.date)}${late(S.etf?.date,e)}`],['美國散戶 z',`${md(S.retail?.report)} 的部位${retLate()?' <b class="neg">晚了</b>':RN()?`（${md(RN().report)} 的已收到，${md(RN().useAt)} 早上才換）`:''}`]);
  if(S.fair?.date)R.push(['加權指數（公道價）',`${md(S.fair.date)}${late(S.fair.date,e)}`],['美國 10 年債',md(S.fair.y10Date)]);const ep=[EPS?.updated,S.fair?.inputsUpdated].filter(Boolean).sort().pop();if(ep)R.push(['EPS 預估',`${md(ep)} 整理${ep<addD(today(),-10)?' <b class="neg">晚了</b>':'（每週日更新）'}`]);if(S.health?.date)R.push(['規則健康檢查',`${md(S.health.date)}${S.health.behind>=2?' <b class="neg">落後，資料沒到齊</b>':''}`]);if(evAt())R.push(['突發消息檢查',`${stamp(EV.checkedAt)}${evOld()?' <b class="neg">晚了</b>':''}`]);
  return{rows:R,bad:R.filter(r=>/晚了/.test(r[1])).map(r=>r[0])}}
function mkHtml(){const L=S.systems?.txLong||{},X=S.systems?.soxLong||{},H=S.systems?.txShort||{},ps=S.postShort,z=S.foreign?.z,c=S.tx.close,x=S.sox?.close,blk=[];
  const row=(k,v,w)=>`<li><div class="c">${k}</div><div class="a">${v}</div>${w?`<div class="w">${w}</div>`:''}</li>`,TW='日盤 08:45–13:45',US=`台北 ${usOpen(today())}–${usOpen(today())==='22:30'?'05:00':'04:00'}`;
  // 台指
  let st,r=[];const p=L.pos,pe=L.pending,D=DN(),T0=`${twDay(S.tx.date)} 08:45`,A2=2*S.tx.atr,out=p&&pe?.action==='exit'&&D,cov=ps?.status==='cover'&&D,hx=H.pos&&H.pending?.action==='exit'&&D,hw=whenOf(H.pending?.signalDate||S.tx.date,true);
  if(p&&!out){st=`抱多單：${md(p.entryDate)} 進場 ${f0(p.entry)}${p.size<1?'（半倉）':p.size>1?'（VIX 加大）':''}，現在 ${f0(c)}（${pc((c/p.entry-1)*100)}）`;
    r.push(row(`日盤盤中跌到 <b class="num">${f0(p.stop)}</b>`,`馬上賣（${TW}；正2 只能 09:00–13:30 賣）`,'停損只看日盤：夜盤跌破不用動，隔天 08:45 開盤還在停損外才賣'));
    r.push(row(`外資期貨 z ≤ −1.5（現在 ${sg(z)}）`,pe?.action==='exit'?`<b>${twDay(S.tx.date)} 08:45 賣出</b>，同一開盤放空 1～2 天`:'隔天 08:45 賣出，同一開盤放空 1～2 天'));
    const lv=small()&&L.lev?.small||L.lev,bn=pe?.boost&&!lv?.boost;                    // 小帳戶那一份可能已經在上限
    if(pe&&['topup','add'].includes(pe.action))r.push(row((pe.action==='topup'?'半倉補滿條件到了':'補口數條件到了')+(bn?'，外資也連買':''),D?`${T0} 已補，新的口數收盤後更新`:`<b>${T0} 補${bn?'，再加大 1.5 倍':''}</b>`));
    else if(pe?.action==='boost'&&bn)r.push(row(`外資連買：外資期貨 z ${BO()?BSW():'加總到了'}（${sg(BSN())}）`,D?`${T0} 已加大，新的口數收盤後更新`:`<b>${T0} 加大 1.5 倍</b>，停損不變`));
    else if(BO()&&L.lev){const b=lv.boost;r.push(row(`外資期貨 z ${BSW()}${BSN()==null?'':`（現在 ${sg(BSN())}）`}`,b?'不再加，一筆單只加一次':'隔天 08:45 加大 1.5 倍，停損不變',b?`${md(b.date)} ${b.full?'到過了，那時槓桿已經在上限':'已經加過'}`:''))}}
  else if(!p&&pe?.action==='enter'&&D){st=`抱多單：${T0} 進場，成交價和停損收盤後更新`;r.push(row(`日盤盤中跌到 <b class="num">成交價 − ${f0(A2)}</b>`,`馬上賣（${TW}）`))}
  else if(pe?.action==='enter'){st=`空手，<b>${twDay(S.tx.date)} 要進場</b>`;r.push(row(esc(pe.why),`<b>${twDay(S.tx.date)} 08:45 買微台、09:00 買正2</b>`))}
  else if(ps&&['pending','hold','cover'].includes(ps.status)&&!cov){st=ps.status==='pending'&&D?`外資轉空後放空中：${T0} 進場，成交價收盤後更新`:ps.status==='pending'?`<b>${twDay(S.tx.date)} 08:45 放空</b>，抱 1～2 天`:`外資轉空後放空中：${md(ps.entryDate)} 進場 ${f0(ps.entry)}，現在 ${f0(c)}（${pc((1-c/ps.entry)*100)}）`;
    if(!ps.stop)r.push(row(`日盤盤中漲到 <b class="num">成交價 ＋ ${f0(A2)}</b>`,'馬上回補',`夜盤緊急停損：成交價 ＋ ${f0((2+NIGHTK())*S.tx.atr)}`));if(ps.stop)r.push(row(`日盤盤中漲到 <b class="num">${f0(ps.stop)}</b>`,`馬上回補（${TW}）`,`夜盤漲過這裡先不用動，隔天 08:45 開盤還在停損外才回補${ps.nightStop?'；漲到下面的緊急停損才在夜盤回補':''}`));if(ps.nightStop)r.push(row(`夜盤漲到 <b class="num">${f0(ps.nightStop)}</b>`,'夜盤就回補（緊急停損，夜盤 15:00–05:00）'));
    const d1=ps.day1&&{chg:+ps.day1.chg,line:+ps.day1.line,cut:!!ps.cut},go=`<b>${twDay(S.tx.date)} 08:45 回補</b>`;
    if(ps.status==='cover')r.push(row(ps.cut&&d1?'第 1 天外資大量回補':'第 2 個交易日收盤了',go,ps.cut&&d1?cutWhy(d1):''));
    else{if(!d1)r.push(row(`第 1 天收盤，外資單日回補超過 <b class="num">${cutLine()}</b>`,'隔天 08:45 回補，只放空 1 天',ps.status==='hold'?'第 1 天的外資資料還沒到，約 17:13 更新':'門檻會跟著外資最近的波動變'));r.push(row('第 2 個交易日收盤','隔天 08:45 回補',d1?cutWhy(d1):''))}}
  else if(H.pos&&!hx){st=`抱空單：${md(H.pos.entryDate)} 進場 ${f0(H.pos.entry)}`;r.push(row(`日盤盤中漲到 <b class="num">${f0(H.pos.stop)}</b>`,`馬上回補（${TW}）`),row('外資期貨 z ≥ +1.5 或美國散戶 z ≤ −1.5','下一個 08:45 回補'))}
  else if(H.pending?.action==='enter'){st=did(H.pending.signalDate,false,true)?`抱空單：${hw.day} 08:45 進場，成交價收盤後更新`:`空手，<b>${hw.day} 08:45 要放空</b>`;r.push(row(esc(H.pending.why),`${hw.day} 08:45 放空微台`))}
  else{st=cov?`空手。${md(ps.entryDate)} 放空的單（${f0(ps.entry)}），照規則${T0} 已經回補`:out?`空手。${T0} 多單已經賣出`:hx?`空手。空單 ${T0} 已經回補`:'空手';r.push(row(`外資期貨 z ≥ +1.5（現在 ${sg(z)}），或選擇權 z ≥ +1.5 且在季線上`,'隔天 08:45 買微台、09:00 買正2'))}
  blk.push(`<div><h3>台指</h3><p class="sm">${st}</p><ul class="rules">${r.join('')}</ul></div>`);
  // 費半
  r=[];const q=X.pos,qe=X.pending,ex=q&&qe?.action==='exit',en=!q&&qe?.action==='enter',UD=qe&&did(qe.signalDate,true,/散戶/.test(qe.why));
  if(q&&!(ex&&UD)){st=`抱 USD：${md(q.entryDate)} 進場，費半 ${f0(q.entry)}，現在 ${f0(x)}（${pc((x/q.entry-1)*100)}）`;
    r.push(row(`費半盤中跌到 <b class="num">${f0(q.stop)}</b>`,`馬上賣 USD（美股盤中，${US}）`));
    r.push(row(`外資期貨 z ≤ −1.5（現在 ${sg(z)}）`,ex?`<b>${usDay(qe.signalDate).txt} 美股開盤賣</b>`:'訊號隔天晚上美股開盤賣，不放空'))}
  else if(en){const w=usDay(/散戶/.test(qe.why)?friOf(qe.signalDate):qe.signalDate);st=UD?`抱 USD：${md(w.d)} 晚上美股開盤買進，成交價收盤後更新`:`空手，<b>${w.txt} 美股開盤要買</b>`;r.push(row(esc(qe.why),`<b>${w.txt} 美股開盤買 USD</b>`))}
  else{st=ex&&UD?'空手。USD 已經在美股開盤賣出':'空手';r.push(row(`外資期貨 z ≥ +1.5（現在 ${sg(z)}）`,`訊號隔天晚上 ${usOpen(today())} 美股開盤買 USD`),row(`美國散戶 z ≤ −1.5（現在 ${sg(S.retail?.z)}${RN()?`，新報告預估 ${sg(RN().z)}`:''}）`,RN()&&RN().z<=-1.5?`${md(RN().useAt)} 早上確定，${md(RN().act)}（${wk(RN().act)}）晚上 ${usOpen(RN().act)} 買`:`週六早上確定，下週一晚上 ${usOpen(today())} 買`))}
  blk.push(`<div><h3>費半（USD）</h3><p class="sm">${st}</p><ul class="rules">${r.join('')}</ul></div>`);
  return blk.join('')+`<p class="sm mut">這是規則的部位，從 2026/6 連續算下來；你自己的單看「我的部位」。時間都是台北時間（日本快 1 小時）。美股開盤冬天 22:30、夏天 21:30。</p>`}


/* ---------- 我的部位 ---------- */
const tkAt=d=>cutAt(d)?K8():S.small&&d>=S.small.from&&small()?S.small.k:1,tkOf=m=>cutAt(m.date)?K8():+m.tk>=1?+m.tk:tkAt(m.date);   // 這筆單進場時用的倍數：行情差時進場一律 0.8；其他存部位時記下來；以前存的單是標準倍數
function calc(){const m=MY;if(!m)return null;
  const B=(S.txBars||[]).map(b=>({d:b[0],h:+b[1],l:+b[2],c:+b[3],a:+b[4]||0,o:+b[5]||0}));if(!B.length)return null;
  const side=m.dir,post=m.mode==='post2',rp=side>0&&m.mode!=='own'&&S.systems?.txLong?.pos,same=!!rp&&rp.entryDate===m.date;
  const prior=B.filter(b=>b.d<=m.date).pop()||B[0],before=B.filter(b=>b.d<m.date).pop()||prior;
  const a0=same?+rp.atr0:post?before.a:prior.a||S.tx.atr,stop0=m.px-side*2*a0,first=same||post;   // 照規則開盤進場的單，當天就算；其他的從隔天開始（和手機推播一樣）
  let stop=stop0,ext=m.px,hit=null,zo=null;const rows=[];
  const zh=post?null:(S.foreign?.ext||[]).find(([d,z])=>d>=m.date&&(side>0?z<=-1.5:z>=1.5));   // 進場後外資 z 第一次到出場線：隔天開盤就算已經出場，之後 z 回來也一樣（2026/12/31 起，同 tools/mypos.py）
  for(const b of B.filter(b=>b.d>=m.date)){const d0=b.d===m.date,live=!d0||first,prev=stop;
    if(zh&&b.d>zh[0]){zo={d:b.d,p:b.o||b.c,zd:zh[0],z:zh[1]};hit=b;rows.push({...b,stop,hit:true,zo:true,p:zo.p,moved:0});break}
    if(live&&(side>0?b.l<=stop:b.h>=stop)){hit=b;rows.push({...b,stop,hit:true,p:stop,moved:0});break}
    if(live&&!post&&b.a){ext=side>0?Math.max(ext,b.h):Math.min(ext,b.l);const t=ext-side*3*b.a;stop=side>0?Math.max(stop,t):Math.min(stop,t)}
    rows.push({...b,stop,moved:stop-prev,hit:false})}
  const px=S.tx.close,px0=S.tx.date,atr=S.tx.atr,u=m.mul*m.qty,C=CPT(),k=side>0?2:1;
  const co=m.avg||m.px,val=p=>m.etf*(1+k*side*(p/co-1)),pnlAt=p=>(p-co)*side*u+val(p)-m.etf,px1=zo?zo.p:hit?stop:px;
  const expo=p=>u*p+k*val(p),c={m,side,post,a0,stop0,stop,ext,hit,zo,rows,px,atr,u,C,val,pnlAt,pnl:pnlAt(px1),atStop:pnlAt(stop),R:(px1-m.px)*side/(2*a0),dist:(px-stop)*side,eff:C?expo(px)/C:0,days:rows.length};
  c.tk=tkOf(m);c.mx=mxOf(c.tk);c.near=!hit&&c.dist<.5*atr;c.nstop=side<0&&!hit?stop+NIGHTK()*(post?a0:atr):null;   // 外資轉空後放空：緊急停損固定＝進場價＋2.5×進場時 ATR（同 signals.py）
  const z=S.foreign?.z,zu=S.retail?.z;
  c.zx=!zo&&(!!zh||z!=null&&(side>0?z<=-1.5:z>=1.5));c.zn=z!=null&&!c.zx&&(side>0?z<=-1:z>=1);c.ux=m.mode==='retail'&&zu!=null&&zu<=-1.5&&S.retail.release>=m.date;
  c.d1=post?dayOf(m.date):null;c.cut=!!c.d1?.cut&&c.days>=1;c.cover=post&&!hit&&(c.days>=2||c.cut);
  if(side>0&&!hit&&(m.mode==='half'||m.mode==='full'||m.mode==='boost')){const L=c.full=levT(m.px,a0,c.tk);c.target=szL(L,m.mode==='half'?.5:m.mode==='boost'?1.5:1,c.mx);
    if(m.mode==='half'){c.topP=m.px+2*a0;c.topStop=stop>=m.px;c.topClose=px>=c.topP;c.top=c.topStop&&c.topClose&&!c.zx}
    const T=c.target*.9,w=u+k*val(px)/px;                        // 收盤漲到 P 時：槓桿＝w×P ÷（C＋w×(P−px)）
    c.low=c.eff<T;c.add=!c.top&&!c.zx&&c.low&&px>m.px;
    c.addP=c.low?m.px:T>1.0001&&w?Math.max(m.px,T*(w*px-C)/(w*(T-1))):null;
    const bo=BO();if(bo){const pd0=c.pd=before.d<m.date?before.d:m.date,h=(bo.hits||[]).filter(d=>d>=pd0).sort()[0];                            // 這筆單第一次到 7.5 的日子（從進場的訊號日算起）
      c.boMx=c.eff*bo.min>=c.mx;c.boDue=!c.zx&&h===px0&&m.date<=px0&&m.bo!==h;c.bo=c.boDue&&!c.boMx;c.boDone=h&&!c.boDue&&!c.zx?h:'';
      c.boTo=(b=c.eff)=>{const e=Math.max(c.eff,b);return Math.max(e,Math.min(e*bo.k,c.mx))}}
    c.base=c.top?c.full:c.add?c.target:c.eff;c.want=c.bo?c.boTo(c.base):c.base;                      // 明天開盤要調整到幾倍：先補再加
    c.to=(L2,P=px)=>{const s=split(C+pnlAt(P)-pnlAt(px),P,L2),now=val(P),dq=s.q-u/10,de=s.e-now;const b=[];if(dq>0)b.push(`再買微台 <b class="nw">${f0(dq)} 口</b>`);if(de>=10000)b.push(`再買正2 <b class="nw">約 ${wan(de)} 萬元</b>`);if(dq>0&&de<=-10000)b.push(`賣掉正2 約 ${wan(de)} 萬元`);return{s,buy:L2>(u*P+k*now)/(C+pnlAt(P)-pnlAt(px))+.001&&b.join('、')||'已經夠了，不用買'}}}
  return c}
const UNIT={10:'微台',50:'小台',200:'大台'};
const posName=c=>`${[c.m.qty?`${UNIT[c.m.mul]||'台指'} ${f0(c.m.qty)} 口`:'',c.m.etf?`${c.side>0?'正2':'反1'} ${wan(c.m.etf)} 萬元`:''].filter(Boolean).join('＋')}`;
const MODES={1:[['half','照規則的多單・半倉'],['full','照規則的多單・全倉'],['boost','照規則的多單・VIX 加大'],['own','自己另外下的單（不補倉）']],'-1':[['post2','外資轉空後放空（1～2 天）'],['retail','美國散戶訊號的空單'],['own','自己另外下的單']]};
const modeName=m=>({half:'半倉，之後可以補滿',full:'全倉',boost:'VIX 加大',own:'自己另外下的單',post2:'外資轉空後放空（1～2 天）',retail:'美國散戶訊號'}[m]||'');

/* ---------- 規則健康檢查：外資訊號還有沒有效（signals.json 的 health，tools/health.py 每天收盤後算）。只提醒，不改規則 ---------- */
const HC=__HC__;   // 以前每月最後一天的把握度（回算）；2027 起接 health.mon
const HL={green:['ok','正常'],yellow:['near','要檢查'],red:['bad','可能失效']};
function hpSay(h){const r=h.y1[0]>=0;return h.light==='green'?(r?['訊號還有效，照規則做就好。','']:['帳戶近一年在賠，但訊號還有效。是環境差，不是規則壞了。',''])
  :h.light==='yellow'?['證據變弱了。規則照做，先看成交有沒有照規則、資料有沒有晚。','y']:r?['近一年有賺，但多半是靠大盤，不是靠外資訊號。先不要加碼，重新檢查規則。','r']:['外資訊號很可能沒用了。先停下來，重新檢查規則再做。','r']}
function hpHtml(){const h=S.health;if(!h||!h.y1)return l8Html()+l8How();const [cl,nm]=HL[h.light]||HL.green,[say,bx]=hpSay(h),a=h.y1,b=h.avg,p=h.conf,n=x=>sg(x,0),mx=Math.max(...a.slice(1).map(Math.abs),1);
  const bad=h.err||h.behind>=2,W={net:'外資期貨淨多單超過 2 萬口',calm:'波動很低',ma200:'台指貼近 200 日線'},wk_=(h.weak||[]).map(k=>W[k]).filter(Boolean);
  const bar=(t,v,w)=>`<div class="hb"><b>${t}</b><span class="tk"><i class="${v<0?'m':''}" style="width:${Math.abs(v)/mx*100}%"></i></span><span class="n">${n(v)}%</span><small>${w}</small></div>`;
  return `<div class="sig" style="padding-top:2px"><div class="t"><span>外資訊號還有效的把握<b class="v">${p}%</b><span class="dt">${md(h.date)} 收盤${h.ago!=null&&Math.abs(h.ago-p)>=1?`，20 個交易日前 ${h.ago}%`:''}</span></span><span class="pill ${cl}">${nm}</span></div>
<div class="mt" role="img" aria-label="把握度 ${p}%，60% 以上正常，40% 以下可能失效"><i class="r" style="left:0;width:40%"></i><i class="y" style="left:40%;width:20%"></i><i class="g" style="left:60%;right:0"></i><em style="left:40%">40</em><em style="left:60%">60</em><b style="left:${Math.min(100,Math.max(0,p))}%"></b></div>
${bx?`<div class="box ${bx}" style="margin-top:0"><b>${say}</b></div>`:`<p><b>${say}</b></p>`}</div>
${bad?`<div class="box y">${h.err?`${md(h.err)} 沒有跑成功，`:'後面幾天的資料還沒到齊，'}上面是 ${md(h.date)} 的結果。進出場訊號不受影響。</div>`:''}${a[3]<-10?`<div class="box y">現行參數近一年比鄰近參數少賺 ${-a[3]}%，以前多賺的可能是運氣。</div>`:''}
${l8Html()}
${l8How()}
<details class="in2" id="hpSrc"><summary>近一年的賺賠從哪來</summary><div class="bd"><p>到 ${md(h.date)} 的 250 個交易日，照規則做 <b>${n(a[0])}%</b>（回測，每天報酬直接相加）：</p><div class="hbs">${bar('大盤環境',a[1],'訊號亂給也會賺到的')}${bar('外資訊號',a[2],'真正靠外資資料多賺的')}${bar('剛好選到的參數',a[3],'最可能是運氣，以後會變少')}</div><p class="sm mut">2018 年 8 月起平均一年 ${n(b[0])}%＝環境 ${b[1]}＋訊號 ${b[2]}＋參數 ${b[3]}。真的外資訊號贏過 ${h.beat}% 的假訊號。</p></div></details>
<details class="in2" id="hpTrend"><summary>把握度走勢</summary><div class="bd">${hpFig(h)}<p class="sm mut">每月最後一天。2026/12/23 以前是用歷史資料回算，那段期間每天最低 64%（2017/4）。</p></div></details>
<details class="in2" id="hpHow"><summary>燈號怎麼看</summary><div class="bd sm"><p><b>60% 以上</b>正常、<b>40～60%</b>要檢查、<b>40% 以下</b>可能失效。只看外資訊號那一塊，不受大盤漲跌影響。</p><p><b>帳戶在賠、燈號正常</b>：環境差，規則沒壞。<br><b>帳戶在賺、燈號變紅</b>：靠大盤賺的，不要加碼。</p><p><b>它不會很快。</b>訊號真的失效，一半的機會要 14 個月才變黃、25 個月才變紅。訊號其實有效，一年也有 13% 機率誤亮黃燈。</p><p>它只提醒，不會自動改規則、口數或停損。燈號變了會推播。</p>${wk_.length?`<p>現在有讓訊號變弱的環境：${wk_.join('、')}。當背景看就好，不用做什麼。</p>`:''}</div></details>`}
function hpFig(h){const [y0,m0]=HC.from.split('-').map(Number),T=(y,m)=>(y-y0)*12+m-m0,cur=T(+h.date.slice(0,4),+h.date.slice(5,7)),q=HC.v.map((v,i)=>[i,v]);for(const [k,v] of h.mon||[])q[T(+k.slice(0,4),+k.slice(5,7))]=[T(+k.slice(0,4),+k.slice(5,7)),v];q[cur]=[cur,h.conf];
  const P=q.filter(Boolean),X=i=>30+i/Math.max(1,cur)*286,Y=v=>132-v*1.18,ln=(v,t)=>`<line x1="30" x2="316" y1="${Y(v)}" y2="${Y(v)}" class="hl"/><text x="24" y="${Y(v)+4}" text-anchor="end">${v}</text>`,ys=[];for(let y=y0+1;y<=+h.date.slice(0,4);y++)if(y%2===0)ys.push(y);
  return `<svg class="hpf" viewBox="0 0 360 154" role="img" aria-label="2015 年以來把握度走勢，現在 ${h.conf}%">${ln(60)}${ln(40)}${ys.map(y=>`<text x="${X(T(y,1))}" y="150" text-anchor="middle">${y}</text>`).join('')}<line x1="30" x2="316" y1="132" y2="132" class="ax"/><path d="${P.map(([i,v],j)=>`${j?'L':'M'}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('')}" class="pl"/><circle cx="${X(cur)}" cy="${Y(h.conf)}" r="4" class="pt"/><text x="${X(cur)+8}" y="${Y(h.conf)+5}" class="now">${h.conf}%</text></svg>`}
/* 當沖單和夜盤單的下半部：上次、實戰累計、最近幾筆。sm＝這個帳戶用 0.5 ATR 停損（0.75 ATR 連 1 口都不夠）→ 看 rS 那組結果 */
function dayTail(g,sm,id,no){const h=[],L=g.last,st=dayStat(g),b=flat2(),F=t=>sm&&t.rS!=null?{x:t.exitS,how:t.howS,pts:t.ptsS,r:t.rS}:{x:t.exit,how:t.how,pts:t.pts,r:t.r},cls=v=>v<0?'neg':'pos';
  if(L){const r=L.dir&&L.exit!=null?F(L):null;h.push(`<p class="sm" style="margin-top:10px"><b>上次 ${md(L.d)}：</b>${r?`${L.dir>0?'做多':'放空'} ${f0(L.entry)} → ${f0(r.x)}，<b class="${cls(r.r)}">${r.pts<0?'賠':'賺'} ${f0(Math.abs(r.pts))} 點</b>（${esc(r.how)}${r.how==='停損'||r.how==='停利'?'':' 平倉'}）`:L.dir?`${L.dir>0?'做多':'放空'} ${f0(L.entry)}，還沒平倉`:no(L)}</p>`)}
  const d=Math.min(0,+st.dd||0),ln=Math.abs(+st.line||5);
  if(st.n)h.push(`<p class="sm" style="margin-top:8px"><b>實戰 ${st.n} 筆</b>（${md(g.start)} 起），賺錢 ${st.wins} 筆，累計 <b class="${cls(st.cum)}">${sg(st.cum)}</b> ATR</p><div class="dd" role="img" aria-label="從高點掉了 ${Math.abs(d).toFixed(1)} ATR，掉到 ${ln} 就停用"><i class="${st.stop?'stop':''}" style="width:${Math.min(100,-d/ln*100)}%"></i></div><p class="sm mut">從高點掉了 ${Math.abs(d).toFixed(1)}，掉到 ${ln} 就停用${b.n?`。兩招合計從高點賠了帳戶的 ${(-b.dd*100).toFixed(1)}%，賠到 ${Math.round(b.line*100)}% 就都停用`:''}</p>`);
  else h.push(`<p class="sm mut" style="margin-top:8px">${md(g.start)} 起開始記實戰成績。</p>`);
  const T=(g.trades||[]).slice().reverse();
  if(T.length)h.push(`<details class="in2" id="${id}"><summary>最近 ${T.length} 筆照規則做的結果</summary><div class="bd"><div class="scroll"><table><tr><th>日期</th><th class="n">進 → 出</th><th class="n">點數</th><th class="n">ATR</th></tr>${T.map(t=>{const r=F(t),c=cls(r.r);return`<tr><td>${md(t.d)} ${t.dir>0?'做多':'放空'}<br><span class="mut">${esc(r.how)}${t.d<g.start?'，回算':''}</span></td><td class="n">${f0(t.entry)}<br>${f0(r.x)}</td><td class="n ${c}">${r.pts<0?'−':'+'}${f0(Math.abs(r.pts))}</td><td class="n ${c}">${sg(r.r)}</td></tr>`}).join('')}</table></div><p class="sm mut">停損用 ${sm?'0.5':'0.75'} 倍 ATR 算。ATR 那欄已經扣掉手續費、稅和滑價。${T.filter(t=>F(t).r>0).length>=T.length*.8?'最近剛好多半賺錢，長期大約 10 筆賺 6 筆。':''}</p></div></details>`);
  return h}
/* ---------- 空手日的當沖單：早盤跳空、10 點確認（signals.json 的 gap10，算法同 tools/gap10.py）。2026/12/28 起；規則有台指部位的日子不做 ---------- */
const GP=()=>S.gap10?.next?.atr?S.gap10:null,gpEnd=()=>GP()?.next.settle?'13:29':'13:44';
/* 停損一次最多賠帳戶的幾 %（同 gap10.py 的 risk_of()，2026/12/29 起）：ATR÷台指收盤 ≥1.5% → 3%，不到 → 1.5% */
const dayRisk=(a,p=+S.tx.close)=>{const k=GP()?.k||NT()?.k||{};return k.vol?(p&&a/p>=k.vol?k.riskHi:k.riskLo):k.risk||.02};
function gapQ(C,a,r=dayRisk(a)){const k=GP()?.k||{},m=k.mult||10;for(const s of [k.sl||.75,k.slS||.5]){const q=Math.floor(C*r/(s*a*m)+1e-9);if(q>=1)return{q,s,small:s<(k.sl||.75),loss:q*s*a*m}}return{q:0,small:true,need:(k.slS||.5)*a*m/r}}
/* 有訊號時買多少：不管今天做不做都顯示。用填的淨值（一改就重算）和最後一個收盤的 ATR（每天收盤後換），口數同 gap10.py 的 size()。n＝那張卡的 next；有 tp 才寫停利 */
function dayQ(n){const C=CAPS.TW,a=+n.atr,q=gapQ(C,a),k=GP()?.k||{},r=dayRisk(a),pct=+(r*100).toFixed(1),vol=a/+S.tx.close*100,up=x=>wan(Math.ceil(x/1e4-1e-9)*1e4),one=(k.sl||.75)*a*(k.mult||10)/r,src=`用淨值 ${f0(C)} 元和 ${md(S.tx.date)} 收盤的 ATR ${f0(a)} 點算${k.vol?`（指數的 ${vol.toFixed(1)}%，${vol>=k.vol*100?'波動大':'波動小'}，停損一次最多賠 ${pct}%）`:''}`;
  return q.q?`<div class="box dq"><b>有訊號時：微台 ${f0(q.q)} 口</b><br><span class="sm">停損 ${f0(q.small?n.slS:n.sl)} 點，碰到約賠 ${f0(q.loss)} 元（帳戶的 ${(q.loss/C*100).toFixed(1)}%）。${n.tp?`停利 ${f0(n.tp)} 點`:'沒有停利'}</span><br><span class="sm mut">${src}。淨值到 ${q.small?`${up(one)} 萬，停損放寬到 ${f0(n.sl)} 點`:`${up(one*(q.q+1))} 萬，變 ${f0(q.q+1)} 口`}</span></div>`
    :`<div class="box dq"><b>有訊號也先不做：帳戶太小</b><br><span class="sm">停損一次最多賠帳戶的 ${pct}%，要 ${up(q.need)} 萬元才做得到 1 口微台</span><br><span class="sm mut">${src}</span></div>`}
/* 停用線（同 tools/gap10.py 的 mine()、both()）。各自的：這個帳戶在做的版本（停損 0.75 或 0.5 ATR）從高點掉 5 ATR。合計的（2026/12/25 起）：兩招的實戰單依平倉先後排在一起，
   用這個帳戶每筆該做的口數換成帳戶的比例，從高點賠掉 15% → 兩招都停。以前停過、還沒檢查的，看推播那邊的紀錄（push） */
const dayStat=g=>(gapQ(CAPS.TW,+S.tx.atr).small&&g?.statsS)||g?.stats||{};
function flat2(C=CAPS.TW){const G=[S.gap10,S.night],line=G[0]?.k?.both||.15,small=gapQ(C,+S.tx.atr).small,off=[0,0],c=[0,0],p=[0,0],R=G.flatMap((g,i)=>(g?.live||[]).map(x=>[x[0],i,...x.slice(1)])).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:a[1]-b[1]);let n=0,cum=0,pk=0,dd=0,md=0;
  for(const [,i,a,r,rs,rk=.02] of R){if(off[i])continue;const q=gapQ(C,a,rk);if(q.q){n++;cum+=(q.small?rs:r)*a*10*q.q/C;pk=Math.max(pk,cum);dd=cum-pk;md=Math.min(md,dd)}c[i]+=small?rs:r;p[i]=Math.max(p[i],c[i]);off[i]=c[i]-p[i]<=-5?1:0}
  return{n,cum,dd,md,line,stop:md<=-line+1e-9||G.some(g=>g?.push?.status==='paused'&&g.push.date>=g.start&&/合計/.test(g.push.why||''))}}
const dayOff=g=>{if(!g)return'';if(dayStat(g).stop)return'實戰累計從高點掉到停用線了';const b=flat2();return b.stop?`和${g===S.gap10?'夜盤單':'當沖單'}合計從高點賠超過帳戶的 ${Math.round(b.line*100)}%`:''};
/* 現在該看哪一天：ph＝old 等新資料／pre 還沒到 10 點／post 今天檢查過了 */
function gapDay(){const g=GP();if(!g)return null;const d=g.next.date,t=today(),m=now().getHours()*60+now().getMinutes();return{d,ph:d<t||d===t&&m>=17*60+30?'old':d===t&&m>=10*60+5?'post':'pre',say:d===t?'今天':d===addD(t,1)?'明天':`${md(d)}（${wk(d)}）`}}
const gapBusy=()=>{const n=GP().next;return n.date===today()?n.busy:String(n.busy).replace('今天','那天')};
const gapOn=()=>{const g=GP();return!!g&&!dayOff(g)&&!g.next.busy};
const gapTip=()=>{const x=gapDay();return x&&gapOn()&&x.ph==='pre'?`${x.say}早上 10 點看一次早盤跳空，有訊號會推播。`:''};
function gapHtml(){const g=GP();if(!g)return'';const n=g.next,x=gapDay(),q=gapQ(CAPS.TW,+n.atr),st=dayStat(g),off=dayOff(g),up=n.up,E=gpEnd(),h=[],own=calc();
  const pill=(a,b)=>`<span class="pill ${a}">${b}</span>`,top=(t,w,p)=>h.push(`<div class="sig gp"><div class="t"><span><b>${t}</b><span class="dt">${w}</span></span>${p}</div></div>`);
  // 分界的條：等著看的時候和當天 10 點檢查過以後都留著（2026/12/28 起，以前過了 10:05 就收起來）
  const z=(c,t,a)=>`<div class="${c}"><b>${t}</b><span>${a}</span></div>`,bar=p=>`<div class="gz" role="group" aria-label="08:45 開盤價在哪一區">${z('d',up?`${f0(n.dn)} 以下`:`低 ${f0(n.thr)} 點以上`,'可能放空')}${z('',up?'中間':'差不到這麼多','不做')}${z('u',up?`${f0(up)} 以上`:`高 ${f0(n.thr)} 點以上`,'可能做多')}</div>
<p class="sm mut">${p}先看 08:45 開盤價落在哪一區。${up?`中間那區是夜盤 05:00 收盤 <b class="nw">${f0(n.ref)}</b> 上下各 ${f0(n.thr)} 點。`:'跟早上 05:00 的夜盤收盤比，約 06:13 會換成實際點數。'}</p>`;
  if(off)top('先停用，不要做',`${off}，要重新檢查過才會再用`,pill('bad','停用'));
  else if(x.ph==='old')top('等新資料',`上一次算的是 ${md(n.date)}`,pill('','等資料'));
  else if(n.busy)top(`${x.say}不做這張單`,`${esc(gapBusy())}。沒有台指部位的日子才做`,pill('','不用看'));
  else if(x.ph==='post'){top('今天 10 點檢查過了','有訊號才會推播，沒收到就是不用做。結果約 17:13 更新',pill('ok','檢查過'));
    h.push(bar('<b>今天的分界：</b>')+'<p class="sm mut">落在左右兩區，而且 10:00 還沒被拉回開盤價，才會做。</p>')}
  else{top(`${x.say}早上 10 點看一次`,'規則沒有台指部位，抱著 0050 也算',pill('ok','要看'));
    if(own&&!own.hit)h.push('<div class="box y" style="margin-top:0"><b>你自己有台指部位，先不要做。</b><br><span class="sm">這張單會疊上去，等於加碼。</span></div>');
    h.push(`${bar('')}
<ul class="rules" style="margin-top:4px"><li><div class="c">開盤在左右兩區，而且 <b>10:00 還沒被拉回開盤價</b></div><div class="a">${q.q?`往上跳就做多、往下跳就放空，微台 ${f0(q.q)} 口`:'帳戶太小，先不做'}</div>${q.q?'<div class="w">成交後，停損和停利一起掛</div>':''}</li>
<li><div class="c">開盤在中間，或 10:00 已經被拉回開盤價</div><div class="a">不做</div></li><li><div class="c">${E} 停損、停利都沒碰到</div><div class="a">全部平倉，不留到夜盤</div>${n.settle?'<div class="w">這天是結算日，13:30 收盤，所以提早</div>':''}</li></ul>`)}
  if(!off)h.splice(/box y/.test(h[1]||'')?2:1,0,dayQ(n));
  h.push(...dayTail(g,q.small,'gpHist',L=>`沒做。跳空 ${sg(L.gap,0)} 點，${L.why==='跳空不夠大'?`不到 ${f0(L.thr)} 點`:esc(L.why)}`));
  h.push(`<details class="in2" id="gpWhy"><summary>以前的成績和風險</summary><div class="bd sm"><p><b>想法</b>：開盤跳很多，過了一個多小時還沒被拉回，代表夜裡的消息還在影響，常常會再走一段。</p><p><b>回測</b>：2015/6～2026/12 規則空手的日子有 261 筆，一年約 23 筆，60% 賺錢。平均一筆賺 0.11 ATR，照現在的波動約 ${f0(.109*n.atr)} 點。最多連賠 5 筆。亂猜方向、同樣出場的話，只有 47% 賺錢。</p><p><b>對帳戶</b>：口數看波動以後，一年約多 6%，規則帳戶的最大回檔沒有變大。以後打對折想比較實際。</p><p><b>風險</b>：每筆賺得薄，下單太慢或滑價大就沒了，10:15 以後不要追。2019、2023 年是小賠。</p><p>實戰累計從高點掉 ${Math.abs(+st.line||5)} ATR 就停用（回測最多掉 2.5）。和夜盤單合計從高點賠掉帳戶 15%，兩招都停用（回測最多約 5～6%）。</p></div></details>`);
  return h.join('')}

/* ---------- 空手時的夜盤單：美股開盤 30 分鐘後順勢（signals.json 的 night，算法同 tools/night.py）。2026/12/28 起；規則完全空手的晚上才做 ---------- */
const NT=()=>S.night?.next?.atr?S.night:null,hm=t=>{const [h,m]=t.split(':').map(Number);return h*60+m};
/* 資料是哪一晚的：ph＝pre 今晚還沒到時間／post 檢查過了（到隔天 08:45）／old 那一晚過了，等下一次收盤 */
function nightDay(){const g=NT();if(!g)return null;const n=g.next,d=n.date,t=today(),m=mins();return{d,ph:d===t?(m<hm(n.at)+5?'pre':'post'):t===addD(d,1)&&m<525?'post':'old',nx:t>d&&nextWd(addD(t,-1))===t?t:nextWd(t>d?t:d)}}
const nightOn=()=>{const g=NT();return!!g&&!dayOff(g)&&!g.next.kind};
const nightTip=()=>{const x=nightDay(),g=NT(),y=g?.push;if(!x)return'';if(x.ph==='post'&&y?.date===x.d&&y.status==='signal'&&gapQ(CAPS.TW,+g.next.atr).q)return `${today()===x.d?'今晚':'昨晚'}的夜盤單有訊號（${f0(y.entry)} ${y.dir>0?'做多':'放空'}），有跟的話${today()===x.d?'明天':'今天'} 08:45 開盤平倉。`;return nightOn()&&x.ph==='pre'?`今晚 ${g.next.at} 看一次夜盤單，有訊號會推播。`:''};
function nightHtml(){const g=NT();if(!g)return'';const n=g.next,x=nightDay(),q=gapQ(CAPS.TW,+n.atr),st=dayStat(g),off=dayOff(g),P=g.push,h=[],own=calc(),sl=q.small?n.slS:n.sl,E=n.at;
  const pill=(a,b)=>`<span class="pill ${a}">${b}</span>`,top=(t,w,p)=>h.push(`<div class="sig gp"><div class="t"><span><b>${t}</b><span class="dt">${w}</span></span>${p}</div></div>`),wd=d=>`${md(d)}（${wk(d)}）`;
  if(off)top('先停用，不要做',`${off}，要重新檢查過才會再用`,pill('bad','停用'));
  else if(x.ph==='old')top(`${wd(x.nx)}收盤後再看`,'規則要完全空手，當晚才會做。約 17:13 更新',pill('','等收盤'));
  else if(n.kind==='nodata')top('等資料',`${esc(n.why)}，晚一點會再更新`,pill('','等資料'));
  else if(n.kind)top('今晚不做',`${esc(n.why)}`,pill('','不用看'));
  else if(x.ph==='post'){const y=P&&P.date===n.date?P:null;
    if(y?.status==='signal')top(`${md(n.date)} 晚上有訊號：${y.dir>0?'做多':'放空'}`,`${f0(y.entry)} 附近進場，停損 ${f0(y.entry-y.dir*sl)}。${today()===n.date?'明天':'今天'} 08:45 開盤平倉`,pill('go','有單'));
    else top(`${E} 檢查過了`,y?.status==='none'?'動得不夠多，不用做':'有訊號才會推播，沒收到就是不用做',pill('ok','檢查過'))}
  else{top(`今晚 ${E} 看一次`,'規則完全空手，美股今晚有開，明天台股也有開',pill('ok','要看'));
    if(own&&!own.hit)h.push('<div class="box y" style="margin-top:0"><b>你自己有台指部位，先不要做。</b><br><span class="sm">這張單會疊上去，等於加碼。</span></div>');
    const z=(c,t,a)=>`<div class="${c}"><b>${t}</b><span>${a}</span></div>`;
    h.push(`<div class="gz" role="group" aria-label="${E} 的台指比 ${n.open} 高或低多少">${z('d',`低 ${f0(n.thr)} 點以上`,'放空')}${z('','中間','不做')}${z('u',`高 ${f0(n.thr)} 點以上`,'做多')}</div>
<p class="sm mut">拿 ${E} 的台指，跟 ${n.open} 美股一開盤時的台指比。</p>
<ul class="rules" style="margin-top:4px"><li><div class="c">${E} 比 ${n.open} <b>高或低超過 ${f0(n.thr)} 點</b></div><div class="a">${q.q?`順著那個方向，馬上做微台 ${f0(q.q)} 口`:'帳戶太小，先不做'}</div>${q.q?`<div class="w">${plusM(E,g.k?.late||10)} 以後不要追</div>`:''}</li>
${q.q?`<li><div class="c">成交後，賠到 <b>${f0(sl)} 點</b></div><div class="a">停損</div><div class="w">馬上掛停損單，有效到早上 05:00。沒有停利</div></li>
<li><div class="c">明天 <b>08:45</b> 開盤</div><div class="a">全部平倉，不留到日盤</div><div class="w">睡前先掛好預約單，08:33 會推播提醒</div></li>`:''}</ul>`)}
  if(!off)h.splice(/box y/.test(h[1]||'')?2:1,0,NCUT,dayQ(n));else h.splice(1,0,NCUT);
  h.push(...dayTail(g,q.small,'ntHist',L=>`沒做。${L.move!=null?`30 分鐘動了 ${sg(L.move,0)} 點，`:''}${L.busy?esc(L.why):`不到 ${f0(L.thr)} 點`}`));
  h.push(`<details class="in2" id="ntWhy"><summary>以前的成績和風險</summary><div class="bd sm"><p><b>想法</b>：規則空手多半是台股在季線下、波動大的時候。這種時候美股開盤半小時走出方向，常常會順著走完整晚。</p><p><b>回測</b>：2017/5～2026/12 規則完全空手的晚上有 101 筆，一年約 10 筆，60% 賺錢。平均一筆賺 0.14 ATR，照現在的波動約 ${f0(.14*n.atr)} 點。最多連賠 4 筆，累計最多從高點掉 2.4 ATR。用 0.5 ATR 停損是 57% 賺錢、平均 0.12。</p><p><b>防止剛好矇到</b>：時間、門檻、停損換成鄰近的 420 組都賺錢；亂猜方向只有不到 1% 的機率這麼好；標普、那斯達克、羅素在同樣的環境也賺，但每筆只有 0.04～0.08。所以以後抓 0.05～0.08 比較實際。</p><p><b>對帳戶</b>：口數看波動以後，一年約多 3～4%，規則帳戶的最大回檔沒有變深。</p><p><b>風險</b>：晚 15 分鐘才下，就少賺三成。2019～2021、2024 年是小賠。夜裡突然大跳空，會賠超過停損。</p><p>實戰累計從高點掉 ${Math.abs(+st.line||5)} ATR 就停用。和當沖單合計從高點賠掉帳戶 15%，兩招都停用（回測最多約 5～6%）。週五和連假前一晚不做。</p></div></details>`);
  return h.join('')}
/* 夜盤單試算：0.75 ATR 每天跟著 signals.json 換；填美股開盤時的台指 → 30 分鐘後到哪裡才進場、停損多少。算法同 tools/night.py 的 judge()、entry_msg()。輸入框不在會重畫的區塊裡，打字才不會被清掉；填的價格只存這台裝置，換一晚就清空 */
const NCUT='<!--calc-->',nc={d:'',a:'',b:''};try{Object.assign(nc,JSON.parse(localStorage.getItem('swingNt')||'{}'))}catch(e){}
function ntCalc(){const g=NT();if(!g)return;const n=g.next,x=nightDay(),k=g.k||{},a=+n.atr,d=x.ph==='old'?x.nx:x.d,o=usOpen(d),E=plusM(o,30),q=gapQ(CAPS.TW,a),ks=q.small?k.slS||.5:k.sl||.75,sl=ks*a,th=(k.move||.15)*a,A=$('ncP0'),B=$('ncP1');
  if(nc.d!==d)Object.assign(nc,{d,a:'',b:''});if(document.activeElement!==A)A.value=nc.a;if(document.activeElement!==B)B.value=nc.b;
  $('ncL0').textContent=`${o} 的台指`;$('ncL1').textContent=`${E} 的台指`;
  $('ncAtr').innerHTML=`<b>0.75 ATR ＝ <span class="num">${f0((k.sl||.75)*a)}</span> 點</b><br><span class="sm">${q.small?`你的帳戶${q.q?`停損要縮到 ${ks} ATR ＝ <b class="num">${f0(sl)}</b> 點，下面用這個算`:`連 ${ks} ATR（${f0(sl)} 點）都不夠 1 口，下面只是試算`}`:'這就是停損的距離'}。進場門檻 0.15 ATR ＝ ${f0(th)} 點</span><br><span class="sm mut">ATR ${f0(a)} 點，${md(S.tx.date)} 收盤算的。${x.ph==='old'?`${md(d)} 收盤後約 17:13 會換新，晚上填價格前先看一下日期`:'每天收盤後約 17:13 更新'}</span>`;
  const p0=num(nc.a),p1=num(nc.b),far=p=>Math.abs(p/S.tx.close-1)>.3,out=h=>$('ncOut').innerHTML=h,no=x.ph!=='old'&&(dayOff(g)||n.kind)?'<p class="sm" style="margin-top:8px"><b>這一晚規則不做</b>，下面只是試算。</p>':'';
  if(!(p0>=1000))return out(`<p class="sm mut" style="margin-top:8px">填 ${o} 美股一開盤時的台指（微台近月），就會算出 ${E} 到哪裡才進場、停損在哪裡。</p>`);
  if(far(p0)||p1>=1000&&far(p1))return out('<p class="sm neg" style="margin-top:8px">價格和最近的台指差太多，請再確認一次。</p>');
  const up=Math.floor(p0+th)+1,dn=Math.ceil(p0-th)-1,z=(c,t,w)=>`<div class="${c}"><b>${t}</b><span>${w}</span></div>`;
  let h=`${no}<div class="gz" role="group" aria-label="${E} 的台指在哪一區">${z('d',`${f0(dn)} 以下`,`放空<br>停損 ${f0(dn+sl)}`)}${z('','中間','不做')}${z('u',`${f0(up)} 以上`,`做多<br>停損 ${f0(up-sl)}`)}</div><p class="sm mut">停損是剛到門檻就成交的價位。真正的停損用成交價算：做多減 ${f0(sl)} 點，放空加 ${f0(sl)} 點。${plusM(E,k.late||10)} 以後不要追。</p>`;
  if(p1>=1000){const m=p1-p0,s=Math.abs(m)>th?Math.sign(m):0;h+=`<p style="margin-top:10px">${s?`<b class="${s>0?'pos':'neg'}">${s>0?'做多':'放空'}</b>：動了 ${sg(m,0)} 點，超過門檻。在 ${f0(p1)} 成交，停損掛 <b class="num">${f0(p1-s*sl)}</b>`:`<b>不做</b>：只動了 ${m?sg(m,0):0} 點，沒有超過 ${f0(th)} 點`}</p>`}
  out(h)}
for(const [i,k] of [['ncP0','a'],['ncP1','b']])$(i).addEventListener('input',e=>{nc[k]=e.target.value;try{localStorage.setItem('swingNt',JSON.stringify(nc))}catch(e){}ntCalc()});
const plusM=(t,k)=>{const m=(hm(t)+k)%1440;return `${String(Math.floor(m/60)).padStart(2,'0')}:${String(m%60).padStart(2,'0')}`};

/* ---------- 帳戶 100 萬以上：外資 z 分三份（看 4、6 天的另外兩份）、避險三腳（signals.json 的 spread，算法同 tools/spread.py） ---------- */
const TRN={gld:['黃金','買','台幣黃金期貨（1 台兩）'],dxy:['美元','賣','微型歐元期貨 M6E'],tnx:['美國 10 年債','賣','微型 10 年殖利率期貨 10Y']},trLots=g=>g.on&&g.perLot?Math.floor(CAPS.TW/g.perLot+.5):0;
function thirdTxt(t){const c=S.tx.close,a=S.tx.atr,C=CPT(),act=t.pending?.action,ps=t.post||{},e=t.etf||{},o=[];
  if(act==='enter')o.push(`做多 ${lots(split(C,c,szL(levT(c,a),S.usFilter?.size||1)))}，停損＝成交價 − ${f0(2*a)} 點`);else if(act==='exit')o.push('多單全部出場');else if(act)o.push(`多單補到約 ${t.long.target.toFixed(2)} 倍：${lots(split(C*t.long.eq,c,t.long.target))}`);
  if(ps.status==='pending')o.push(`同一個開盤放空 ${shortTxt()}，停損＝成交價 + ${f0(ps.stopDist)} 點`);else if(ps.status==='cover')o.push('空單回補');
  if(e.action==='buy'||e.action==='adjust'&&srfQ(C,e.weight)!==srfQ(C,e.held))o.push(`${e.action==='buy'?'買':'0050 調整到'} ${srf(C,e.weight)}`);else if(e.action==='sell')o.push('小型 0050 期貨全部出場');return o.join('；')}
const thirdNow=t=>t.long?`抱多單，${md(t.long.entryDate)} 在 ${f0(t.long.entry)} 進場，停損 <b class="num">${f0(t.long.stop)}</b>`:['hold','cover'].includes(t.post?.status)?`放空中，${f0(t.post.entry)} 進場，停損 <b class="num">${f0(t.post.stop)}</b>`:+t.etf?.held>0?`抱著 0050（這一份的 ${Math.round(t.etf.held*100)}%）`:'空手';
const spActs=()=>parts()>1&&!DN()?(S.spread.thirds||[]).filter(t=>t.date===S.tx.date&&thirdTxt(t)).length:0;
function spHtml(){const q=S.spread;if(!q||parts()<2)return'';const T=q.thirds||[],D=DN(),W=whenOf(S.tx.date),R=q.trend;
  return `<p class="mut sm">帳戶 100 萬以上分三份，一份 ${wan(CPT())} 萬。看 5 天的那一份就是最上面那句話；這裡是另外兩份，照一樣的規則各自進出。</p><ul class="rules" style="margin-top:6px">${T.map(t=>{const x=t.date===S.tx.date?thirdTxt(t):'',on=x&&!D;return`<li class="${on?'go':''}"><div class="c"><b>看 ${t.look} 天</b>：外資 z ${sg(t.z)}</div><span class="pill ${on?'go':''}">${on?'要下單':D&&x?'開盤過了':'不用動'}</span><div class="a">${on?`${W.day} 08:45：${x}`:x?`${W.day} 08:45 開盤：${x}。成交價等收盤後更新`:'照原本的放著'}</div><div class="w">現在：${thirdNow(t)}${t.date!==S.tx.date?'。外資資料還沒到':''}</div></li>`}).join('')}</ul>
<p class="sm mut">看 5 天是整套規則最脆弱的地方，分三份就不會剛好選錯。訊號沒用的話，5 年內掉 35% 的機率從 35% 降到 19%。代價是照回測少賺：年化 104% 變 76%。</p>
${R?`<h3 style="margin-top:14px">避險三腳：每天都可以抱</h3><ul class="rules">${R.legs.map(g=>{const [n,b,w]=TRN[g.k],l=trLots(g);return`<li><div class="c"><b>${n}</b>：${g.k==='tnx'?`殖利率 ${g.close.toFixed(2)}%，100 日線 ${g.ma.toFixed(2)}%`:`離 100 日線 ${pc(g.gap)}`}</div><span class="pill ${g.on?'ok':''}">${g.on?'抱著':'不做'}</span><div class="a">${g.on?`${b} ${w} ${l?`<b class="nw">${f0(l)} 口</b>`:'（不夠 1 口）'}`:'趨勢向下，放現金'}</div></li>`}).join('')}</ul><p class="sm mut">收盤在 100 日線上才抱（債券看殖利率在均線下）。三腳合計一年波動約 ${R.tv}%。2000 年起一年約 4～6%，最大回檔約 −15～−17%，和台指規則沒有相關。資料到 ${md(R.legs[0].date)} 美股收盤。</p>`:''}`}

/* ---------- 突發消息：只管倍數，不管方向（live/events，每天 17:41 由排程寫入） ---------- */
let EV=null;const EVMAX=15;                               // 跳空一次最多虧帳戶的 15%
const evAt=()=>{const t=Date.parse(EV?.checkedAt);return isNaN(t)?0:t},evOld=()=>!evAt()||Date.now()-evAt()>54*36e5;   // 週五到週日隔 48 小時
const evItems=()=>(Array.isArray(EV?.items)?EV.items:[]).map(x=>({...x,up:Math.min(10,Math.max(0,+x?.up||0)),dn:Math.min(10,Math.max(0,+x?.dn||0))})).filter(x=>x.up||x.dn);
function evPos(){const c=calc(),p=S.tx.close,a=S.tx.atr,C=CPT(),T=S.systems?.txLong||{},H=S.systems?.txShort||{},ps=S.postShort,pe=T.pending?.action,he=H.pending?.action;
  if(c)return c.hit||!C?null:{mine:true,who:'你的部位',side:c.side,lev:c.eff,c};
  const D=DN();if(pe==='enter')return{plan:!D,who:D?'規則的多單':'規則要進場的多單',side:1,lev:split(C,p,szL(levT(p,a),(S.usFilter?.size||1)*EK())).lev};
  if(ps&&['pending','hold'].includes(ps.status)){const q=shortQ(C,p,a);return{plan:ps.status==='pending'&&!D,who:'規則的放空',side:-1,lev:q?q*p*10/C:1}}
  if(T.pos&&pe!=='exit'&&T.lev)return{who:'規則的多單',side:1,lev:+(small()&&T.lev.small||T.lev).eff};
  if(he==='enter'||H.pos&&he!=='exit')return{plan:he==='enter',who:'規則的空單',side:-1,lev:retailQ()*p*10/CAPS.TW};
  return null}
function evAct(){const P=evPos();if(!P||evOld())return null;let g=0,it=null;for(const x of evItems()){const v=P.side>0?x.dn:x.up;if(v>g){g=v;it=x}}
  if(!it)return null;const cap=EVMAX/g,C=CPT(),p=S.tx.close,m=P.mine?P.c.m:null,n=Math.floor(C*cap/((m?m.mul:10)*p)+1e-9),unit=UNIT[m?m.mul:10]||'台指',alt=P.side>0?['正2',2]:['00632R',1],e=Math.round(C*Math.min(cap/alt[1],1)/1e3)*1e3;
  return{P,g,it,cap,n,alt:alt[0],need:P.lev*g>EVMAX+.05,plan:P.side>0?lots(split(C,p,cap)):n?`微台 <b class="nw">${f0(n)} 口</b>`:`00632R <b class="nw">約 ${wan(e)} 萬元</b>`,keep:n>0?`${unit}最多留 <b class="nw">${f0(n)} 口</b>${m?.etf?`，${P.side>0?'正2':'反1'}先賣掉`:''}`:`${unit} 1 口就太大，改用 ${alt[0]} <b class="nw">約 ${wan(e)} 萬元</b>`}}
const evT=(t,w)=>`<span class="evt">${t?`${esc(t)}${/:/.test(t)?'':'（幾點沒查到）'}${w?` ${esc(w)}`:''}`:'發生時間沒查到'}</span>`;   // 消息發生的時間（台北）：items 用 at＋atW，seen 寫成「12/28 15:00 空襲開始｜說明」
function evHtml(){const P=evPos(),A=evAct(),I=evItems(),h=[],box=(k,b,s='')=>h.push(`<div class="box ${k}"><b>${b}</b>${s?`<br><span class="sm">${s}</span>`:''}</div>`);
  if(!evAt())box('y','還沒有檢查結果','每天 17:41 會自動查一次。');
  else if(evOld())box('y',`檢查停在 ${stamp(EV.checkedAt)}，已經過期`,'不要當成沒事，先自己看一下新聞。');
  else if(A?.need)box('r',`要減倍數，方向不變：${esc(P.who)}最多 ${A.cap.toFixed(1)} 倍`,`現在 ${P.lev.toFixed(1)} 倍，「${esc(A.it.title)}」${P.side>0?'往下':'往上'}跳 ${A.g}% 就會虧掉帳戶的 ${(P.lev*A.g).toFixed(0)}%。${P.mine?A.keep:'照這個帳戶，只做'+A.plan}。`);
  else if(I.length)box('g',P?'不用減倍數':'沒有台指部位，不用動作',P?`有 ${I.length} 件要留意，但${esc(P.who)} ${P.lev.toFixed(1)} 倍，跳一次最多約虧 ${(P.lev*(A?.g||0)).toFixed(0)}%。`:`有 ${I.length} 件要留意。之後進場的倍數不要超過下面寫的上限。`);
  else box('g','沒有需要防的單一消息','照規則做。');
  if(P&&P.lev>0){const t=EVMAX/P.lev;h.push(`<p class="sm mut" style="margin-top:8px">${esc(P.who)}約 ${P.lev.toFixed(1)} 倍：台指反向一次跳 ${t.toFixed(1)}%，就會虧帳戶的 15%。</p>`);
    if(P.mine&&P.lev>P.c.mx+.15)h.push(`<p class="sm neg">你的倍數超過規則上限 ${P.c.mx} 倍，不用等消息也有風險：2015 年以來，台指跳空 3% 以上有 40 次。</p>`)}
  if(I.length&&!evOld())h.push(`<ul class="rules" style="margin-top:6px">${I.map(x=>`<li><div class="c">${evT(x.at,x.atW)}<b>${esc(x.title)}</b>：${esc(x.what)}</div><span class="pill near">機會${esc(['低','中','高'].includes(x.chance)?x.chance:'不明')}</span><div class="a">${[EVMAX/x.dn<MAXLEV()+.15?`多單最多 ${(EVMAX/x.dn).toFixed(1)} 倍`:'',EVMAX/x.up<MAXLEV()+.15?`空單最多 ${(EVMAX/x.up).toFixed(1)} 倍`:''].filter(Boolean).join('，')||`${MAXLEV()} 倍以內的部位不用減`}</div><div class="w">可能跳空：${[x.dn?`往下 ${x.dn}%`:'',x.up?`往上 ${x.up}%`:''].filter(Boolean).join('、')}。<br>結果什麼時候出來：${esc(x.when)}。<br>${esc(x.why)}${(Array.isArray(x.src)?x.src:[]).filter(s=>/^https:\/\//.test(s?.u||'')).slice(0,3).map(s=>` <a href="${esc(s.u)}" target="_blank" rel="noopener">${esc(s.t||'來源')}</a>`).join('')}</div></li>`).join('')}</ul>`);
  const n=(Array.isArray(EV?.seen)?EV.seen:[]).slice(0,4);if(n.length&&!evOld())h.push(`<details class="in2" id="dSeen"><summary>看過但不用防的<span class="x">${n.length} 件</span></summary><div class="bd sm"><ul>${n.map(x=>{const [,t,w,r]=/^(\d{1,2}\/\d{1,2}(?: \d{1,2}:\d{2})?) ?([^｜]{0,24})｜(.+)$/s.exec(x)||[,'','',x];return`<li>${evT(t,w)}${esc(r)}</li>`}).join('')}</ul></div></details>`);
  if(evAt())h.push(`<p class="sm mut" style="margin-top:8px">上次檢查 ${stamp(EV.checkedAt)}，時間都是台北時間。跳空幅度是估的，會估錯。<a href="#rules">標準寫在規則頁</a></p>`);
  return h.join('')}

/* ---------- 最上面那句話 ---------- */
const etfSame=()=>{const t=S.sleeves?.tw;return t?.action==='adjust'&&srfQ(CPT(),t.weight)>0&&srfQ(CPT(),t.weight)===srfQ(CPT(),+t.held)};   // 0050 比例變了、口數沒變：不用動（同 signals.py）
const tips=()=>nightTip()+gapTip();
const paused=()=>TRK().mode==='acct'&&['stop','fail'].includes(TRK().level),pz=st=>paused()?[['先暫停，檢查完再決定要不要做這筆',`規則帳戶（照你的倍數算）超過暫停線了，看下面的「規則健康檢查」`],...st]:st;   // 同 signals.py 的 PAUSED
const stopLine=(e,s=1)=>`成交價 ${s>0?'−':'+'} ${f0(2*S.tx.atr)} 點（照今天收盤估約 ${f0(e-s*2*S.tx.atr)}）`;
function verdict(){const c=calc(),sy=S.systems||{},L=sy.txLong||{},H=sy.txShort||{},ps=S.postShort,tw=S.sleeves?.tw,p=S.tx.close,C=CPT();
  const W=whenOf(S.tx.date),T=`${W.day} 08:45`,T9=`${W.day} 09:00`,pe=L.pending,ent=pe?.action==='enter',z=S.foreign?.z;
  const enterSteps=()=>{const half=/減半|最多半倉/.test(pe.why),big=/×1\.5/.test(pe.why),s=split(C,p,szL(levT(p,S.tx.atr),(half?.5:big?1.5:1)*EK())),st=[];
    if(tw&&+tw.held>0)st.push([`${T} 賣掉小型 0050 期貨`,'和微台同一個開盤換。抱的是 0050 股票的話，09:00 開盤賣，期貨戶要先有足夠的保證金']);
    if(s.q)st.push([`${T} 買進微台 <b>${f0(s.q)} 口</b>`,'開盤就買，不用等價位']);
    if(s.e)st.push([`${T9} 買進正2（00631L）<b>約 ${wan(s.e)} 萬元</b>`,s.q?'補不夠 1 口的零頭':'資金不夠 1 口微台，全部用正2']);
    if(s.q||s.e)st.push([`成交後馬上掛停損：${stopLine(p)}`,`觸價單只掛日盤。碰到一次大約虧 ${wan(s.lev*C*2*S.tx.atr/p)} 萬元（帳戶的 ${(s.lev*200*S.tx.atr/p).toFixed(0)}%）${on8()?`。行情差，口數已經只用 ${K8()} 倍`:small()?`。口數已經用小帳戶倍數`:''}${EK()>1?'。外資連買，口數已經再乘 1.5（到上限為止）':''}`],['回來這頁按「填寫部位」','之後停損和補倉會自動幫你算']);
    return{st,half,big,none:!s.q&&!s.e}};
  const postStep=(t,n=0)=>{const q=shortQ(C,p,S.tx.atr);return[`${t} 放空${shortTxt()}，抱 1～2 天`,`${n&&q?`跟上面一起下，就是賣出 ${f0(n+q)} 口。`:''}${on8()?`行情差，口數已經只用 ${K8()} 倍。`:''}停損：${stopLine(p,-1)}，日盤觸價單。夜盤另外掛緊急停損：成交價 + ${f0((2+NIGHTK())*S.tx.atr)} 點`]};
  if(c){const sell=[c.m.qty?`${T} ${c.side>0?'賣出':'回補'}全部${UNIT[c.m.mul]} <b>${f0(c.m.qty)} 口</b>`:'',c.m.etf?`${T9} 賣掉全部${c.side>0?'正2':'反1'}`:''].filter(Boolean).map(x=>[x,'']);
    if(c.zo)return{lv:'out',head:`規則在 ${md(c.zo.d)}| |已經出場了`,sub:`外資期貨 z 在 ${md(c.zo.zd)} 到 ${sg(c.zo.z)}，照規則 ${md(c.zo.d)} 08:45 就全部${c.side>0?'賣出':'回補'}了。還沒${c.side>0?'賣掉':'回補'}的話，下一個開盤就全部${c.side>0?'賣出':'回補'}。`,steps:[['確認部位都出掉了',''],['按「填寫部位」→「已經出場，清除」','頁面就會改成找下一個訊號']]};
    if(c.hit)return{lv:'out',head:'停損碰到了，|全部出場',sub:`${md(c.hit.d)} 已經碰到停損 ${f0(c.stop)}。還沒${c.side>0?'賣掉':'回補'}的話，下一個開盤就全部${c.side>0?'賣出':'回補'}。`,steps:[['確認部位都出掉了',c.side>0?'停損出場不放空':''],['按「填寫部位」→「已經出場，清除」','頁面就會改成找下一個訊號']]};
    if(c.side<0&&ent&&!W.past){const e=enterSteps();return{lv:'go',head:`${T}| |空單回補，|改做多`,sub:esc(pe.why),steps:[...sell,...e.st]}}
    if(c.zx)return c.side>0?{lv:'out',head:`${T}| |全部賣出，|反手放空`,sub:`外資期貨 z ${sg(z)}，已經到 −1.5 的出場線。`,steps:[...sell,postStep(T,c.m.mul===10?c.m.qty:0),['回來這頁更新部位','方向選空單、種類選「外資轉空後放空」，該回補時會提醒你']]}:{lv:'out',head:`${T}| |回補空單`,sub:`外資期貨 z ${sg(z)}，已經到 +1.5。`,steps:sell};
    if(c.ux)return{lv:'out',head:'下一個開盤|回補空單',sub:`美國散戶 z ${sg(S.retail.z)}，已經到 −1.5。`,steps:sell};
    if(c.cover)return{lv:'out',head:`${T}| |回補空單`,sub:c.cut&&c.days<2?`${cutWhy(c.d1)}。現在 ${yuan(c.pnl)}。`:`放空 2 天到期了。現在 ${yuan(c.pnl)}。`,steps:[...sell,['按「填寫部位」→「已經出場，清除」','']]};
    if(c.bo&&!c.top&&!c.add)return{lv:'go',todo:1,head:`${T}| |加大 1.5 倍`,sub:'外資連續大買。買幾口寫在<a href="#secPos" data-j="secPos">「我的部位」</a>。'};      // 步驟放在部位卡（boBox），這裡只留一句話，才不會把小季擠下去
    if(c.top||c.add){const x=c.to(c.want),none=/不用買/.test(x.buy);return{lv:'go',head:c.top?`${T}| |補到全倉`:`${T}| |補口數`,sub:(c.top?`停損已經在成本以上，而且賺到 ${sg(c.R,1)}R。`:`賺錢後實際槓桿只剩 ${c.eff.toFixed(2)} 倍，目標是 ${c.target.toFixed(2)} 倍。`)+(c.bo?'外資也連續大買，口數已經再乘 1.5。':''),steps:[['先確認下面的「台灣帳戶淨值」是最新的',`現在填 ${f0(C)} 元`],[none?'口數已經夠了，不用買':x.buy,none?'':`補完總共${lots(x.s)}`],[`停損不變：<b>${f0(c.stop)}</b>`,none?'':'新買的也用同一個停損，觸價單口數記得改'],['回來這頁更新口數',`${c.top?'種類改成「全倉」，':''}補買過的平均成本也填上`]]}}
    const gl=`現在 ${yuan(c.pnl)}。`;
    if(c.near)return{lv:'near',head:`繼續抱，|離停損|只剩 ${f0(c.dist)} 點`,sub:`停損單掛在 ${f0(c.stop)}（只掛日盤），碰到就出，不要往${c.side>0?'下':'上'}移。${c.nstop?`夜盤緊急停損 ${f0(c.nstop)}。`:''}${gl}`};
    if(c.zn)return{lv:'near',head:'繼續抱，|外資快到|出場線了',sub:`外資期貨 z ${sg(z)}，到 ${c.side>0?'−1.5':'+1.5'} 就隔天出場。停損掛 ${f0(c.stop)}（只掛日盤）。${gl}`};
    return{lv:'calm',head:c.post?`繼續放空，|今天第 ${Math.max(1,c.days)} 天`:c.side>0?'繼續抱，|不用動作':'空單繼續抱，|不用動作',sub:`停損單掛在 ${f0(c.stop)}（只掛日盤）${c.nstop?`，夜盤緊急停損 ${f0(c.nstop)}（夜盤漲到就回補）`:''}。${c.days?gl:'損益等收盤後開始算。'}`}}
  if(ent){const e=enterSteps();if(e.none)return{lv:'near',head:'有做多訊號，|但資金太少|買不到',sub:`${esc(pe.why)}。淨值 ${f0(C)} 元不夠買 1 萬元的正2。`};return{lv:'go',head:`${T}| |做多${e.half?'（半倉）':e.big?'（VIX 加大）':''}`,sub:`${esc(pe.why)}。`,steps:pz(e.st)}}
  if(ps?.status==='pending')return{lv:'go',head:`${T}| |放空`,sub:'外資轉空，規則的多單在同一個開盤出場。抱 1～2 天，你沒有多單也可以做這筆。',steps:pz([postStep(T),['回來這頁按「填寫部位」','種類選「外資轉空後放空」，該回補時會提醒你']])};
  if(H.pending?.action==='enter'){const w=whenOf(H.pending.signalDate,true),q=retailQ();return{lv:'go',head:`${w.day}| |08:45 放空`,sub:`${esc(H.pending.why)}。`,steps:q?pz([[`放空微台 <b>${f0(q)} 口</b>`,`是做多的一半${on8()?`，行情差已經再乘 ${K8()}`:''}`],[`停損：${stopLine(p,-1)}`,'']]):[['資金不夠 1 口微台，這次不做','']]}}
  if(L.pos)return{lv:'calm',head:'規則抱著多單，|你目前空手',sub:`${md(L.pos.entryDate)} 在 ${f0(L.pos.entry)} 進場。想跟的話照常進場就好，停損用自己的進場價算；已經有單就按「填寫部位」。`};
  if(tw&&['buy','adjust','sell'].includes(tw.action)&&!etfSame()){const a=tw.action;return{lv:a==='sell'?'out':'go',head:`${T}| |${a==='buy'?'買進':a==='sell'?'賣掉':'調整'} 0050`,sub:`${esc(tw.why)}。${a==='sell'?tips():''}`,steps:a==='sell'?[['小型 0050 期貨全部賣掉，放現金','抱的是 0050 股票的話，09:00 開盤賣']]:[[`${a==='buy'?'買進':'調整到'}${srf(C,tw.weight)}（帳戶的 ${Math.round(tw.weight*100)}%）`,`${a==='buy'?'波動越大買越少。':'和原本差 2 成以上才需要調。'}量不多，用限價單掛在 0050 現價附近`]]}}
  const near=(L.near||[]).concat(H.near||[]);
  if(near.length)return{lv:'near',head:'還不用動作，|但快有訊號了',sub:near.map(esc).join('；')+'。'+tips()};
  return{lv:'calm',head:'今天不用動作',sub:tw?.action==='hold'||etfSame()?`沒有進場訊號，0050 繼續抱著（帳戶的 ${Math.round(tw.held*100)}%）${etfSame()?'，口數沒變，不用調':''}。${tips()}`:tips()?`沒有進場訊號。${tips()}`:'沒有進場訊號，空手等就好。'}}

/* ---------- 我的部位卡 ---------- */
const PILL={go:'條件成立',bad:'條件成立',near:'接近了',far:'還沒到',no:'沒超過',wait:'等資料',done:'加過了'};
const rule=(st,cond,act,w)=>`<li class="${st==='bad'?'go bad':st}"><div class="c">${cond}</div><span class="pill ${st}">${PILL[st]||'現在'}</span><div class="a">${act}</div>${w?`<div class="w">${w}</div>`:''}</li>`;
function ladder(c){const t=c.topP||(c.addP&&!c.low&&c.addP<c.px*1.15?c.addP:null),P=[c.stop,c.m.px,c.px].concat(t?[t]:[]),lo=Math.min(...P),hi=Math.max(...P),X=v=>((v-lo)/((hi-lo)||1)*100).toFixed(1);
  const x=+X(c.px),a=Math.min(+X(c.m.px),x),w=Math.abs(+X(c.m.px)-x),tr=x<14?'0':x>86?'-100%':'-50%';
  return `<div class="lad" role="img" aria-label="停損 ${f0(c.stop)}，進場 ${f0(c.m.px)}，現在 ${f0(c.px)}${t?`，補倉 ${f0(t)}`:''}"><div class="tr"><i class="${c.pnl<0?'l':''}" style="left:${a}%;width:${w}%"></i><u class="s" style="left:${X(c.stop)}%"></u><u style="left:${X(c.m.px)}%"></u>${t?`<u class="t" style="left:${X(t)}%"></u>`:''}<b style="left:${x}%"></b><span class="num" style="left:${x}%;transform:translateX(${tr})">現在 ${f0(c.px)}</span></div>
  <div class="keys"><span><i class="s"></i>停損 <b class="num">${f0(c.stop)}</b></span><span><i></i>進場 <b class="num">${f0(c.m.px)}</b></span>${t?`<span><i class="t"></i>${c.topP?'補到全倉':'補口數'} <b class="num">${f0(t)}</b></span>`:''}</div></div>`}
function boBox(c){if(!c.bo||c.top||c.add||c.hit)return'';const ev=evAct();if(ev&&c.want>ev.cap+.05)return'<div class="box y"><b>先不要加大，等消息有結果</b><br><span class="sm">外資連續大買的條件到了，但有突發消息，加大會超過倍數上限。</span></div>';
  const x=c.to(c.want),none=/不用買/.test(x.buy);return `<div class="box g" id="boBox"><b>${whenOf(S.tx.date).day} 08:45 加大 1.5 倍</b><ol class="bo">${none?'<li>口數已經夠了，不用買</li><li>按一次「修改部位」再按「儲存」，頁面就知道這次處理過了</li>':`<li>${x.buy}，加完總共${lots(x.s)}</li><li>停損不變：<b>${f0(c.stop)}</b>，觸價單的口數記得改</li><li>做完按「修改部位」，更新口數和平均成本</li>`}</ol><p class="sm mut">外資期貨 z 最近 ${BO().n} 個交易日加起來 ${sg(BSN())}。實際槓桿 ${c.eff.toFixed(2)} → ${c.want.toFixed(2)} 倍，這筆單只加這一次。口數用台灣帳戶淨值 ${f0(c.C)} 元算，不對就先改上面的數字。</p></div>`}
function posHtml(){const c=calc();if(!c)return `<p>你還沒有填部位，頁面先當作空手。</p><p class="mut sm" style="margin-top:6px">有微台、正2 的部位就按「填寫部位」，這裡會算出停損、列出每種情況要做什麼，最上面那句話也會跟著你的部位改。</p>`;
  const z=S.foreign?.z,L=c.side>0,R=[],at=c.dist/c.atr,out=L?'賣出':'回補';
  if(c.zo)R.push(rule('bad',`外資期貨 z 在 ${md(c.zo.zd)} 到 ${sg(c.zo.z)}（出場線 ${L?'−1.5':'+1.5'}）`,`${md(c.zo.d)} 08:45 就該全部${out}。還沒${out}的話，下一個開盤全部${out}`,''));
  else if(c.hit)R.push(rule('bad',`${md(c.hit.d)} 盤中碰到停損 <b class="num nw">${f0(c.stop)}</b>`,`還沒出場的話，下一個開盤全部${out}`,''));
  else{
    R.push(rule(c.near?'near':'far',`日盤盤中${L?'跌到':'漲到'} <b class="num nw">${f0(c.stop)}</b>（停損）`,`馬上全部${out}`,`${c.nstop?`夜盤漲到 ${f0(c.nstop)} 才在夜盤回補（緊急停損）`:'夜盤跌破不用動，隔天 08:45 開盤還在停損外才賣'}。還差 ${f0(c.dist)} 點，約 ${at.toFixed(1)} 天的波動。碰到的話這筆${c.atStop<0?'虧':'賺'} ${f0(Math.abs(c.atStop))} 元`));
    if(c.post){if(c.days<2||c.cut)R.push(rule(c.cut?'bad':c.d1?'no':c.days?'wait':'far',`第 1 天收盤，外資單日回補超過 <b class="num nw">${c.d1?f0(c.d1.line)+' 口':cutLine()}</b>`,'隔天 08:45 全部回補，只放空 1 天',c.d1?`${md(c.m.date)} ${chgTxt(c.d1)}`:c.days?'外資資料還沒到，約 17:13 更新；到了再看一次':'門檻＝外資前 60 天單日變化標準差的一半，會跟著變'));
      if(!c.cut)R.push(rule(c.cover?'bad':'far','第 2 個交易日收盤','隔天 08:45 全部回補',`今天是第 ${Math.max(1,c.days)} 天`))}
    else R.push(rule(c.zx?'bad':c.zn?'near':'far',`外資期貨 z ${L?'≤ −1.5':'≥ +1.5'}`,L?'隔天 08:45 全部賣出，同時放空 1～2 天':'隔天 08:45 全部回補',`現在 ${sg(z)}${c.zx?'':`，還差 ${Math.abs((L?-1.5:1.5)-z).toFixed(2)}`}${L?`。到時候放空${shortTxt()}`:''}`));
    if(c.m.mode==='retail')R.push(rule(c.ux?'bad':'far','美國散戶 z ≤ −1.5','下一個開盤全部回補',`現在 ${sg(S.retail.z)}`));
    const est=(L2,P)=>{const b=c.to(L2,P).buy;return /不用買/.test(b)?'到時候差額太小，可能不用買':`到時候大約${b}`};
    if(c.topP){const x=c.to(c.full),i1=c.topStop?'已達成':`還差 ${f0(c.m.px-c.stop)} 點`,i2=c.topClose?'已達成':`還差 ${f0(c.topP-c.px)} 點`;
      R.push(rule(c.top?'go':c.topStop||c.topClose?'near':'far',`停損移到 <b class="num nw">${f0(c.m.px)}</b> 以上，而且收盤 ≥ <b class="num nw">${f0(c.topP)}</b>`,'隔天開盤補到全倉',`停損${i1}；收盤${i2}。${c.top?x.buy:est(c.full,Math.max(c.topP,c.px))}`))}
    if(c.add||(c.target&&!c.topP)){const x=c.to(c.target),far=!c.addP||c.addP>c.px*1.15;R.push(rule(c.add?'go':'far',c.low&&!c.add?`收盤高於進場價 <b class="num nw">${f0(c.m.px)}</b>`:c.add||far?'賺錢後，實際槓桿低於目標的 9 成':`收盤 ≥ <b class="num nw">${f0(c.addP)}</b>`,'隔天開盤補口數，停損不變',`實際 ${c.eff.toFixed(2)} 倍，目標 ${c.target.toFixed(2)} 倍。${c.add?x.buy:c.low?`到時候大約${x.buy}`:far?'還很遠，先不用管':est(c.target,c.addP)}`))}
    if(c.boTo&&!c.zx){const n=BSN(),w=c.boTo(),x=c.to(c.want),up=`實際 ${c.eff.toFixed(2)} → ${w.toFixed(2)} 倍`;
      R.push(rule(c.bo?'go':c.boDone?'done':!c.boMx&&n!=null&&n>=BO().sum-1.5?'near':'far',`外資期貨 z ${BSW()}`,c.boDone?'不再加，一筆單只加一次':'隔天開盤加大 1.5 倍，停損不變',c.boDone?`${md(c.boDone)} 到過了`:c.boMx?`${n==null?'':`現在 ${sg(n)}。`}槓桿已經在上限 ${c.mx} 倍，到了也不用買`:c.bo?`現在 ${sg(n)}。${c.top||c.add?`補完再加大，總共 ${c.want.toFixed(2)} 倍。${x.buy}`:`${up}。買法在上面`}`:`${n==null?'今天的外資資料還沒到':`現在 ${sg(n)}，還差 ${(BO().sum-n).toFixed(2)}`}。${up}，${est(w,c.px)}`))}
    if(!R.some(x=>/pill (go|bad)/.test(x)))R.push(rule('ok','以上都沒有',c.post?'繼續放空，不用看盤':'繼續抱，不用看盤',c.post?'停損固定不動':`${L?'最高價':'最低價'}${L?'超過':'低於'} ${f0(c.stop+c.side*3*c.atr)}，停損才會再往${L?'上':'下'}移`))}
  const tb=c.rows.slice().reverse().map(r=>`<tr><td>${md(r.d)}（${wk(r.d)}）</td><td class="n">${f0(r.c)}</td><td class="n">${f0(r.a)}</td><td class="n">${f0(r.stop)}${r.zo?' 開盤出場':r.hit?' 碰到':r.moved?`（${r.moved>0?'+':'−'}${f0(Math.abs(r.moved))}）`:''}</td><td class="n ${c.pnlAt(r.hit?r.p:r.c)<0?'neg':'pos'}">${yuan(c.pnlAt(r.hit?r.p:r.c)).replace(' 元','')}</td></tr>`).join('');
  return `<p class="mut sm">${L?'多單':'空單'}・${posName(c)}・${md(c.m.date)} 進場・${modeName(c.m.mode)}${c.tk>1&&!['own','retail'].includes(c.m.mode)?`・小帳戶倍數（最多 ${c.mx} 倍）`:''}${c.tk<1&&!['own','retail'].includes(c.m.mode)?`・行情差時進場，只用 ${c.tk} 倍（補口數也是）`:''}</p>
  ${c.days?'':'<p class="sm" style="margin-top:4px">剛進場，損益等收盤後開始算。</p>'}<p style="margin-top:4px"${c.days?'':' hidden'}><span class="big num ${c.pnl<0?'neg':'pos'}">${yuan(c.pnl)}</span></p><p class="mut sm"${c.days?'':' hidden'}>${c.zo?`照 ${md(c.zo.d)} 開盤價 ${f0(c.zo.p)} 算`:c.hit?'碰到停損時的結果':`照 ${md(S.tx.date)} 收盤算`}，約淨值的 ${pc(c.pnl/c.C*100)}（${sg(c.R)}R），實際槓桿 ${c.eff.toFixed(2)} 倍</p>
  ${boBox(c)}${c.hit?'':ladder(c)}<h3 style="margin-top:14px">什麼情況要做什麼</h3><ul class="rules">${R.join('')}</ul>
  <details class="in2" id="dDay"><summary>停損怎麼算、每天的紀錄</summary><div class="bd sm"><p>一開始的停損＝進場價 ${f0(c.m.px)} ${L?'−':'+'} 2 × ATR ${f0(c.a0)} ＝ ${f0(c.stop0)}。${c.post?'這種空單的停損固定不動。':`之後每天收盤算「進場後${L?'最高':'最低'}價 ${f0(c.ext)} ${L?'−':'+'} 3 × 當天 ATR」，比較${L?'高':'低'}就移過去。`}</p>
  <div class="scroll"><table><tr><th>日期</th><th class="n">收盤</th><th class="n">ATR</th><th class="n">停損</th><th class="n">損益（元）</th></tr>${tb}</table></div></div></details>`}

/* ---------- 下一個訊號卡 ---------- */
function meter(v,lo,hi,zones,marks,lab){const X=x=>Math.max(0,Math.min(100,(x-lo)/(hi-lo)*100)).toFixed(1);
  return `<div class="mt" role="img" aria-label="${esc(lab)}">${zones.map(([a,b,k])=>`<i class="${k}" style="left:${X(a)}%;width:${(X(b)-X(a)).toFixed(1)}%"></i>`).join('')}${marks.map(([m,t])=>`<u style="left:${X(m)}%"></u><em style="left:${X(m)}%">${t}</em>`).join('')}<b style="left:${X(v)}%"></b></div>`}
const sig=(t,v,st,txt,m,w,dd)=>`<div class="sig"><div class="t"><span><b>${t}</b><b class="v">${v}</b>${dd?`<span class="dt">${dd}</span>`:''}</span><span class="pill ${st}">${txt}</span></div>${m}<p class="sm mut">${w}</p></div>`;
function sigHtml(){const z=S.foreign?.z,o=S.optForeign?.z,f=NX(),tx=S.tx,up=tx.close>tx.ma60,zu=S.retail?.z,h=[],e=S.etf,tw=S.sleeves?.tw,c=calc();
  const Z=[[-3,-1.5,'r'],[1.5,3,'g']],zm=[[-1.5,'−1.5'],[1.5,'+1.5']];
  h.push(`<p class="sm mut">${c&&c.side>0?'你已經有多單，新訊號不加碼。這裡先看看就好。':'兩個訊號，任何一個成立就隔天 08:45 做多。'}</p>`);
  if(z!=null)h.push(sig('外資期貨 z',sg(z),z>=1.5?'go':z>=1||z<=-1?'near':'',z>=1.5?'成立':z<=-1.5?'轉空':z<0?`離出場線差 ${(z+1.5).toFixed(2)}`:`還差 ${(1.5-z).toFixed(2)}`,meter(z,-3,3,Z,zm,`外資期貨 z ${sg(z)}`),`到 +1.5 就做多，到 −1.5 就出場${BSN()==null?'':`。最近 ${BO().n} 個交易日加起來 ${sg(BSN())}，到 +${BO().sum} 時多單要加大 1.5 倍`}`,`${md(S.foreign.date)} 收盤`));
  if(o!=null)h.push(sig('外資選擇權 z',sg(o),o>=1.5&&up&&!(z<=-1.5)?'go':o>=1&&up?'near':'',o>=1.5?(up?(z<=-1.5?'期貨轉空，不算':'成立'):'在季線下，不算'):!up?'在季線下，不算':`還差 ${(1.5-o).toFixed(2)}`,meter(o,-3,3,[[1.5,3,'g']],[[1.5,'+1.5']],`外資選擇權 z ${sg(o)}`),`到 +1.5，而且台指要在季線上。台指 ${f0(tx.close)}，季線 ${f0(tx.ma60)}（${up?'高':'低'} ${f0(Math.abs(tx.close-tx.ma60))} 點）`,`${md(S.optForeign.date)} 收盤`));
  h.push(`<h3 style="margin-top:12px">進場前的檢查</h3><p class="sm mut">${f.date?`下一個訊號日是 <b>${md(f.date)}（${wk(f.date)}）</b>。美股看它之前最後一次收盤，現在是 ${md(f.usDate)}；台指先用 ${md(tx.date)} 收盤算。${f.usDate&&f.usDate<prevWd(f.date,1)?`${md(prevWd(f.date,1))} 的美股收盤後（清晨 06:13）會再更新。`:''}`:'美股看訊號日前一晚的收盤，台指看訊號日收盤。'}費半 ${md(S.sox?.date)} 收 ${f0(S.sox?.close)}</p>`);if(FNOW()!==f)h.push(`<p class="sm mut">${twDay(tx.date)}要進場的單，已經用 ${md(S.usFilter.usDate)} 的美股收盤決定好口數，不看下面的新數字。</p>`);
  if(f.spx20!=null){const v=f.spx20*100;h.push(sig('標普 500 二十天',sg(v,v<-4.5&&v>-5.5?2:1)+'%',v<-5?'bad':v<-4?'near':'ok',v<-5?'擋住，不進場':v<-4?'快擋住了':'可以進場',meter(v,-12,12,[[-12,-5,'r']],[[-5,'−5%']],`標普 500 二十天 ${sg(v)}%`),'跌超過 5% 就不進場',`${md(f.usDate)} 美股收盤`))}
  if(tx.ma200){const v=(tx.close/tx.ma200-1)*100,lo=v<0;h.push(sig('台指離 200 日線',pc(v),f.skip?'':lo?'near':'ok',f.skip?'標普擋住，不看':lo?'最多半倉':'沒擋',meter(v,-30,30,[[-30,0,'y'],[0,30,'g']],[[0,'0%']],`台指離 200 日線 ${sg(v)}%`),`在 200 日線下，做多最多半倉、也不加大。台指 ${f0(tx.close)}，200 日線 ${f0(tx.ma200)}`,`${md(tx.date)} 收盤`))}
  if(f.vix!=null){const v=f.vix,dn=f.twAbove===false;h.push(sig('VIX',v.toFixed(1),f.skip||dn||f.below200?'':v>=25?'go':v>=22?'near':'ok',f.skip?'標普擋住，不看':f.below200?'200 日線下，不加大':dn?'季線下，不加大':v>=25?'加大':`還差 ${(25-v).toFixed(1)}`,meter(v,10,45,[[25,45,'g']],[[25,'25']],`VIX ${v.toFixed(1)}`),`標普沒擋住、台指在 200 日線和季線上時，25 以上就不減半、槓桿加大 1.5 倍（總槓桿最多 ${MAXLEV()} 倍）${dn?`。台指 ${f0(tx.close)} 在季線 ${f0(tx.ma60)} 下，現在 VIX 再高也不加大`:''}`,`${md(f.vixDate)} 美股收盤`))}
  if(f.soxGap!=null){const v=f.soxGap*100,ma=S.sox?.date===f.usDate?S.sox.close/(1+f.soxGap):0;h.push(sig('費半離 200 日線',pc(v),f.boost||f.below200?'':v<10?'near':'ok',f.boost?'VIX 高，不看':f.below200?'台指已經半倉':v<10?'只買半倉':'可以買全倉',meter(v,-40,40,[[-40,10,'y'],[10,40,'g']],[[10,'+10%']],`費半離 200 日線 ${sg(v)}%`),`不到 +10% 就只買一半${ma&&v<10?`。費半要到約 ${f0(ma*1.1)}，現在 ${f0(S.sox.close)}`:''}`,`${md(f.usDate)} 美股收盤`))}
  if(f.spx20==null&&f.soxGap==null)h.push('<p class="sm mut">美股資料抓不到，這次不套用檢查。</p>');
  const L=levT(tx.close,tx.atr),k=f.skip?0:f.boost?1.5:f.half?.5:1,s=split(CPT(),tx.close,szL(L,k||1));
  h.push(k?`<div class="box"><b>如果現在出現訊號，要買：</b><br>${lots(s)}${k<1?'（半倉）':k>1?`（VIX 加大，最多 ${MAXLEV()} 倍）`:''}<br><span class="sm mut">合計 ${s.lev.toFixed(2)} 倍，碰一次停損約虧 ${wan(s.lev*CPT()*2*tx.atr/tx.close)} 萬元（${(s.lev*200*tx.atr/tx.close).toFixed(1)}%）${on8()?`。行情差，已經只用 ${K8()} 倍`:''}</span></div>`:`<div class="box r"><b>現在就算有訊號也不進場。</b><br><span class="sm">標普 500 二十天跌超過 5%，先躲大跌。</span></div>`);
  const sk=(S.systems?.txLong?.skipped||[]).slice(-1)[0];if(sk)h.push(`<p class="sm mut" style="margin-top:8px">最近被擋掉的訊號：${md(sk.date)}，${esc(sk.filter)}</p>`);
  if(e&&tw){const on=+tw.held>0,w=Math.round((on?tw.held:tw.weightIf??1)*100),my=c?'你有台指部位，0050 先不買。':'';
    h.push(`<details class="in2" id="dEtf"><summary>沒訊號時的 0050<span class="x">${c?'先不買':on?`抱著 ${w}%`:e.above?'可以買':'不買'}</span></summary><div class="bd"><p>${my||(on?`繼續抱著，帳戶的 ${w}%（${srf(CPT(),w/100)}）。收盤跌破季線 ${(+e.ma60).toFixed(2)} 就賣。`:e.above?esc(tw.why)+'。':'0050 在季線下，放現金就好。')}</p><p class="sm mut" style="margin-top:6px">${md(e.date)} 收盤：0050 收 ${(+e.close).toFixed(2)}，季線 ${(+e.ma60).toFixed(2)}（${pc(e.gap)}）。${e.above?'':`收盤站上季線，隔天 08:45 買帳戶的 ${w}%：${srf(CPT(),w/100)}。`}</p></div></details>`)}
  if(zu!=null){const dn=!up,R=S.retail,X=S.systems?.soxLong,Ft=zu<=-1.5,Fs=zu>=1.5;h.push(`<details class="in2" id="dRet"><summary>美國散戶訊號<span class="x">${Ft||Fs&&dn?'有訊號':RN()&&rnHit(RN())?`${md(RN().useAt)} 可能有訊號`:'沒訊號'}</span></summary><div class="bd">${rnHtml()}${sig('美國散戶 z',sg(zu),Ft||Fs?'near':'',Ft?'散戶大賣':Fs?'散戶大買':'中性',meter(zu,-3,3,[[-3,-1.5,'g'],[1.5,3,'r']],[[-1.5,'−1.5'],[1.5,'+1.5']],`美國散戶 z ${sg(zu)}`),`${md(R.report)} 的部位`)}
  <ul class="rules"><li><div class="c">z ≤ −1.5（散戶大賣）</div><div class="a">費半兩倍：下週一晚上 ${usOpen(today())} 美股開盤買 USD</div><div class="w">${X?.pos?'規則現在已經抱著 USD，不會加買':'規則現在空手，到了就買'}；台指不受影響。抱著台指空單時也是回補訊號</div></li>
  <li><div class="c">z ≥ +1.5（散戶大買），而且台指收盤在季線下</div><div class="a">台指：下一個 08:45 放空微台 ${retailQ()||0} 口</div><div class="w">一年約 1 次。台指現在${dn?'在':'不在'}季線下</div></li></ul>
  <p class="sm" style="margin-top:8px"><b>這是什麼</b>：美國期貨主管機關 CFTC 公布的「交易人持倉報告」裡，那斯達克 100 期貨的「非報告部位」——部位小到不用向 CFTC 申報的交易人，大多是散戶。z＝他們的淨多單最近 2 週變化 ÷ 過去 52 週「2 週變化」的標準差。看反向：散戶一窩蜂賣，常常是低點。</p>
  <p class="sm mut" style="margin-top:6px"><b>什麼時候公布</b>：CFTC 從 2026/12/16 起一週公布兩次（週三公布週一的部位、週五公布週三的部位）。規則照回測的做法，一週只用一份：週五下午 3:30 公布的那份＝台北週六清晨 04:30（夏天 03:30），頁面週六 06:13 更新，下週一才下單。遇到假期那週沒有週三的部位，就用週一的，一樣週六才算。</p><p class="sm mut" style="margin-top:6px"><b>早一兩天買會更好嗎</b>：以前的紀錄沒有。2011 年起 53 次 z ≤ −1.5，費半從週五開盤到週一開盤平均 −0.2%；提早一兩天進場，每筆平均賺得比週一少。</p></div></details>`)}
  return h.join('')}

/* ---------- 美國帳戶 ---------- */
function usHtml(){const s=S.systems?.soxLong;if(!s)return'';const C=CAPS.US,px=S.sox.close,a=S.sox.atr,sl=S.sleeves?.us,o=[];const pe=s.pending;
  if(pe&&did(pe.signalDate,true,/散戶/.test(pe.why)))o.push(`<div class="box"><b>USD 已經在美股開盤${pe.action==='enter'?'買進':'賣出'}。</b><br><span class="sm">還沒做的話，下一個美股開盤補做。成交價等美股收盤後更新</span></div>`);
  else if(pe){const w=whenOf(pe.signalDate,/散戶/.test(pe.why)&&pe.action==='enter',true);o.push(`<div class="box ${pe.action==='enter'?'g':'r'}"><b>${w.day}美股開盤${pe.action==='enter'?`買進 USD 約 ${wan(C)} 萬元`:'賣掉全部 USD'}</b><br><span class="sm">${esc(pe.why)}${pe.action==='enter'?`。停損看費半：成交時指數 − ${f0(2*a)} 點`:''}</span></div>`)}
  else if(s.pos)o.push(`<div class="box"><b>USD 繼續抱。</b><br><span class="sm">${md(s.pos.entryDate)} 費半 ${f0(s.pos.entry)} 進場，現在 ${f0(px)}（${pc((px/s.pos.entry-1)*100)}）。費半跌到 <b>${f0(s.pos.stop)}</b> 就賣；外資期貨 z ≤ −1.5 也賣</span></div>`);
  else o.push(rnHtml()||'<p>USD 沒有訊號。</p>');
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
function trkHtml(k){const s=S.systems?.[k],t=k==='txLong'?s?.track&&TRK():s?.track;if(!t)return'';const [n,c]=LAMP[t.level]||LAMP.ok,hs=t.hist||{},ac=t.mode==='acct'&&t.acct,dv=ac?t.acct.dd*100:t.ddR,sl=ac?t.stopPct:t.stopLine,hl=ac?t.checkPct:t.halfLine,w=Math.min(100,Math.max(0,dv/sl*100)),h=Math.min(100,hl/sl*100);
  return `<div><h3>${NAME[k]}<span class="pill ${c}">${n}</span></h3><p class="sm mut">${t.n?`${t.n} 筆，贏 ${t.wins} 筆，累積 <b>${sg(t.nowR)}R</b>，平均 ${sg(t.avgR??0)}R（回測 ${sg(hs.avgR??0)}R）`:`還沒有平倉的單${t.openR?`，持有中 ${sg(t.openR)}R`:''}。回測平均一筆 ${sg(hs.avgR??0)}R，一年約 ${hs.perYear<1?'1':Math.round(hs.perYear)} 筆`}</p><div class="dd" role="img" aria-label="目前回檔 ${ac?`${Math.abs(dv).toFixed(1)}%`:`${sg(t.ddR,1)}R`}"><i class="${esc(t.level)}" style="width:${w}%"></i><u style="left:${h}%"></u></div><p class="sm mut">${ac?`台灣帳戶照規則（${md(S.ruleAccount?.start||t.acct.start)} 起，含放空與 0050${t.mine?`，用你的 ${S.small.k} 倍算`:''}）從高點回檔 ${Math.abs(dv).toFixed(1)}%。${Math.abs(hl)}% 提醒檢查，${Math.abs(sl)}% 暫停${hs.acctDD!=null?`（回測最大 ${Math.abs(t.mine&&hs.acctDDS||hs.acctDD).toFixed(1)}%）`:''}`:`現在回檔 ${Math.abs(t.ddR).toFixed(1)}R。${Math.abs(t.halfLine)}R 提醒檢查，${Math.abs(t.stopLine)}R 暫停`}${t.level!=='ok'?`<br><b>${esc(t.text)}</b>`:''}${k==='txLong'&&s.gap&&['watch','warn'].includes(s.gap.level)?`<br>${esc(s.gap.text)}`:''}</p></div>`}
function states(){const c=calc(),sy=S.systems||{},ps=S.postShort;const st=c?(c.side>0?'long':c.m.mode==='post2'?'post':'short'):'flat';
  for(const k of ['flat','long','post','short']){const d=$('s-'+k),on=k===st;d.classList.toggle('now',on);d.querySelector('summary .x').textContent=on?'你現在在這裡':'';if(on&&!d.dataset.o&&loaded){d.open=true;d.dataset.o='1'}}
  $('wNow').textContent=S.sleeves?.tw?.weightIf!=null?`${Math.round(S.sleeves.tw.weightIf*100)}%（照現在的波動）`:'一部分'}
function sizeShow(){const p=S.tx.close,a=S.tx.atr,L=levT(p,a),C=CPT(),r=k=>{const s=split(C,p,szL(L,k));return `<tr><td>${k===1?'全倉':k>1?'VIX 加大':'半倉'}</td><td class="n">${s.q} 口</td><td class="n">${s.e?wan(s.e)+' 萬':'—'}</td><td class="n">${s.lev.toFixed(2)} 倍</td><td class="n">${f0(s.lev*C*2*a/p)}</td></tr>`};
  $('sizeX').textContent=`淨值 ${wan(CAPS.TW)} 萬`;
  $('sizeT').innerHTML=`<p class="sm mut">用淨值 ${f0(C)} 元${parts()>1?'（三份裡的一份）':''}、台指 ${f0(p)}、ATR ${f0(a)} 算${on8()?`，行情差只用 ${K8()} 倍`:small()?'，用小帳戶倍數':''}：</p><div class="scroll"><table><tr><th>做多</th><th class="n">微台</th><th class="n">正2</th><th class="n">槓桿</th><th class="n">停損一次虧（元）</th></tr>${r(1)}${r(.5)}${r(1.5)}</table></div><p class="sm mut">外資轉空後放空（做多全倉的 ${POSTK()} 倍${TK()>1?`，最多 ${S.small.max} 倍`:''}）：${shortTxt()}。美國散戶放空：${retailQ()?`微台 ${retailQ()} 口`:'不夠 1 口，不做'}。</p>`}
function results(){const b=BT,d=(x,n=0)=>Math.abs(x).toFixed(n);
  $('nbC').textContent=`約 ${d(b.nb.cagr[2])}%`;$('nbD').textContent=`−${d(b.nb.dd[2])}%`;$('nbW').textContent=`−${d(b.nb.dd[0])}%`;
  $('btH').textContent=`40 萬變 ${f0(b.s.fin)} 萬`;$('btC').textContent=d(b.s.cagr)+'%';$('btD').textContent='−'+d(b.s.dd)+'%';$('btS').textContent=b.s.sh.toFixed(2);$('b5C').textContent=d(b.s50.cagr)+'%';$('b5D').textContent='−'+d(b.s50.dd)+'%';$('b5S').textContent=b.s50.sh.toFixed(2);
  const ys=Object.keys(b.yr.new),mx=Math.max(...ys.map(y=>Math.max(b.yr.new[y],b.yr.h50[y]))),mn=Math.min(0,...ys.map(y=>Math.min(b.yr.new[y],b.yr.h50[y]))),X=v=>(v-mn)/(mx-mn)*100,bar=(v,e)=>`<div class="tk"><i class="${e?'e ':''}${v<0?'m':''}" style="left:${Math.min(X(0),X(v))}%;width:${Math.abs(X(v)-X(0))}%"></i></div><span class="n">${pc(v,0)}</span>`;
  $('yrs').innerHTML='<div class="lg"><span><i></i>這套規則</span><span><i class="e"></i>0050</span></div>'+ys.map(y=>`<div class="yr"><b style="grid-row:span 2">${y}</b>${bar(b.yr.new[y])}${bar(b.yr.h50[y],1)}</div>`).join('')+'<p class="sm mut">2018 從 8 月算，2026 算到 '+md(b.asof)+'。</p>';
  $('steps').innerHTML='<tr><th>做法</th><th class="n">40 萬變</th><th class="n">年化</th><th class="n">回檔</th><th class="n">Sharpe</th></tr>'+b.steps.map((r,i)=>`<tr${i===b.steps.length-1?' class="pick"':''}><td class="wr">${r[0]}</td><td class="n">${f0(r[1])} 萬</td><td class="n">${r[2].toFixed(1)}%</td><td class="n">−${d(r[3],1)}%</td><td class="n">${r[4].toFixed(2)}</td></tr>`).join('');
  const K={topup:'補滿',add:'補口數',boost:'連買加大'};
  $('trL').innerHTML='<tr><th>進場</th><th>出場</th><th class="n">台指漲跌</th><th class="n">R</th></tr>'+b.trades.slice().reverse().map(t=>`<tr><td>${t[0].slice(2)}<br><span class="mut">${t[1]}</span></td><td>${md(t[2])}<br><span class="mut">${t[5]}${t[6].length?'、'+[...new Set(t[6])].map(k=>K[k]+(t[6].filter(x=>x===k).length>1?` ${t[6].filter(x=>x===k).length} 次`:'')).join('、'):''}</span></td><td class="n ${t[3]<0?'neg':'pos'}">${pc(t[3])}</td><td class="n ${t[4]<0?'neg':'pos'}">${sg(t[4])}</td></tr>`).join('');
  $('trN').textContent=`8 年共 ${b.n} 筆，${b.win}% 賺錢，平均 +${b.avgR}R。抱的天數中間值是 ${b.days} 天。${b.held?`${md(b.held[0])} 那筆（${f0(b.held[1])}${b.held[2]<1?' 半倉':''}）還沒出場，沒算在表裡。`:''}`;
  $('trP').innerHTML='<tr><th>放空</th><th>回補</th><th class="n">損益</th><th>說明</th></tr>'+b.posts.slice().reverse().map(t=>`<tr><td>${t[1].slice(2)}</td><td>${md(t[2])}</td><td class="n ${t[3]<0?'neg':'pos'}">${pc(t[3])}</td><td>${({'放空 2 天到期':'抱滿 2 天','放空 1 天，外資大量回補':'外資回補，只放 1 天','多單進場，提早回補':'改做多'}[t[4]]||t[4])}</td></tr>`).join('');
  $('trS').innerHTML='<tr><th>放空</th><th>回補</th><th class="n">損益</th><th class="n">R</th></tr>'+b.shorts.slice().reverse().map(t=>`<tr><td>${t[0].slice(2)}</td><td>${t[1].slice(2)}</td><td class="n ${t[2]<0?'neg':'pos'}">${pc(t[2])}</td><td class="n ${t[3]<0?'neg':'pos'}">${sg(t[3])}</td></tr>`).join('');
  $('rsA').textContent=f0(b.s.fin);$('rsB').textContent=f0(b.sr.fin);$('usFin').textContent=f0(b.us.fin);$('usCagr').textContent=b.us.cagr.toFixed(0);$('usDd').textContent='−'+d(b.us.dd)}
let HX=null,LOGY=false;const TOPY=Math.ceil(Math.max(...BT.eq.map(q=>q[1]))*40/1000)*1000;   // 固定刻度的最上面一格
const scale=g=>{LOGY=g;$('scLin').setAttribute('aria-pressed',!g);$('scLog').setAttribute('aria-pressed',g);$('scU').textContent=g?'單位萬元，每格倍數相同':'單位萬元，每格 1,000 萬';$('scN').textContent=g?'每一格是差不多的倍數，看得出早年的漲跌。':'看得出實際差多少錢。2024 年以前金額小，會貼在底下。';draw()};
function draw(){const v=$('chart'),W=v.clientWidth,H=v.clientHeight;if(!W)return;const l=58,r=14,t=12,bt=26,A=BT.eq,h=new Map(BT.h50),D=A.map(x=>+pd(x[0])),x0=D[0],x1=D[D.length-1];
  const tk=LOGY?[40,100,300,1000,3000,10000]:Array.from({length:TOPY/1000+1},(_,i)=>i*1000),lo=Math.log(28),hi=Math.log(TOPY),X=d=>l+(d-x0)/(x1-x0)*(W-l-r),Y=w=>LOGY?t+(hi-Math.log(w))/(hi-lo)*(H-t-bt):t+(1-w/TOPY)*(H-t-bt);
  const path=a=>a.map((p,i)=>(i?'L':'M')+X(+pd(p[0])).toFixed(1)+' '+Y(p[1]*40).toFixed(1)).join('');
  const ys=[];for(let y=2019;y<=2026;y+=W<520?2:1)ys.push(y);
  v.innerHTML=tk.map(w=>`<line x1="${l}" x2="${W-r}" y1="${Y(w)}" y2="${Y(w)}" stroke="var(--line)"/><text x="${l-8}" y="${Y(w)+4}" text-anchor="end">${f0(w)}</text>`).join('')+ys.map(y=>`<text x="${X(+new Date(y,0,1))}" y="${H-6}" text-anchor="middle">${y}</text>`).join('')+`<defs><linearGradient id="eqFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--chart)" stop-opacity=".34"/><stop offset="1" stop-color="var(--chart)" stop-opacity="0"/></linearGradient></defs><path d="${path(A)}L${X(x1).toFixed(1)} ${H-bt}L${l} ${H-bt}Z" fill="url(#eqFill)"/><path d="${path(BT.h50)}" fill="none" stroke="var(--ch2)" stroke-width="2.5" stroke-linejoin="round"/><path d="${path(A)}" fill="none" stroke="var(--chart)" stroke-width="3" stroke-linejoin="round"/><line id="cx" y1="${t}" y2="${H-bt}" stroke="var(--mute)" visibility="hidden"/>`;
  HX={X,A,D,h,W}}
function hover(e){if(!HX)return;const b=$('chart').getBoundingClientRect(),x=e.clientX-b.left;let i=0,m=1e9;HX.D.forEach((d,k)=>{const q=Math.abs(HX.X(d)-x);if(q<m){m=q;i=k}});const a=HX.A[i],cx=HX.X(HX.D[i]);let o=BT.h50[0][1];for(const q of BT.h50){if(q[0]>a[0])break;o=q[1]}
  const c=document.getElementById('cx');c.setAttribute('x1',cx);c.setAttribute('x2',cx);c.setAttribute('visibility','visible');const p=$('tip');p.hidden=false;p.innerHTML=`${a[0].replaceAll('-','/')}<br>規則 <b>${f0(a[1]*40)}</b> 萬<br>0050 <b>${f0(o*40)}</b> 萬`;p.style.left=Math.max(0,Math.min(HX.W-p.offsetWidth,cx+(cx>HX.W/2?-p.offsetWidth-10:10)))+'px'}
const unhover=()=>{$('tip').hidden=true;document.getElementById('cx')?.setAttribute('visibility','hidden')};

/* ---------- 小季：cat_rig.js 骨架、cat_art.js 圖、cat_cloth.js 衣服、cat_move.js 姿勢和動作、cat_talk.js 台詞和互動，build.py 插進來 ---------- */
/*__CAT__*/
const SL=[[15,'star',['今天吃鮭魚！','截圖可以，加碼不行喵。','漲這麼多，記得停損也往上移。']],[4,'happy',['不錯不錯。','耳朵豎起來了。','賺錢的時候也要照規則。']],[.01,'grin',['有賺就好。','小小的，也很可愛。']],[-3,'blank',['還好，沒什麼感覺。','抖一下而已。','這種天天都有。']],[-8,'think',['有點痛，但是算過了。','深呼吸。','停損還在喔。']],[-14.99,'worry',['皺眉頭了喵。','這就是為什麼要掛停損。','今天的點心可能要減半。']],[-30,'shock',['一次超過 15% 了！','規則會叫你先減倍數。','毛都炸開了。']],[-60,'cry',['嗚……這個倍數太大了。','不要讓這種事發生喵。']],[-1e9,'dizzy',['K 線在轉……帳戶快不見了……','我要昏倒了。']]];
/* ---------- 拉拉看：台指一次跳 x%，帳戶約變動 倍數 × x%（倍數和突發消息那張卡用同一個） ---------- */
let jpSet=false;const GAPS={dn:[[8,1],[5,5],[3,23]],up:[[8,2],[5,4],[3,17]]};   // 2015 年以來台指日盤開盤跳空次數
function jpPos(){const P=evPos(),p=S.tx.close,a=S.tx.atr,ps=S.postShort,L=S.systems?.txLong||{},H=S.systems?.txShort||{};
  if(!P||!(P.lev>0))return{who:calc()?.hit?'你的單照規則已經出場。下面先假設照規則做多':'沒有台指部位。先假設照規則做多',side:1,lev:split(CPT(),p,szL(levT(p,a),FNOW().size||1)).lev,stop:p-2*a};
  const st=P.mine?P.c.stop:P.plan?0:P.side>0?L.pos?.stop:ps?.status==='hold'?ps.stop:H.pos?.stop;return{who:P.who,side:P.side,lev:P.lev,stop:st||p-P.side*2*a}}
function jumpShow(){const J=jpPos(),p=S.tx.close,C=CPT(),el=$('jpIn');if(!jpSet)el.value=J.side>0?-3:3;
  const x=+el.value,t=J.lev>0?EVMAX/J.lev:99,r=J.side*J.lev*x,np=p*(1+x/100),bad=x*J.side<0,ax=Math.abs(x),over=bad&&(J.side>0?np<=J.stop:np>=J.stop),big=r<=-EVMAX+.001;
  $('jpWho').textContent=`${J.who}，約 ${J.lev.toFixed(1)} 倍。拉小季的頭，紅色那段是一次虧超過帳戶 15%。`;
  const w=Math.max(0,(10-t)/20*100);$('jpBad').style.cssText=J.side>0?`left:0;width:${w}%`:`right:0;width:${w}%`;
  const jx=$('jpCat'),j0=jx.offsetLeft;jx.style.left=`calc(32px + (100% - 64px)*${(x+10)/20})`;const sl=SL.find(q=>r>=q[0]);K2.setMood(x?sl[1]:'calm');if(jx.offsetWidth){K2.shift((j0-jx.offsetLeft)*1.5,0);k2Go()}   // 拉得越快，頭髮甩得越大
  const g=(x<0?GAPS.dn:GAPS.up).find(q=>ax>=q[0]),tx=`台指${x<0?'跌':'漲'} ${ax}%，帳戶約 ${pc(r)}`;el.setAttribute('aria-valuetext',x?tx:'不動');
  $('jpOut').innerHTML=`<p class="sm mut">台指 <span class="num">${f0(p)}</span> → <span class="num">${f0(np)}</span>（${x?pc(x):'不動'}）</p><p><span class="big num ${r<0?'neg':r>0?'pos':''}">${r?yuan(C*r/100):'0 元'}</span> <span class="nw">約帳戶的 ${r?pc(r):'0%'}</span></p>
  ${r<=-100?'<p class="sm neg">會虧掉整個帳戶，還要補錢。</p>':''}<p class="sm" style="margin-top:4px">${!x?`停損在 <b class="num">${f0(J.stop)}</b>。往左是跌，往右是漲。`:!bad?'方向對的時候不用做什麼，照規則抱。':over?`會直接跳過停損 <b class="num">${f0(J.stop)}</b>，只能用開盤價出場，虧得比停損多。`:`還沒碰到停損 <b class="num">${f0(J.stop)}</b>，還差 ${f0(Math.abs(np-J.stop))} 點。`}</p>
  <p class="sm mut">${g?`2015 年以來，台指開盤往${x<0?'下':'上'}跳 ${g[0]}% 以上有 ${g[1]} 次，約 2,900 個交易日。`:x?'不到 3% 的跳空比較常見，口數已經把平常的波動算進去了。':''}</p><p class="sm" style="margin-top:6px"><b>小季：</b>${x?sl[2][Math.round(ax*2)%sl[2].length]:'拉我，往左或往右。'}</p>`}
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
    if(c&&(c.top||c.add||c.bo)&&c.want>ev.cap+.05&&/補|加大/.test(v.head))v={lv:'near',head:`先不要${c.top||c.add?'補口數':'加大'}，|等消息有結果`,sub:`${w}，現在${c.top||c.add?'補':'加大'}會超過 ${ev.cap.toFixed(1)} 倍的上限。停損不變：${f0(c.stop)}。`,steps:ev.need?[[ev.keep,'方向不變']]:[]};
    else if(ev.need&&(c||ev.P.plan))v=v.lv==='go'||v.lv==='out'?(c?v:{...v,steps:[st,...(v.steps||[])]}):!c?v:{lv:'go',head:'先減倍數，|方向不變',sub:`${w}，${esc(ev.P.who)} ${ev.P.lev.toFixed(1)} 倍會虧掉帳戶的 ${(ev.P.lev*ev.g).toFixed(0)}%。`,steps:c?[[ev.keep,ev.n?'夜盤就可以減，不用等明天開盤':`微台夜盤就可以平倉，${ev.alt} 等下一個 09:00 開盤買`],[`停損不變：<b>${f0(c.stop)}</b>`,'觸價單口數記得改'],['回來這頁更新口數','']]:[st]}}
  if(u)v=v.lv==='go'||v.lv==='out'?{...v,steps:[...(v.steps||[]),['美國帳戶：'+u.st[0],u.st[1]]]}:{lv:'go',head:`${u.day}|美國帳戶|要下單`,sub:`台灣帳戶：${esc(v.head.replaceAll('|',''))}。${v.sub||''}`,steps:[u.st]};
  $('hero').dataset.lv=v.lv;$('vHead').innerHTML=v.head.split('|').map(x=>x===' '?x:`<span style="display:inline-block">${esc(x)}</span>`).join('');$('vSub').innerHTML=v.sub||'';$('vSteps').innerHTML=(v.steps||[]).map(([a,b])=>`<li><div>${a}${b?`<small>${b}</small>`:''}</div></li>`).join('');$('vSteps').hidden=!(v.steps||[]).length;
  const dt=dates();$('vMeta').innerHTML=`資料：台指和外資 ${md(S.tx.date)}（${wk(S.tx.date)}）收盤・費半 ${md(S.sox?.date)} 美股收盤・頁面同步 ${stamp(SYNC)}${dt.bad.length?`<br><b>還沒更新：${dt.bad.join('、')}</b>`:''}`;
  $('dates').innerHTML=`<ul class="dl">${dt.rows.map(([k,v])=>`<li><span>${k}</span><span>${v}</span></li>`).join('')}</ul>`;$('datesX').textContent=dt.bad.length?`${dt.bad.length} 項還沒更新`:'都是最新的';
  put('plan',planHtml());put('mkBox',mkHtml());put('evBox',evHtml());$('secHp').hidden=!S.health?.y1&&!S.lev8;put('hpBox',hpHtml());autoSync(dt);
  const late=!s&&((v.steps||[]).length||v.todo)&&nextWd(S.tx.date)===today()&&now().getHours()>=9;$('stale').hidden=!s&&!late;if(late)$('stale').textContent='這是今天早上開盤的單。還沒做的話現在補做也可以，做完記得更新部位。';if(s)$('stale').textContent=`資料停在 ${md(S.tx.date)}，還沒有 ${md(s)} 的。休市的話不用管，不然請先更新資料再下單。`;
  put('pos',posHtml());put('sig',sigHtml());$('secGap').hidden=!GP();put('gapBox',gapHtml());$('secNight').hidden=!NT();{const [a,b='']=nightHtml().split(NCUT);put('nightTop',a);put('nightBox',b);ntCalc()}$('secSp').hidden=parts()<2;put('spBox',spHtml());$('edit').textContent=MY?'修改部位':'填寫部位';$('edit').hidden=editing;
  $('usToday').hidden=!(CAPS.US>0);$('usX').textContent=CAPS.US>0?`淨值 ${wan(CAPS.US)} 萬`:'沒有使用';if(CAPS.US>0)$('usBox').innerHTML=usHtml();
  fairShow();states();sizeShow();$('trk').innerHTML=['txLong','txShort'].concat(CAPS.US>0?['soxLong']:[]).map(trkHtml).join('');catSync(v);jumpShow();spy();badges(dt)}
function modes(v){const d=$('mDir').value;$('mMode').innerHTML=MODES[d].map(([k,t])=>`<option value="${k}">${t}</option>`).join('');$('mMode').value=MODES[d].some(x=>x[0]===v)?v:d==='1'?(S.usFilter?.boost?'boost':S.usFilter?.half?'half':'full'):'post2';$('lEtf').textContent=d==='1'?'正2 買進金額（元，沒有就留空）':'反1 買進金額（元，沒有就留空）'}
function openForm(){editing=true;const m=MY||{dir:S.postShort&&['pending','hold'].includes(S.postShort.status)?-1:1,mul:10,qty:1,px:'',date:'',etf:0,avg:0,mode:''};
  $('mDir').value=String(m.dir);modes(m.mode);$('mMul').value=String(m.mul);$('mQty').value=m.qty;$('mPx').value=m.px||'';$('mEtf').value=m.etf?f0(m.etf):'';$('mAvg').value=m.avg||'';$('mErr').textContent='';
  const ds=(S.txBars||[]).map(b=>b[0]).slice(-45),nx=nextWd(S.tx.date);ds.push(nx);if(m.date&&!ds.includes(m.date))ds.unshift(m.date);ds.reverse();
  $('mDate').innerHTML=ds.map(d=>`<option value="${esc(d)}">${md(d)}（${wk(d)}）</option>`).join('');$('mDate').value=m.date||(today()>=nx?nx:S.tx.date);
  $('mClear').hidden=!MY;$('form').hidden=false;$('edit').hidden=true;$('mDir').focus()}
function closeForm(){editing=false;$('form').hidden=true;render();$('edit').focus()}
$('plan').addEventListener('change',e=>{if(e.target.id!=='smT')return;SMOFF=!e.target.checked;keep();render();$('smT')?.focus()});
$('edit').addEventListener('click',openForm);$('mCancel').addEventListener('click',closeForm);$('mDir').addEventListener('change',()=>modes(''));
$('mClear').addEventListener('click',()=>{MY=null;keep();closeForm()});
$('form').addEventListener('submit',e=>{e.preventDefault();const m={dir:+$('mDir').value,mul:+$('mMul').value,qty:Math.floor(num($('mQty').value)),px:num($('mPx').value),date:$('mDate').value,etf:Math.round(num($('mEtf').value)),avg:num($('mAvg').value),mode:$('mMode').value};
  const er=!(m.px>0)?'請填進場價。':!m.qty&&!m.etf?'口數和 ETF 金額至少要填一個。':Math.abs(m.px/S.tx.close-1)>.6||m.avg&&Math.abs(m.avg/m.px-1)>.6?'進場價和現在的台指差太多，請再確認一次。':'';if(er){$('mErr').textContent=er;return}const same=MY&&MY.date===m.date&&MY.dir===m.dir,old=same&&calc();m.tk=same?tkOf(MY):tkAt(m.date);if(same){if(MY.bo)m.bo=MY.bo;if(old?.bo&&DN())m.bo=S.tx.date}MY=m;keep();closeForm();$('hPos').scrollIntoView({block:'start'})});
for(const k of ['TW','US']){const el=$('cap'+k);el.addEventListener('input',()=>{const r=el.value.replace(/[^\d]/g,''),v=+r;if(v>=10000||(k==='US'&&r!=='')){CAPS[k]=v;keep();render()}});el.addEventListener('blur',showCaps)}
/* ---------- 介面：外觀切換、段落捷徑（手機在上面、電腦在側邊欄）。只管畫面，不碰資料 ---------- */
const NAVS={today:[['secPlan','買多少','wallet','#2f6bff'],['secPos','我的部位','pin','#8a56f0'],['secMk','規則的部位','clock','#12a594'],['secGap','空手當沖','dawn','#d9661f'],['secNight','夜盤單','moon','#5b5fd6'],['secSp','另外兩份','swap','#12a594'],['secEv','突發消息','bolt','#f4552f'],['secJp','拉拉看','pull','#f0588f'],['secHp','健康檢查','heart','#e0435c'],['secSig','進場訊號','signal','#0c9bdc'],['usToday','美國帳戶','globe','#3f62d8'],['dDates','資料日期','data','#6b7489'],['dFair','貴不貴','tag','#d98a00']],
  rules:[['secDay','每天做什麼','today','#2f6bff'],['s-flat','空手','circle','#6b7489'],['s-long','抱多單','up','#0f9d58'],['s-post','轉空後放空','swap','#e0701a'],['s-short','抱空單','down','#d63a2f'],['d-size','要買多少','ruler','#2f6bff'],['d-gap','空手當沖','dawn','#d9661f'],['d-night','夜盤單','moon','#5b5fd6'],['d-big','100 萬以上','target','#12a594'],['d-ev','減倍數','bolt','#f4552f'],['d-word','名詞','help','#8a56f0'],['d-faq','怎麼辦','wrench','#12a594'],['d-us','美國帳戶','globe','#3f62d8'],['d-weak','弱點','shield','#d98a00'],['secLog','更新紀錄','news','#6b7489']],
  results:[['secTrk','實戰追蹤','pulse','#0f9d58'],['secExp','可以期待多少','target','#8a56f0'],['secBt','回測','results','#2f6bff']]};
const ico=(k,c)=>`<span class="ic" style="--c:${c}"><svg class="i" aria-hidden="true"><use href="#i-${k}"/></svg></span>`;
for(const [id,,k,c] of Object.values(NAVS).flat())if(id!=='secLog')$(id).querySelector('h2,summary').insertAdjacentHTML('afterbegin',ico(k,c));
let JT='',JL='',JA=0;   // JL＝剛點的捷徑：捲到定位後先維持亮著，自己捲走才換
function jumps(t){JT=t;const h=NAVS[t].map(([id,n,k,c])=>`<button type="button" data-j="${id}">${ico(k,c)}${n}</button>`).join('');$('jumps').innerHTML=h;$('sub').innerHTML=h;$('jumps').scrollLeft=0;JL='';spy();rdPaint();jEdge()}
function spy(){if(JL&&Date.now()-JA>1200){const q=$(JL).getBoundingClientRect().top;if(q<-160||q>innerHeight*.75)JL=''}let on=JL,m=-1e9;const y=innerWidth>=1000?90:150;for(const [id] of NAVS[JT]||[]){const e=$(id),n=e.hidden;document.querySelectorAll(`[data-j="${id}"]`).forEach(b=>b.hidden=n);const t=e.getBoundingClientRect().top;if(!JL&&!n&&t<=y&&t>m+4){on=id;m=t}}   // 兩欄並排時算左邊那張
  document.querySelectorAll('[data-j]').forEach(b=>{const s=b.dataset.j===on,w=b.getAttribute('aria-current')==='true';if(s===w)return;if(!s){b.removeAttribute('aria-current');return}b.setAttribute('aria-current','true');const p=b.parentElement;if(p.id==='jumps')p.scrollTo({left:b.offsetLeft-(p.clientWidth-b.offsetWidth)/2,behavior:calmMotion()?'auto':'smooth'})})}
for(const t of ['wheel','touchmove'])addEventListener(t,()=>{if(Date.now()-JA>300)JL=''},{passive:true});
let spyT=0;addEventListener('scroll',()=>{if(!spyT)spyT=requestAnimationFrame(()=>{spyT=0;spy()})},{passive:true});
document.addEventListener('click',e=>{const b=e.target.closest?.('[data-j]');if(!b)return;const d=$(b.dataset.j);if(d.tagName==='DETAILS')d.open=true;else if(d.id==='secLog')d.querySelector('details').open=true;JL=b.dataset.j;JA=Date.now();spy();d.scrollIntoView({behavior:calmMotion()?'auto':'smooth',block:'start'})});
/* 捷徑列：滑鼠按住拖，放開有慣性，拉過頭會彈回來；也有左右箭頭（觸控用瀏覽器原本的滑動） */
const JR=$('jumps'),hasMouse=()=>document.documentElement.classList.add('ms'),jMax=()=>JR.scrollWidth-JR.clientWidth;
let JD=null,JM=false,JX=false,JZ=0,JO=0;   // JD＝正在按、JM＝真的在拖、JX＝這次放開不算點、JZ＝慣性動畫、JO＝拉過頭多少
if(matchMedia('(hover:hover) and (pointer:fine)').matches)hasMouse();addEventListener('pointermove',function f(e){if(e.pointerType==='mouse'){hasMouse();removeEventListener('pointermove',f)}},{passive:true});
function jEdge(){const m=jMax();JR.classList.toggle('more',m>2);$('jL').hidden=JR.scrollLeft<=2;$('jR').hidden=JR.scrollLeft>=m-2;
  for(const [k,d] of [['jL',-1],['jR',1]]){const n=jOff(d).map(x=>x.n),v=n.includes('!')?'!':n.length?'1':'';if(v)$(k).dataset.n=v;else delete $(k).dataset.n}}   // 紅點在畫面外的話，邊緣也亮一個
const jOff=d=>[...JR.querySelectorAll('.ic[data-n]')].map(e=>{const b=e.closest('button');return{b,n:e.dataset.n,x:b.offsetLeft-JR.scrollLeft}}).filter(o=>d>0?o.x+30>JR.clientWidth-(o.b===JR.lastElementChild?0:34):o.x<34&&JR.scrollLeft>2);
const jOver=v=>{JO=v;JR.style.translate=v?`${v.toFixed(1)}px 0`:''},jBack=()=>{JR.classList.add('back');jOver(0)};
function jFling(v){let x=JR.scrollLeft,t=performance.now();const m=jMax(),step=n=>{const dt=Math.min(40,Math.max(0,n-t));t=n;x+=v*dt;v*=Math.exp(-dt/325);   // 325＝和 iPhone 捲動差不多的減速
    if(x<0||x>m){JR.scrollLeft=x<0?0:m;JZ=0;const o=Math.max(-24,Math.min(24,-v*26));if(Math.abs(o)>2){JR.classList.add('back');jOver(o);setTimeout(()=>{if(!JD)jBack()},120)}return}
    JR.scrollLeft=x;JZ=Math.abs(v)>.02?requestAnimationFrame(step):0};JZ=requestAnimationFrame(step)}
JR.addEventListener('pointerdown',e=>{JM=false;JX=!!JZ;cancelAnimationFrame(JZ);JZ=0;if(e.pointerType==='mouse'&&!e.button&&jMax()>2){JR.classList.remove('back');JD={x:e.clientX,l:JR.scrollLeft,s:[]}}});
JR.addEventListener('pointermove',e=>{if(!JD)return;if(!e.buttons){jUp();return}if(!JM){if(Math.abs(e.clientX-JD.x)<5)return;JM=JX=true;JD.x=e.clientX;JR.classList.add('drag');try{JR.setPointerCapture(e.pointerId)}catch(x){}}
  JD.s.push([e.timeStamp,e.clientX]);while(JD.s.length>2&&e.timeStamp-JD.s[0][0]>90)JD.s.shift();
  const x=JD.l-(e.clientX-JD.x),m=jMax(),o=x<0?x:x>m?x-m:0;JR.scrollLeft=x;if(o||JO)jOver(o?-Math.sign(o)*46*(1-1/(Math.abs(o)/110+1)):0)});
function jUp(e){const d=JD;if(!d)return;JD=null;JR.classList.remove('drag');setTimeout(()=>JX=false,0);if(!JM)return;JM=false;if(JO){jBack();return}
  const a=d.s[0],z=d.s[d.s.length-1];if(!e||calmMotion()||!a||z[0]-a[0]<8||e.timeStamp-z[0]>70)return;const v=Math.max(-4,Math.min(4,-(z[1]-a[1])/(z[0]-a[0])));if(Math.abs(v)>.06)jFling(v)}
for(const t of ['pointerup','pointercancel'])addEventListener(t,jUp);
JR.addEventListener('click',e=>{if(JX){JX=false;e.preventDefault();e.stopPropagation()}},true);   // 拖完放開、或按住讓它停下來，都不算點
JR.addEventListener('dragstart',e=>e.preventDefault());JR.addEventListener('scroll',jEdge,{passive:true});new ResizeObserver(jEdge).observe(JR);
for(const [k,d] of [['jL',-1],['jR',1]])$(k).addEventListener('click',()=>{cancelAnimationFrame(JZ);JZ=0;const o=jOff(d),t=o[d>0?0:o.length-1];JR.scrollBy({left:t?t.x-(JR.clientWidth-t.b.offsetWidth)/2:d*JR.clientWidth*.7,behavior:calmMotion()?'auto':'smooth'})});
/* 往下看內容時把上下兩列收起來，往回捲一點就出現；點捷徑跳過去時不收 */
let LY=scrollY,DY=0;function bars(){const r=document.documentElement.classList,y=scrollY,d=y-LY;LY=y;if(!d)return;if(Date.now()-JA<1300||y<120||y+innerHeight>document.documentElement.scrollHeight-60){DY=0;r.remove('down');return}
  DY=(d>0)===(DY>0)?DY+d:d;if(DY>36)r.add('down');else if(DY<-12)r.remove('down')}
addEventListener('scroll',bars,{passive:true});
/* ---------- 紅點。只讀畫面已經算好的東西，不影響規則 ----------
   rdAl：要處理，處理完才消失（和最上面那句話用同一個判斷）。rdNew：內容有變、還沒看過，看過 1 秒就消失。
   rdSig 每段給 [前提, 內容, 說明]：前提（自己改的淨值、部位）變了不算新東西。看過的內容存在 localStorage swingSeen，每台裝置各自記 */
let rdSeen={},rdAl={},rdNew={},rdT={},rdLive=false;try{rdSeen=JSON.parse(localStorage.getItem('swingSeen')||'{}')||{}}catch(e){}
const rdSave=()=>{try{localStorage.setItem('swingSeen',JSON.stringify(rdSeen))}catch(e){}};
function rdSig(){const y=S.systems||{},L=y.txLong||{},X=y.soxLong||{},H=y.txShort||{},f=FNOW(),cur=f.skip?'skip':f.boost?'boost':f.half?'half':'full',p=S.tx.close,a=S.tx.atr,C=CPT(),c=calc(),o={},ps=s=>[s.pos?.entryDate||'',s.pending?.action||''];
  o.secPlan=[CAPS.TW+(SMOFF?'x':''),[cur,split(C,p,szL(levT(p,a),{half:.5,boost:1.5}[cur]||1)).q,shortQ(C,p,a),retailQ(),+on8()].join(),'口數或狀況變了'];
  o.secMk=['',[ps(L),ps(X),ps(H),S.postShort?.status||''].join(),'規則的部位有變'];
  const t=evOld()?'':evItems().map(x=>x.title).sort().join();if(evAt())o.secEv=['',t,t&&'有新的消息要留意'];
  if(c)o.secPos=[JSON.stringify(MY),[Math.round(c.stop),+!!c.near,+!!c.zn].join(),`停損 ${f0(c.stop)}，狀態有變`];
  o.secSig=['',[S.foreign?.date,S.optForeign?.date,NX().usDate,RN()?.report].join(),`新資料：外資 ${md(S.foreign?.date)}、美股 ${md(NX().usDate)}`];
  const hp=S.health;if(hp?.y1)o.secHp=['',[hp.light,+(hp.y1[3]<-10),+!!(hp.err||hp.behind>=2),+on8(),TRK().level||''].join(),'健康檢查有變化'];
  const gp=GP();if(gp)o.secGap=['',[dayOff(gp)?'stop':'',gp.last?.dir?gp.last.d:'',+gapOn()].join(),gp.last?.dir?`${md(gp.last.d)} 的結果出來了`:'空手日的當沖單有變'];
  const nt=NT();if(nt)o.secNight=['',[dayOff(nt)?'stop':'',nt.last?.dir&&nt.last.exit!=null?nt.last.d:'',+nightOn()].join(),nt.last?.dir&&nt.last.exit!=null?`${md(nt.last.d)} 晚上的結果出來了`:'夜盤單有變'];
  if(parts()>1)o.secSp=['',[...(S.spread.thirds||[]).map(t=>thirdTxt(t)),(S.spread.trend?.legs||[]).map(g=>+g.on)].join(),'另外兩份或避險三腳有變'];
  if(CAPS.US>0)o.usToday=['',[ps(X),S.sleeves?.us?.action||''].join(),'美國帳戶有變'];
  const q=EPS&&fair();if(q)o.dFair=['',q.idx>q.hi?'貴':q.idx<q.lo?'便宜':'合理','台股估值換區間了'];
  o.secTrk=[CAPS.US>0,['txLong','txShort',...(CAPS.US>0?['soxLong']:[])].map(k=>y[k]?.track?.n||0).join(),'有新的平倉紀錄'];
  o.secBt=['',BT.asof,'回測更新了'];const g=document.querySelector('#secLog details');o.secLog=['',g.querySelector('summary').textContent.trim()+g.querySelectorAll('li').length,'有新的更新紀錄'];return o}
function badges(dt){if(!rdLive||!loaded)return;   // 等線上資料到了才比，不然會拿頁面內建的舊資料來比
  const v=verdict(),c=calc(),o=rdSig(),al={};if(v.lv==='go'||v.lv==='out')al[c?'secPos':'secSig']=v.todo?'要加大，步驟在這裡':'要動作，看最上面';const ev=evAct();if(ev?.need&&(ev.P.mine||ev.P.plan))al.secEv='要減倍數';if(usAct())al.usToday='美國帳戶要下單';if(spActs())al.secSp='另外兩份要下單';if(S.health?.light==='red')al.secHp='訊號可能失效，要檢查規則';
  if(dt.bad.length)al.dDates=`還沒更新：${dt.bad.join('、')}`;if(['txLong','txShort',...(CAPS.US>0?['soxLong']:[])].some(k=>{const l=(k==='txLong'?TRK():S.systems?.[k]?.track)?.level;return l&&l!=='ok'}))al.secTrk='燈號要檢查';if(['stop','fail'].includes(TRK().level))al.secHp='先暫停進場，檢查規則';
  rdAl=al;rdNew={};let w=0;for(const [k,[x,s,t]] of Object.entries(o)){const z=rdSeen[k];if(!z&&k!=='secLog'||z&&z[0]!==x||!t){if(!z||z[0]!==x||z[1]!==s){rdSeen[k]=[x,s];w=1}}else if(!z||z[1]!==s)rdNew[k]=[x,s,t]}
  if(w)rdSave();rdPaint()}
function rdPaint(){const on=(e,n)=>{if(!e)return;if(n){if(e.dataset.n!==n)e.dataset.n=n}else if(e.dataset.n)delete e.dataset.n};
  for(const [t,L] of Object.entries(NAVS)){let a='';for(const [id] of L){if($(id).hidden)continue;const n=rdAl[id]?'!':rdNew[id]?'1':'';if(n==='!'||n&&!a)a=n;on($(id).querySelector('h2 .ic,summary .ic'),n);
      document.querySelectorAll(`[data-j="${id}"]`).forEach(b=>{on(b.querySelector('.ic'),n);const w=rdAl[id]||rdNew[id]?.[2]||'';if(b.title!==w)b.title=w})}
    on($('t-'+t),a==='1'&&t===JT?'':a);$('t-'+t).title=a==='!'?'有事要處理':a?'有新東西':''}jEdge()}
setInterval(()=>{if(document.hidden)return;let w=0;for(const k of Object.keys(rdNew)){const r=$(k).getBoundingClientRect(),vis=Math.min(r.bottom,innerHeight)-Math.max(r.top,0);   // 露出一半（太長的話佔畫面三分之一）就算在看
    if(!r.height||vis<Math.min(r.height*.5,innerHeight*.33)){rdT[k]=0;continue}rdT[k]=(rdT[k]||0)+500;if(rdT[k]>=1000){rdSeen[k]=rdNew[k].slice(0,2);delete rdNew[k];rdT[k]=0;w=1}}if(w){rdSave();rdPaint()}},500);
const rdGo=()=>{if(!rdLive){rdLive=true;if(!editing)render()}};setTimeout(rdGo,9000);
/*__SKY__*/
const dark=()=>{const r=document.documentElement,u=r.dataset.ui||r.dataset.theme;return u?u==='dark':matchMedia('(prefers-color-scheme:dark)').matches};
function look(u,save){const go=()=>{const r=document.documentElement;if(u==='auto')delete r.dataset.ui;else r.dataset.ui=u;document.querySelectorAll('[data-th]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.th===u));$('thBtn').setAttribute('aria-label',dark()?'換成淺色':'換成深色')};
  if(save){try{localStorage.setItem('swingUi',u)}catch(e){}}if(save&&document.startViewTransition&&!calmMotion())document.startViewTransition(go);else go()}
document.addEventListener('click',e=>{const b=e.target.closest?.('[data-th]');if(b)look(b.dataset.th,1)});$('thBtn').addEventListener('click',()=>look(dark()?'light':'dark',1));
look(document.documentElement.dataset.ui||'auto');

const TAB={today:'today',rules:'rules',results:'results',long:'rules',short:'rules'};
function route(){const t=TAB[location.hash.slice(1)]||'today';document.body.dataset.tab=t;for(const k of ['today','rules','results']){$('p-'+k).hidden=k!==t;k===t?$('t-'+k).setAttribute('aria-current','page'):$('t-'+k).removeAttribute('aria-current')}jumps(t);if(t==='results')draw()}
addEventListener('hashchange',()=>{route();scrollTo(0,0)});
$('fig').addEventListener('pointermove',hover);$('fig').addEventListener('pointerdown',hover);$('fig').addEventListener('pointerleave',unhover);
$('scLin').addEventListener('click',()=>scale(false));$('scLog').addEventListener('click',()=>scale(true));scale(false);
const ro=new ResizeObserver(()=>draw());ro.observe($('chart'));
showCaps();results();route();render();
setInterval(()=>{if(!editing&&!document.querySelector('#capTW:focus,#capUS:focus'))render()},6e4*5);

(async()=>{const use=n=>Promise.resolve(window.claude?.use?.(n)).catch(()=>null);
  const [db,user]=await Promise.all([use('db'),use('user')]);
  const own=user?await user.isOwner().catch(()=>false):false;if(own){$('refresh').hidden=false;OWN=true}
  if(!db){loaded=true;rdLive=true;render();return}
  db.doc('live/signals').onSnapshot(s=>{if(!s.exists)return;const d=s.data()?.data,nw=!rdLive;rdLive=true;if(!(d?.updated>=S.updated)&&nw&&!editing)render();if(d?.systems&&d.tx&&d.updated>=S.updated){S=d;SYNC=s.data().syncedAt||SYNC;if(!editing)render();if($('refresh').dataset.w){$('refresh').dataset.w='';$('refresh').disabled=false;$('refresh').textContent='已更新'}}},()=>{});
  db.doc('live/eps').onSnapshot(s=>{if(s.exists&&s.data()?.eps){EPS=s.data();fairShow()}},()=>{});
  db.doc('live/events').onSnapshot(s=>{if(s.exists&&s.data()?.checkedAt){EV=s.data();if(!editing)render()}},()=>{});
  const id=user?await user.id().catch(()=>null):null;if(!id){loaded=true;render();return}
  const P=db.doc('data/users/'+id+'/prefs');let tm=null,busy=false,ok=false;
  const flush=async()=>{if(busy){tm=setTimeout(flush,400);return}busy=true;try{await P.set({caps:{TW:CAPS.TW,US:CAPS.US},myPos:MY,noSmall:SMOFF})}catch(e){}busy=false;tm=null};
  P.onSnapshot(s=>{if(s.metadata?.fromCache&&!s.exists)return;if(!ok){ok=true;save=()=>{clearTimeout(tm);tm=setTimeout(flush,600)}}
    loaded=true;if(s.exists&&!tm&&!busy&&!editing){take(s.data());try{localStorage.setItem('swing2',JSON.stringify({caps:CAPS,myPos:MY,noSmall:SMOFF}))}catch(e){}showCaps()}if(!editing)render()},()=>{loaded=true;render()});
})();
function autoSync(dt){   // 打開頁面時資料舊了（有新資料該出來了）就自動同步一次；每 30 分鐘最多一次
  if(!OWN||!dt.bad.some(k=>['台指收盤','外資期貨 z','費半收盤','標普 500、費半離 200 日線','VIX'].includes(k))||$('refresh').dataset.w)return;
  let t=0;try{t=+localStorage.getItem('swingAuto')||0}catch(e){}if(Date.now()-t<18e5)return;try{localStorage.setItem('swingAuto',String(Date.now()))}catch(e){}sync()}
$('refresh').addEventListener('click',()=>sync());
async function sync(){const b=$('refresh');b.disabled=true;b.textContent='更新中，約 2 分鐘';b.dataset.w='1';
  try{const m=await window.claude?.use?.('mcp');if(!m)throw 0;const s=await m.server('Claude Code Remote');await s.fire_trigger({trigger_id:TRIG})}catch(e){b.dataset.w='';b.disabled=false;b.textContent='更新失敗，再試一次';return}
  setTimeout(()=>{if(b.dataset.w){b.dataset.w='';b.disabled=false;b.textContent='更新資料'}},24e4)}
}
