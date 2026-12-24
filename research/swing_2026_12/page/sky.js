/* ---------- 窗景的天空：照台北現在的太陽、月亮算（build.py 把 sky.js 插進 app.js）----------
   只管畫面，不影響規則。深色、淺色主題各一套顏色，同一個時間；規則的狀態（藍／綠／黃／紅）留在山和天空的底色。
   太陽、月亮位置用低精度天文公式（誤差約 1 度、出沒時間差幾分鐘）。天氣沒有資料，所以不畫天氣；雪、花瓣這些只看日期。 */
const {sin:wS,cos:wC,asin:wA,acos:wK,atan2:wT2,PI:wP}=Math,wR=wP/180,wLat=25.03*wR,wLon=-121.56*wR,wE=23.4397*wR,wCl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),wSm=(x,a,b)=>{const t=wCl((x-a)/(b-a));return t*t*(3-2*t)},wL=(a,b,t)=>a+(b-a)*t;
const wEq=(l,b)=>[wT2(wS(l)*wC(wE)-Math.tan(b)*wS(wE),wC(l)),wA(wS(b)*wC(wE)+wC(b)*wS(wE)*wS(l))];
function wBody(t,moon){const d=t/864e5-10957.5,m=(357.5291+.98560028*d)*wR,sl=m+(1.9148*wS(m)+.02*wS(2*m)+.0003*wS(3*m)+102.9372+180)*wR,sun=wEq(sl,0);let q=sun,k=1,ph=0,L=0;
  if(moon){const l0=(218.316+13.176396*d)*wR,mm=(134.963+13.064993*d)*wR,f=(93.272+13.22935*d)*wR,D=l0-(280.466+.98564736*d)*wR;L=l0+(6.289*wS(mm)-1.274*wS(mm-2*D)+.658*wS(2*D)-.186*wS(m))*wR;q=wEq(L,5.128*wR*wS(f));ph=(((L-sl)/(2*wP))%1+1)%1;k=(1-wC(ph*2*wP))/2}
  const H=(((280.16+360.9856235*d)*wR-wLon-q[0]+wP)%(2*wP)+2*wP)%(2*wP)-wP,h0=wK(wCl((wS(-.83*wR)-wS(wLat)*wS(q[1]))/(wC(wLat)*wC(q[1])),-1,1));
  return{alt:wA(wS(wLat)*wS(q[1])+wC(wLat)*wC(q[1])*wC(H))/wR-(moon?.95:0),p:.5+H/(2*h0),top:90-Math.abs(wLat-q[1])/wR,k,ph,am:H<0}}
const wTp=t=>new Date(t+288e5),wHm=t=>{const d=wTp(t);return pad(d.getUTCHours())+':'+pad(d.getUTCMinutes())},wDay0=t=>Math.floor((t+288e5)/864e5)*864e5-288e5,wMd=t=>{const d=wTp(t);return pad(d.getUTCMonth()+1)+'-'+pad(d.getUTCDate())};
function wRise(t0,moon,n=24){const r=[];let a=wBody(t0,moon).alt+(moon?0:.83);for(let i=1;i<=n*6;i++){const t=t0+i*6e5,b=wBody(t,moon).alt+(moon?0:.83);if(a<0!==b<0)r.push([b>0?'up':'dn',t-6e5*b/(b-a)]);a=b}return r}   // 出沒時間，最多 n 小時
const wLun=t=>{try{const p=new Intl.DateTimeFormat('en-u-ca-chinese',{month:'numeric',day:'numeric',timeZone:'Asia/Taipei'}).formatToParts(new Date(t));return['month','day'].map(k=>parseInt(p.find(x=>x.type===k)?.value,10)).join('-')}catch(e){return''}};
/* 顏色：OKLab 內插才不會變灰。每列＝太陽高度, 天頂, 中間, 地平線, 遠山, 中山, 近山（L 淺色主題、D 深色主題；早上和傍晚不同） */
const wRgb=h=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)),wLin=v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4,wGam=v=>v<=.0031308?v*12.92:1.055*v**(1/2.4)-.055;
const wLab=h=>{const [r,g,b]=wRgb(h).map(v=>wLin(v/255)),l=Math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b),m=Math.cbrt(.2119034982*r+.6806995451*g+.1073969566*b),s=Math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b);return[.2104542553*l+.793617785*m-.0040720468*s,1.9779984951*l-2.428592205*m+.4505937099*s,.0259040371*l+.7827717662*m-.808675766*s]};
const wOut=([L,a,b])=>{const l=(L+.3963377774*a+.2158037573*b)**3,m=(L-.1055613458*a-.0638541728*b)**3,s=(L-.0894841775*a-1.291485548*b)**3;return[4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.707614701*s].map(v=>Math.round(255*wCl(wGam(Math.max(0,v)))))};
const wMix=(a,b,t)=>a.map((v,i)=>wL(v,b[i],t)),wTab=s=>s.trim().split('\n').map(r=>{const [h,...c]=r.trim().split(' ');return[+h,c.map(wLab)]});
const wAm={L:wTab(`-20 0e1646 1d2c70 3d52a6 2c3d86 1f2c69 151f50
-10 18235c 3c3f88 9d7bb0 3f4a92 2b3677 1c265b
-4 2c4390 6664ae ffb09e 5f6db4 4557a0 303f82
-2 35509d 6e6bb2 ffbaa2 6777bb 4d5fa8 364689
-.7 749bdf b9b3e3 ffcfae a8b4e6 8196da 5f77c6
1 7ea4e6 c5bfe9 ffd6b0 b4c0ee 8ea3e4 6a83d4
9 6fb8f5 bfdcf8 ffedcf bfd4f9 93b4f6 6a92ea
26 5cbcff a6dcff e8f6ff c3dcff 93bbff 6496fb
50 4bb4ff 98d6ff e2f4ff bcd8ff 8ab5ff 5b90fb`),
D:wTab(`-20 070b26 131b4b 2c3d8a 263373 192356 10173e
-10 0d1440 2a2b69 79579b 2f3a7c 202a61 151c47
-4 1a2a66 49427f df8a72 3f4a8c 2b366d 1b2450
1 214786 505b88 eeb083 53639d 3a4b84 253461
9 1a5799 37668f e8c795 4c74a8 3a5f92 25426d
26 12549b 2467a3 86c8ee 4279b1 33699f 214b78
50 0e4f96 2064a2 80c5ee 3f77b0 306699 1e4874`)};
const wPm={L:wTab(`-20 0e1646 1d2c70 3d52a6 2c3d86 1f2c69 151f50
-10 161d55 3d357a a2609a 3c4088 2a306e 1b2253
-4 33377f 7a4a8b ff8a66 625aa4 47468c 303069
-2 3b4190 82518f ff9266 6c64ad 504f97 373873
-.7 868ace dd9db6 ffac6a a49bd6 7a7ec8 5359ab
1 8b8ed6 e3a6bd ffb26a aba2da 8185ce 5b62b3
9 74aaea cdcceb ffdba4 bac5ef 90a5e7 6682d8
26 5cbcff a6dcff e8f6ff c3dcff 93bbff 6496fb
50 4bb4ff 98d6ff e2f4ff bcd8ff 8ab5ff 5b90fb`),
D:wTab(`-20 070b26 131b4b 2c3d8a 263373 192356 10173e
-10 0c113a 2c2765 804a82 2f3170 1f2358 131940
-4 191f54 56366f e0675a 453d80 2f2b63 1c1c46
1 283878 744a7b f7935c 5e5493 423d77 2a2957
9 245094 565e8b f3b87e 5a6fa3 40568b 293a66
26 12549b 2467a3 86c8ee 4279b1 33699f 214b78
50 0e4f96 2064a2 80c5ee 3f77b0 306699 1e4874`)};
const wSt={go:{L:wTab(`0 05291f 0d523d 2b9a70 1f7d5b 12604a 0b4434
1 4fdc98 9cecb9 eaffdb b9efb4 7fdb86 3cba6c`),D:wTab(`0 03201b 0a4b39 12805a 12694b 0b4836 062e24
1 095a3f 136c4b 74cc93 278557 1c704c 114f35`),g:wLab('ffe9a8'),ink:'#032c19'},
near:{L:wTab(`0 2e1a3d 6b3834 c9752f 8c4a2a 643324 43231f
1 ffc14d ffdb90 fff4d3 ffdf9f ffc26a f79f3e`),D:wTab(`0 1f1133 5a2f2b a0521c 713721 4b2520 2c171b
1 773e0e 8f500f ecb867 a8651e 8a4f1a 5f3513`),g:wLab('ff9d5c'),ink:'#3a1d00'},
out:{L:wTab(`0 2f0c22 6b2033 cc5352 923444 6a2030 471526
1 ff8877 ffb7a8 ffe6da ffc0b0 ff9686 ef635a`),D:wTab(`0 210819 641a2c a92f3c 752133 4d1627 2d0d1a
1 831c2b a4333f f0a08c b84c4d 92303d 661d2b`),g:wLab('ffb08a'),ink:'#46070e'}};
const wAt=(T,h)=>{let i=0;while(i<T.length-2&&h>T[i+1][0])i++;const [a,A]=T[i],[b,B]=T[i+1],t=wCl((h-a)/(b-a));return A.map((c,k)=>wMix(c,B[k],t))};
const wY=c=>{const [r,g,b]=c.map(v=>wLin(v/255));return .2126*r+.7152*g+.0722*b},wCt=(a,b)=>{const x=wY(a),y=wY(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)},wCss=(c,a)=>a==null?`rgb(${c.join()})`:`rgba(${c.join()},${+a.toFixed(3)})`;
function wPal(lv,sun){const h=sun.alt,o={};for(const k of ['L','D']){let c;if(!wSt[lv])c=wAt((sun.am?wAm:wPm)[k],h);else{const q=wSt[lv];c=wAt(q[k],k==='L'?wSm(h,-5,4):wSm(h,-7,8));c[2]=wMix(c[2],q.g,.4*wSm(h,-9,0)*(1-wSm(h,2,14)))}o[k]=c.map(wOut)}return o}
const wInk=(lv,c)=>{const dk=wRgb((wSt[lv]?.ink||'#07233f').slice(1)),w=[255,255,255];return Math.min(wCt(dk,c[0]),wCt(dk,c[1]))>=Math.min(wCt(w,c[0]),wCt(w,c[1]))?(wSt[lv]?.ink||'#07233f'):'#fff'};
/* 現在是哪一段。順序：凌晨、黎明、早上、中午、下午、黃昏、傍晚、晚上、深夜 */
function wPh(t,s){const m=wTp(t),q=m.getUTCHours()*60+m.getUTCMinutes();if(s.alt<-12||!s.am&&s.alt<-7)return q<360?'凌晨':q<1320?'晚上':'深夜';if(s.am&&s.alt<-.83)return'黎明';if(!s.am&&s.alt<-.83)return'傍晚';if(!s.am&&s.alt<9)return'黃昏';return q<660?'早上':q<780?'中午':'下午'}
/* 畫面上的東西 */
const wEl=(c,h='')=>{const e=document.createElement('div');e.className=c;e.innerHTML=h;return e};
let wSeed=7;const wRn=()=>(wSeed=(wSeed*16807)%2147483647)/2147483647;
const wSC=$('sc'),wHill=$('wHill'),wM1=wHill.querySelector('.m1'),wTopY=[];{const n=wM1.getTotalLength();for(let i=0;i<=400;i++){const p=wM1.getPointAtLength(n*i/400);if(p.y<500)wTopY.push([p.x,p.y])}}
const wHillY=u=>{let b=wTopY[0];for(const p of wTopY)if(Math.abs(p[0]-u)<Math.abs(b[0]-u))b=p;return b[1]};
$('wStA').innerHTML=Array.from({length:46},()=>`<circle cx="${(wRn()*1200).toFixed(0)}" cy="${(wRn()**1.3*330).toFixed(0)}" r="${(1+wRn()*1.5).toFixed(1)}" opacity="${(.45+wRn()*.5).toFixed(2)}"/>`).join('');
$('wStB').innerHTML=Array.from({length:18},()=>`<circle cx="${(wRn()*1200).toFixed(0)}" cy="${(wRn()*300).toFixed(0)}" r="${(2+wRn()*1.6).toFixed(1)}"/>`).join('');
let WX={t:null,W:0,H:0,ph:'',vis:true,fx:'',play:0,sun:null,moon:null};
function wMoonD(ph,k){const r=42,a=(1-2*k)*r,up=ph<.5;return`M100 ${100-r}A${r} ${r} 0 0 ${up?1:0} 100 ${100+r}A${Math.abs(a).toFixed(1)} ${r} 0 0 ${up===(a>0)?0:1} 100 ${100-r}Z`}
function wxSize(){const r=wSC.getBoundingClientRect();WX.W=r.width;WX.H=r.height}
function wxDraw(){const t=WX.t??Date.now(),hero=$('hero'),lv=hero.dataset.lv,s=WX.sun=wBody(t),m=WX.moon=wBody(t,1),P=wPal(lv,s),st=wSC.style,{W,H}=WX;if(!W)return;
  const two=(k,f)=>st.setProperty(k,`light-dark(${f(P.L,0)},${f(P.D,1)})`);['--s1','--s2','--s3','--m1','--m2','--m3'].forEach((k,i)=>two(k,c=>wCss(c[i])));
  const ink=wInk(lv,P.L),hs=hero.style;hs.setProperty('--sk',`light-dark(${ink},#fff)`);{const q=ink==='#fff'?[255,255,255]:wRgb(ink.slice(1)),c=Math.min(wCt(q,P.L[0]),wCt(q,P.L[1])),k=wCl((5-c)/2.4,0,.75),o=ink==='#fff'?0:255;   // 日出、日落前後幾分鐘，淺色主題的天空剛好不深不淺：字的外暈加深（或加亮）才看得清楚
    hs.setProperty('--sh',`light-dark(${wCss(P.L[1].map(v=>Math.round(wL(v,o,k))),.75+.2*k)},${wCss(P.D[1],.75)})`)}document.documentElement.classList.toggle('skdark',ink==='#fff');
  const n=wSm(-s.alt,2,12),day=wSm(s.alt,-6,12),low=wSm(s.alt,-9,-1)*(1-wSm(s.alt,5,22)),cw=wOut(wMix(wLab('ffffff'),wLab(s.am?'ffdcc8':'ffc3a2'),low));
  st.setProperty('--cl',`light-dark(${wCss(cw,wL(.1,.86,day))},${wCss(cw,wL(.07,.46,day))})`);st.setProperty('--st',n.toFixed(3));st.setProperty('--fog',(s.am?wSm(s.alt,-7,1)*(1-wSm(s.alt,8,20))*.5:0).toFixed(3));
  const wide=W>=800,k=Math.max(W/1200,H/560),off=wide?52:0,r=wide?36:22,yOf=x=>H-(560-wHillY((x-W/2)/k+600))*k+off,yA=wide?64:80;
  const put=(id,b,x0,x1,big)=>{const e=$(id),x=W*wL(x0,x1,wCl(b.p,-.06,1.06)),yb=yOf(x),a=b.alt/Math.max(20,b.top),y=b.alt>=0?yb-(yb-yA)*wCl(a)**.72:yb-b.alt*r*.42,z=r*big/42*200;b.x=x;b.y=y;b.on=b.alt>-5;e.style.cssText=`width:${z.toFixed(1)}px;height:${z.toFixed(1)}px;translate:${(x-z/2).toFixed(1)}px ${(y-z/2).toFixed(1)}px;visibility:${b.on?'visible':'hidden'}${id==='wMoon'?`;rotate:${((b.p-.5)*64).toFixed(1)}deg`:''}`};
  put('wSun',s,wide?.47:.6,wide?.95:.9,1+.14*low);put('wMoon',m,wide?.47:.6,wide?.95:.9,WX.mid?1.18:1);
  const near=Math.hypot(s.x-m.x,s.y-m.y)<r*3.2;$('wMoon').style.opacity=wL(near?0:.34,1,n).toFixed(2);
  st.setProperty('--su',`light-dark(${wCss(wOut(wMix(wLab('fff3b8'),wLab(s.am?'ffc98a':'ff9b5e'),low)))},${wCss(wOut(wMix(wLab('ffe79a'),wLab(s.am?'ffbd7c':'ff8d55'),low)))})`);
  st.setProperty('--gl',`radial-gradient(circle ${Math.round((wide?300:190)*(1+low*.7))}px at ${s.x.toFixed(0)}px ${s.y.toFixed(0)}px,${wCss(s.am?[255,214,160]:[255,150,92],.62*low*(wSt[lv]?.55:1))},transparent),radial-gradient(circle ${wide?230:150}px at ${m.x.toFixed(0)}px ${m.y.toFixed(0)}px,${wCss([190,205,255],m.on?.26*n*m.k:0)},transparent)`);
  const key=m.ph.toFixed(3);if(WX.mk!==key){WX.mk=key;$('wMoonP').setAttribute('d',wMoonD(m.ph,m.k))}
  const mn=wTp(t).getUTCHours()*60+wTp(t).getUTCMinutes();st.setProperty('--mw',(wSm(-s.alt,14,20)*(m.on?1-.75*m.k:1)).toFixed(3));st.setProperty('--ry',(.9*wSm(s.alt,24,40)).toFixed(3));st.setProperty('--wn',(s.alt<-1&&!(mn>=60&&mn<330)?1:0));
  const ph=wPh(t,s);if(ph!==WX.ph){WX.ph=ph;wSC.dataset.ph=ph}wxFx(t,s)}
/* 只看日期的小景：聖誕週的雪、春天的花瓣、秋天的落葉、初夏的螢火蟲、元宵的天燈 */
function wxFx(t,s){const d=wMd(t),lu=WX.ld===d?WX.lu:(WX.ld=d,WX.lu=wLun(t)),dk=s.alt<-6,i=(a,b)=>d>=a&&d<=b;WX.mid=lu==='8-15';wSC.classList.toggle('xm',i('12-18','12-26'));
  const f=i('12-18','12-26')?'snow':lu==='1-15'&&dk?'lamp':i('02-01','03-31')&&!dk?'petal':i('10-20','11-30')&&!dk?'leaf':i('04-01','06-20')&&dk?'fly':'';if(f===WX.fx)return;WX.fx=f;const n={snow:20,lamp:7,petal:10,leaf:8,fly:12}[f]||0;$('wFx').className='wfx '+f;
  $('wFx').innerHTML=Array.from({length:n},(_,j)=>{const z=.5+wRn()*.8;return`<i style="left:${(wRn()*104-2).toFixed(1)}%;--z:${z.toFixed(2)};--d:${(({snow:13,lamp:34,petal:12,leaf:11,fly:9}[f])*(.75+wRn()*.7)/(f==='snow'?z:1)).toFixed(1)}s;--w:${(-wRn()*34).toFixed(1)}s;--dx:${(wRn()*70-20).toFixed(0)}px;--y:${(20+wRn()*60).toFixed(0)}%"></i>`}).join('')}
/* 偶爾經過的：流星、鳥、飛機、煙火、雪橇（平安夜） */
const wBird='<svg viewBox="0 0 60 30">'+[[8,16,1],[24,8,.9],[26,22,.8],[44,13,.7]].map(([x,y,z],i)=>`<g transform="translate(${x} ${y}) scale(${z})"><path class="fl" style="animation-delay:-${i*.17}s" d="M-7-3Q-3-6 0 0 3-6 7-3" fill="none" stroke="currentColor" stroke-width="1.700" stroke-linecap="round"/></g>`).join('')+'</svg>';
const wSled='<svg viewBox="0 0 150 46"><g fill="none" stroke="currentColor" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"><path d="M8 38h34c6 0 9-3 9-7M14 38v-6M36 38v-6"/><path d="M50 24C66 22 78 22 92 25M50 24 62 27M110 22l12 1"/></g><g fill="currentColor"><path d="M9 32c-3-8-2-13 1-16 3 6 8 8 14 8 8 0 14-3 18-10 3 3 3 12-3 18Z"/><path d="M22 23c-3-6-1-12 5-13 5 1 7 7 4 13Z"/><circle cx="27" cy="8" r="4"/><path d="M23 6l-1-6 4 3 4-3 1 5Z"/>'+[84,116].map(x=>`<path d="M${x} 21c5-2 11-2 15 0l4-6 5-1-1 4-4 3-1 5-2 8h-2l1-8h-9l-4 7h-2l3-8Z"/><path d="M${x+20} 13l-1-6m1 3 4-4m-4 4-4-3" fill="none" stroke="currentColor" stroke-width="1.400" stroke-linecap="round"/>`).join('')+'</g></svg>';
function wFly(c,h,x0,y0,x1,y1,ms,rm){const e=wEl('wgo '+c,h);wSC.insertBefore(e,wHill);const a=e.animate([{transform:`translate(${x0}px,${y0}px)`},{transform:`translate(${(x0+x1)/2}px,${Math.min(y0,y1)+(rm||0)}px)`},{transform:`translate(${x1}px,${y1}px)`}],{duration:ms,easing:'linear'});a.onfinish=()=>e.remove();return e}
function wMeteor(){const {W,H}=WX,x=W*(.45+Math.random()*.5),y=20+Math.random()*H*.18,e=wEl('wmt');e.style.cssText=`left:${x}px;top:${y}px`;wSC.insertBefore(e,wHill);e.animate([{transform:'rotate(152deg) translateX(0) scaleX(.2)',opacity:0},{opacity:1,offset:.25},{transform:'rotate(152deg) translateX(150px) scaleX(1)',opacity:0}],{duration:950,easing:'ease-out'}).onfinish=()=>e.remove()}
function wBoom(){const {W,H}=WX,x=W*(.42+Math.random()*.52),y=36+Math.random()*H*.3,c=['#ffd76a','#ff8a7a','#8fe3ff','#b7ffb0','#f3b0ff'][rnd(5)],e=wEl('wbm',Array.from({length:18},()=>'<i></i>').join(''));e.style.cssText=`left:${x}px;top:${y}px;color:${c}`;wSC.insertBefore(e,wHill);
  [...e.children].forEach((p,i)=>{const a=i*20*wR,q=(i%2?34:52)*(W>=800?1.4:1);p.animate([{transform:'translate(0,0) scale(1.3)',opacity:1},{transform:`translate(${wC(a)*q}px,${wS(a)*q}px)`,opacity:1,offset:.55},{transform:`translate(${wC(a)*q*1.12}px,${wS(a)*q*1.12+16}px) scale(.3)`,opacity:0}],{duration:1500,easing:'cubic-bezier(.1,.7,.3,1)',fill:'forwards'})});setTimeout(()=>e.remove(),1600)}
const wTm={};
function wxTick(){   // 每秒看一次要不要放一個
  if(document.hidden||!WX.vis||calmMotion()||!WX.sun||WX.play)return;const t=WX.t??Date.now(),{W,H}=WX,s=WX.sun,d=wMd(t),h=wTp(t).getUTCHours(),T=Date.now(),due=(k,a,b)=>{if(wTm[k]==null){wTm[k]=T+(1.5+Math.random()*a*.5)*1e3;return false}if(T<wTm[k])return false;wTm[k]=T+(a+Math.random()*(b-a))*1e3;return true};
  const sh=d>='08-11'&&d<='08-13'||d>='12-13'&&d<='12-15'||d>='01-03'&&d<='01-04';   // 英仙座、雙子座、象限儀流星雨
  if(s.alt<-10&&due('mt',sh?3:22,sh?9:60)){wMeteor();if(!WX.said&&Math.random()<.4){WX.said=1;setTimeout(()=>note('star|剛剛有流星！我許了一個願，跟魚乾有關。'),700)}}
  if(s.alt>-3&&s.alt<(s.am?22:14)&&due('bd',30,70)){const y=34+Math.random()*H*.16,r=s.am;wFly('wbd',wBird,r?-60:W+10,y+20,r?W+10:-60,y,W>=800?30000:19000)}
  if(s.alt<-6&&due('pl',50,120)){const y=24+Math.random()*40;wFly('wpl','',-10,y+26,W+10,y,42000)}
  if((d==='12-24'&&h>=17||d==='12-25'&&h<5)&&due('sl',34,70))wFly('wsl',wSled,W*.3,Math.min(H*.6,210),W+30,30,W>=800?17000:13000,8);
  if((d==='12-31'&&h>=23||d==='01-01'&&h<1||WX.lu==='12-30'&&h>=19||WX.lu==='1-1'&&h<1||d==='10-10'&&h>=19&&h<21)&&due('bm',.8,2.6))wBoom()}
setInterval(wxTick,1000);setInterval(()=>{if(!document.hidden&&WX.t==null)wxDraw()},30000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)wxDraw()});
new ResizeObserver(()=>{wxSize();wxDraw()}).observe(wSC);new MutationObserver(wxDraw).observe($('hero'),{attributes:true,attributeFilter:['data-lv']});
new IntersectionObserver(e=>{WX.vis=e[e.length-1].isIntersecting;wSC.classList.toggle('off',!WX.vis)}).observe(wSC);wxSize();wxDraw();
/* 看別的時間：點太陽或月亮，或「玩」→「看天空」 */
const WTAG=$('wTag'),wTagOn=()=>{const on=WX.t!=null;WTAG.hidden=!on;if(on)WTAG.textContent=`${wHm(WX.t)} ${WX.ph}`};
function wxSet(t){WX.t=t;wxDraw();wTagOn()}
function wxNow(){cancelAnimationFrame(WX.raf);WX.play=0;if(WX.t!=null)wxSet(null)}
function wxPlay(){cancelAnimationFrame(WX.raf);WX.play=1;const t0=Date.now(),p0=performance.now();let last=0;const f=n=>{const q=(n-p0)/14000;if(q>=1){WX.play=0;wxSet(null);if(CT.view==='sky')say('happy|一天過完了，回到現在。',wBtn(),{hold:true});return}if(n-last>30){last=n;wxSet(t0+q*864e5)}WX.raf=requestAnimationFrame(f)};WX.raf=requestAnimationFrame(f);say('star|一天只要十四秒，看好喔。',[['停在這裡',()=>{cancelAnimationFrame(WX.raf);WX.play=0;say(`calm|停在 ${wHm(WX.t??Date.now())}，${WX.ph}。`,wBtn(),{hold:true})}],['回到現在',()=>{wxNow();skySay()},'off']],{hold:true})}
const wName=p=>p<.03||p>.97?'新月':p<.22?'眉月':p<.28?'上弦月':p<.47?'快滿的月亮':p<=.53?'滿月':p<.72?'剛過滿月的月亮':p<.78?'下弦月':'殘月';
function wSay(){const t=Date.now(),d0=wDay0(t),s=wRise(d0),m=WX.moon,up=s.find(x=>x[0]==='up'),dn=s.find(x=>x[0]==='dn'),nx=wRise(t,1,26)[0],nm=wName(m.ph),w=nx&&(wDay0(nx[1])>d0?'明天 ':'今天 ')+wHm(nx[1]);
  return `台北現在 ${wHm(t)}，${wPh(t,wBody(t))}。今天 ${wHm(up[1])} 日出、${wHm(dn[1])} 日落。`+(wBody(t,1).alt>0?`${nm}在天上，${w} 左右下去。`:m.k<.02?'今晚是新月，看不到月亮，星星比較多。':`${nm}${w} 左右才出來。`)}
const wMO={凌晨:'yawn',黎明:'think',早上:'happy',中午:'eat',下午:'calm',黃昏:'love',傍晚:'calm',晚上:'star',深夜:'yawn'};
const wBtn=()=>[...(calmMotion()?[]:[['播放一天',wxPlay]]),['看別的時間',wxMenu],...(WX.t!=null?[['回到現在',()=>{wxNow();skySay()}]]:[]),OUT];
function skySay(){CT.view='sky';CT.mode='';say(`${wMO[wPh(Date.now(),wBody(Date.now()))]}|${wSay()}`,wBtn(),{hold:true})}
const wLINE={凌晨:'sleep|凌晨三點。星星最多，窗戶的燈也關了。',黎明:'yawn|太陽快出來了，東邊先變粉紅色。',早上:'happy|早上，草地上還有一點霧。',中午:'eat|正中午，太陽在最高的地方。該吃飯了。',下午:'calm|下午三點，影子開始變長。',黃昏:'love|黃昏最漂亮，只有二十幾分鐘。',傍晚:'calm|太陽下山了，第一顆星星出來了。',深夜:'yawn|晚上十一點，單子掛好就睡吧。'};
function wxMenu(){CT.view='sky';cancelAnimationFrame(WX.raf);WX.play=0;const d0=wDay0(Date.now()),s=wRise(d0),u=s.find(x=>x[0]==='up')[1],n=s.find(x=>x[0]==='dn')[1],T={凌晨:d0+108e5,黎明:u-9e5,早上:u+48e5,中午:d0+432e5,下午:d0+54e6,黃昏:n-9e5,傍晚:n+12e5,深夜:d0+828e5};
  say('ask|想看幾點的天空？',[...Object.keys(T).map(k=>[k,()=>{wxSet(T[k]);say(wLINE[k],wBtn(),{hold:true})}]),['回到現在',()=>{wxNow();skySay()},'off']],{hold:true})}
$('hero').addEventListener('click',e=>{if(e.target.closest('button,a,input,form,li,.kbub'))return;const r=wSC.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,R=WX.W>=800?52:36;if([WX.sun,WX.moon].some(b=>b?.on&&Math.hypot(b.x-x,b.y-y)<R)){if($('cat').classList.contains('peek'))peek(false);skySay()}});
