/* ---------- 小季的身體：向量骨架（build.py 把 cat_rig.js 插進 app.js）----------
   以前是一塊一塊的圖各自轉（像皮影戲）。現在每個圖形的控制點每一格都重新算位置，再畫到 canvas：
   全身共用同一條脊椎、同一陣風、同一套慣性。只管怎麼動；圖在 cat_art.js，姿勢和動作在 cat_move.js。
   座標沿用原本的 0 0 400 420；頭的圖先放大 1.09×.97（原本就這樣），之後才轉頭。 */
const KR=(()=>{
const {sin,cos,sqrt,abs,min,max,hypot,atan2,acos,PI,floor,ceil,exp}=Math,D=PI/180,NS='http://www.w3.org/2000/svg';
const cl=(x,a=0,b=1)=>x<a?a:x>b?b:x,sm=(x,a,b)=>{const t=cl((x-a)/(b-a));return t*t*(3-2*t)},mix=(a,b,t)=>a+(b-a)*t;
/* ===== 1. SVG 字串 → 圖形清單 ===== */
const NUM=/[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi,ID=[1,0,0,1,0,0];
const mul=(a,b)=>[a[0]*b[0]+a[2]*b[1],a[1]*b[0]+a[3]*b[1],a[0]*b[2]+a[2]*b[3],a[1]*b[2]+a[3]*b[3],a[0]*b[4]+a[2]*b[5]+a[4],a[1]*b[4]+a[3]*b[5]+a[5]];
const tfm=s=>{let m=ID;for(const [,k,v] of (s||'').matchAll(/(\w+)\(([^)]*)\)/g)){const n=(v.match(NUM)||[]).map(Number);if(k==='translate')m=mul(m,[1,0,0,1,n[0],n[1]||0]);else if(k==='scale')m=mul(m,[n[0],0,0,n[1]??n[0],0,0]);else if(k==='matrix')m=mul(m,n);else if(k==='rotate'){const c=cos(n[0]*D),q=sin(n[0]*D);m=mul(m,[1,0,0,1,n[1]||0,n[2]||0]);m=mul(m,[c,q,-q,c,0,0]);m=mul(m,[1,0,0,1,-(n[1]||0),-(n[2]||0)])}}return m};
function arc(x1,y1,rx,ry,ph,fa,fs,x2,y2,C){rx=abs(rx);ry=abs(ry);if(!rx||!ry||x1===x2&&y1===y2)return C(x1,y1,x2,y2,x2,y2);
  const p=ph*D,c=cos(p),s=sin(p),dx=(x1-x2)/2,dy=(y1-y2)/2,x=c*dx+s*dy,y=c*dy-s*dx,l=x*x/(rx*rx)+y*y/(ry*ry);if(l>1){rx*=sqrt(l);ry*=sqrt(l)}
  const q=rx*rx*y*y+ry*ry*x*x,k=(!!fa===!!fs?-1:1)*sqrt(max(0,(rx*rx*ry*ry-q)/q)),u=k*rx*y/ry,v=-k*ry*x/rx,cx=c*u-s*v+(x1+x2)/2,cy=s*u+c*v+(y1+y2)/2;let a=atan2((y-v)/ry,(x-u)/rx),d=atan2((-y-v)/ry,(-x-u)/rx)-a;if(fs&&d<0)d+=2*PI;if(!fs&&d>0)d-=2*PI;
  const n=max(1,ceil(abs(d)/(PI/2)-1e-6)),e=d/n,t=4/3*Math.tan(e/4),P=(i,j)=>[cx+c*i*rx-s*j*ry,cy+s*i*rx+c*j*ry];for(let i=0;i<n;i++){const b=a+e,A=cos(a),B=sin(a),E=cos(b),F=sin(b);C(...P(A-t*B,B+t*A),...P(E+t*F,F-t*E),...P(E,F));a=b}}
const pathC={};
function path(d){if(pathC[d])return pathC[d];const c=[],p=[];let x=0,y=0,sx=0,sy=0,hx=0,hy=0,was='';
  const C=(a,b,e,f,g,h)=>{c.push(2);p.push(a,b,e,f,g,h);hx=e;hy=f;x=g;y=h},L=(a,b)=>{if(hypot(a-x,b-y)>20)C(x+(a-x)/3,y+(b-y)/3,x+(a-x)*2/3,y+(b-y)*2/3,a,b);else{c.push(1);p.push(a,b);x=a;y=b}};   // 長直線也拆成曲線，身體彎的時候才會跟著彎
  for(const [,k,v] of d.matchAll(/([a-zA-Z])([^a-zA-Z]*)/g)){const K=k.toUpperCase(),r=k!==K,n=(v.match(NUM)||[]).map(Number),w={M:2,L:2,H:1,V:1,C:6,S:4,Q:4,T:2,A:7}[K];
    if(K==='Z'){c.push(3);x=sx;y=sy;was='Z';continue}
    for(let i=0;i+w<=n.length;i+=w){const q=n.slice(i,i+w),X=r?x:0,Y=r?y:0;
      if(K==='M'){if(i)L(q[0]+X,q[1]+Y);else{x=sx=q[0]+X;y=sy=q[1]+Y;c.push(0);p.push(x,y)}}
      else if(K==='L')L(q[0]+X,q[1]+Y);else if(K==='H')L(q[0]+X,y);else if(K==='V')L(x,q[0]+Y);
      else if(K==='C')C(q[0]+X,q[1]+Y,q[2]+X,q[3]+Y,q[4]+X,q[5]+Y);
      else if(K==='S'){const a='CS'.includes(was)&&was?2*x-hx:x,b='CS'.includes(was)&&was?2*y-hy:y;C(a,b,q[0]+X,q[1]+Y,q[2]+X,q[3]+Y)}
      else if(K==='Q'||K==='T'){let a,b,e,f;if(K==='Q')[a,b,e,f]=[q[0]+X,q[1]+Y,q[2]+X,q[3]+Y];else{a='QT'.includes(was)&&was?2*x-path.qx:x;b='QT'.includes(was)&&was?2*y-path.qy:y;e=q[0]+X;f=q[1]+Y}path.qx=a;path.qy=b;C(x+(a-x)*2/3,y+(b-y)*2/3,e+(a-e)*2/3,f+(b-f)*2/3,e,f)}
      else if(K==='A')arc(x,y,q[0],q[1],q[2],q[3],q[4],q[5]+X,q[6]+Y,C);was=K}}
  return pathC[d]={c,p}}
const KP=.5523,oval=(x,y,a,b)=>`M${x-a} ${y}C${x-a} ${y-b*KP} ${x-a*KP} ${y-b} ${x} ${y-b}C${x+a*KP} ${y-b} ${x+a} ${y-b*KP} ${x+a} ${y}C${x+a} ${y+b*KP} ${x+a*KP} ${y+b} ${x} ${y+b}C${x-a*KP} ${y+b} ${x-a} ${y+b*KP} ${x-a} ${y}Z`;
const shape=e=>{const a=k=>+e.getAttribute(k)||0,t=e.tagName;if(t==='path')return e.getAttribute('d');if(t==='circle')return oval(a('cx'),a('cy'),a('r'),a('r'));if(t==='ellipse')return oval(a('cx'),a('cy'),a('rx'),a('ry'));
  if(t==='rect'){const x=a('x'),y=a('y'),w=a('width'),h=a('height'),r=min(a('rx'),w/2,h/2);return r?`M${x+r} ${y}H${x+w-r}A${r} ${r} 0 0 1 ${x+w} ${y+r}V${y+h-r}A${r} ${r} 0 0 1 ${x+w-r} ${y+h}H${x+r}A${r} ${r} 0 0 1 ${x} ${y+h-r}V${y+r}A${r} ${r} 0 0 1 ${x+r} ${y}Z`:`M${x} ${y}h${w}v${h}h${-w}Z`}return null};
const grads={};   // 漸層：id → {t:'l'|'r', v:[x1,y1,x2,y2], s:[[位置,顏色]]}，座標是外框比例
/* 一筆＝{c 指令, p 靜止的點, q 這一格的點, fill, st, w, …, b 骨頭, f 表情零件, clip} */
function build(svg,o={}){const R=document.createElementNS(NS,'svg');R.innerHTML=svg;const ops=[],defs={};R.querySelectorAll('[id]').forEach(e=>defs[e.id]=e);
  R.querySelectorAll('linearGradient,radialGradient').forEach(e=>{grads[e.id]={t:e.tagName[0],v:['x1','y1','x2','y2'].map((k,i)=>+(e.getAttribute(k)??(i===2?1:0))),s:[...e.children].map(s=>[+s.getAttribute('offset'),s.getAttribute('stop-color'),+(s.getAttribute('stop-opacity')??1)])}});
  const op=(d,s)=>{const P=path(d),m=s.m,n=P.p.length,p=new Float32Array(n+2);let a=1e9,b=1e9,e=-1e9,f=-1e9;for(let i=0;i<n;i+=2){const x=P.p[i],y=P.p[i+1],X=m[0]*x+m[2]*y+m[4],Y=m[1]*x+m[3]*y+m[5];p[i]=X;p[i+1]=Y;a=min(a,X);e=max(e,X);b=min(b,Y);f=max(f,Y)}
    p[n]=(a+e)/2;p[n+1]=(b+f)/2;   // 最後多一個點＝中心，漸層跟著它走
    return{c:Uint8Array.from(P.c),p,q:new Float32Array(n+2),bb:[a,b,e,f],b:s.b,z:s.z,f:s.f,ball:s.ball,d:s.d,k:s.k,pv:s.pv}};
  const walk=(E,s)=>{for(const e of E.children){const t=e.tagName;if(/^(defs|clipPath|linearGradient|radialGradient)$/.test(t))continue;const g=k=>e.getAttribute(k),n={...s};if(g('transform'))n.m=mul(s.m,tfm(g('transform')));
      if(g('fill')!=null)n.fill=g('fill');if(g('stroke')!=null)n.st=g('stroke');if(g('stroke-width')!=null)n.w=+g('stroke-width');if(g('stroke-linecap'))n.cap=g('stroke-linecap');if(g('stroke-linejoin'))n.jn=g('stroke-linejoin');if(g('stroke-dasharray'))n.da=g('stroke-dasharray').match(NUM).map(Number);
      if(g('opacity')!=null)n.a=s.a*+g('opacity');if(g('fill-opacity')!=null)n.fa=+g('fill-opacity');if(g('data-f'))n.f=g('data-f');if(g('data-b'))n.b=g('data-b');if(g('data-z')!=null)n.z=+g('data-z');if(g('data-d')){const [x,y,l,h]=g('data-d').match(NUM).map(Number),m=n.m;n.d=[m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5],l*m[3],h||0]}if(g('data-g'))n.ball=1;if(g('data-q')){const [x,y,i]=g('data-q').match(NUM).map(Number),m=n.m;n.pv=[m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5],i]}if(g('data-k'))n.k=g('data-k');
      const cp=/url\(#([^)]+)\)/.exec(g('clip-path')||'');if(cp){const q=defs[cp[1]];n.clip=q?op([...q.children].map(shape).join(''),n):cp[1]}   // 本地的 clipPath，或外面給的名字（T、U、F）
      if(t==='g'){walk(e,n);continue}const d=shape(e);if(!d)continue;const r=op(d,n);r.rd=t==='circle';const u=/url\(#([^)]+)\)/.exec(n.fill||'');r.fill=n.fill==='none'?null:u?grads[u[1]]||null:n.fill;r.st=n.st&&n.st!=='none'?n.st:null;r.w=n.w*sqrt(abs(n.m[0]*n.m[3]-n.m[1]*n.m[2]));r.cap=n.cap;r.jn=n.jn;r.da=n.da;r.a=n.a;r.fa=n.fa;r.clip=n.clip||null;ops.push(r)}};
  walk(R,{m:o.m||ID,fill:'#000',st:null,w:1,cap:'butt',jn:'miter',da:null,a:1,fa:1,b:o.b||'b',z:o.z??1,f:null,clip:null});return ops}
/* ===== 2. 骨架 ===== */
const HM=[1.09,0,0,.97,200-218,262-262*.97];   // 頭的圖先套這個
const VX=-66,VY=-96,VW=532,VH=540;              // 畫布範圍（單位同 viewBox），比按鈕大，跳起來、舉手才不會切到
const SH={L:[130,336],R:[270,336]},AL=74,AF=72; // 肩膀、上臂長、前臂長
const NK=1;   // 頭往下放一點，脖子才不會太長（只畫頭的那張不用）；2026/12/25 下巴變長，從 6 改成 1
const HZ=.95;  // 頭的大小（只畫頭的那張不縮）；2026/12/25 使用者說頭比身體大一點點，從 1 改成 .95
const PK={x:0,y:0,sq:0,bz:0,bx:0,hx:0,hy:0,hz:-4*D,hs:0,hd:0,ho:0,eL:0,eR:0,eF:0,gx:0,gy:0,bw:0,ta:0,tc:0,tp:0,ah:0,al:0,wL:1,wR:1,pL:0,pR:0,sL:1,sR:1};   // 可以動的參數和平常的值
const PW={x:[9,1],y:[11,.8],sq:[17,.38],bz:[6.5,.75],bx:[6,.9],hx:[8,.85],hy:[8,.85],hz:[7.5,.62],hs:[19,.36],hd:[11,.7],ho:[9,.9],eL:[20,.42],eR:[20,.42],eF:[14,.7],gx:[26,1],gy:[26,1],bw:[14,.9],ta:[5,.8],tc:[4,.9],tp:[13,.5],ah:[15,.25],al:[12,.4],wL:[10,1],wR:[10,1],pL:[13,.7],pR:[13,.7],sL:[16,.5],sR:[16,.5]};   // 每個參數的彈簧 [速度, 阻尼]：<1 會彈一下
function make(cv,o={}){
  const g=cv.getContext('2d'),only=!!o.head,P={...PK},V={},G={...PK},nodes=[],R={P,G,V,cv,o};for(const k in P)V[k]=0;
  let K=1,T=0,L={},feat=new Set(),clipR={};
  const A={L:{a:[2.1,.17],v:[0,0],g:[2.1,.17],l:[1,1],gl:[1,1]},R:{a:[.92,-1.68],v:[0,0],g:[.92,-1.68],l:[1,1],gl:[1,1]}};for(const s in A){A[s].f=[0,0,0,0,0];A[s].fv=[0,0,0,0,0];A[s].tap=0}   // f＝每根手指現在多彎幾度，fv＝速度，tap＝敲手指
  R.arm=A;R.br=0;R.dx=R.dy=R.ds=R.tk=R.tk2=R.qx=R.qy=0;R.wind=0;R.blink=[0,0];R.mouth=0;R.pokes=[];
  /* 身體：從 y=470 往上彎的脊椎。拱起、壓扁、呼吸、轉身都在這裡 */
  let ox=0,oy=0;const B=(x,y)=>{let u=470-y,d=x-200;const sq=P.sq+R.ds;const h=cl(u/188,-.3,1.3),c=max(0,1-abs(u-126)/66),ch=c*c*(3-2*c);d*=1-sq*.55+R.br*.018*ch;d+=P.bx*13*max(0,1-(d/112)**2)*h;u=u*(1+sq)+R.br*2.6*sm(u,60,150);const f=P.bz*h;ox=200+P.x+R.dx+P.bz*u*u/376+d*cos(f);oy=470+P.y+R.dy-u*(1-f*f/6)+d*sin(f)};
  /* 頭：把圖貼在圓滑的曲面上再轉，所以五官、瀏海、後腦勺移動的量不一樣。
     轉太多會變形，所以角度到一定程度就慢慢收住 */
  const soft=(v,m)=>m*Math.tanh(v/m);
  let h0,h1,h2,h3,h4,h5,h6,h7,g0,g2,g4,g6,roll=0,NX=0,NY=0,YAW=0,AT=0,DR=1;
  const headSet=()=>{B(200,266);NX=ox+P.ho;NY=oy+P.hd+(only?0:NK);roll=P.hz+P.bz*.62;const u=soft(P.hx+R.qx,.38),v=soft(P.hy+R.qy,.28),a=cos(u),b=sin(u),c=cos(v),d=sin(v),r=cos(roll),s=sin(roll),q=only?1:HZ,w=(1-P.hs*.5)*q,t=(1+P.hs)*q;
    // 前面的點 z>0：轉頭往旁邊、抬頭往上
    h0=r*w*a-s*t*d*b;h1=-s*t*c;h2=r*w*b+s*t*d*a;h3=NX+s*t*86;h4=s*w*a+r*t*d*b;h5=r*t*c;h6=s*w*b-r*t*d*a;h7=NY-r*t*86;
    g0=r*w;g2=s*t*d;g4=s*w;g6=-r*t*d;YAW=b/.35;AT=abs(YAW);DR=YAW<0?-1:1};
  const Z=(x,y)=>{const a=(x-200)/99,b=(y-180)/114,t=1-.76*a*a-(b<0?.8:.45)*b*b;return 43*(t+sqrt(t*t+.012))};   // 臉的輪廓一圈深度差不多，轉頭時下巴和臉頰才不會歪
  const H=(x,y,z)=>{const a=x-200,b=y-180;ox=h0*a+h1*b+h2*z+h3;oy=h4*a+h5*b+h6*z+h7};
  /* 轉頭的透視（Live2D 的做法，每一層自己有一套）。YAW＝轉多少（−1～1，正的＝往畫面右邊），「近」＝轉過去之後離我們近的那一側（轉右＝左邊），「遠」＝另一側。
     五官照曲面走，走最多；頭髮的外框幾乎不動（頭是圓的，轉了輪廓還是一樣大）。所以近的那側：側髮往臉那邊展開、變寬，蓋住臉頰邊；遠的那側：側髮收窄。
     HY＝只管上下轉和歪頭，左右移多少由下面幾個函式直接給（單位＝圖的座標） */
  const HY=(x,y,z)=>{const a=x-200,b=y-180;ox=g0*a+h1*b+g2*z+h3;oy=g4*a+h5*b+g6*z+h7};
  const HS=(x,z)=>{const p=(x-200)/102*DR;return YAW*(.35*z-(p<0?12.5*min(1.4,p*p):3.5*min(1.3,p*p)))};   // 頭頂的頭髮、瀏海、髮飾
  /* 髮飾、帽子：小的髮飾是硬的，整塊一起移，只留一點點變形；R.hc＝髮飾的中心和深度（cat_move.js 的 wear 給的），帽子沒有 */
  const TS=(x,z)=>{const c=R.hc,s=HS(x,z);return c?mix(HS(c.x,c.z),s,.3):s};
  const edge=x=>cl((abs(x-200)-62)/56,-.25,1.2);   // 側髮：0＝靠臉那邊，1＝最外面
  const LS=(x,k)=>{const e=edge(x),near=(x-200)*DR<0;return YAW*(k==='S'?(near?8-24*e:2-15*e):k==='W'?(near?21-20*e:13-12*e):(near?25-33*e:16-26*e))};   // k：S＝側髮後面那一層、W＝臉頰邊的一小縷
  const BS=x=>{const p=(x-200)/100*DR;return YAW*(-9-(p<0?10*min(1.3,-p):0))};   // 後面的長髮往反方向
  /* 臉的外框：近的那側少走一點（看得到從下巴到耳朵的線），遠的那側臉頰鼓一點、往內收；下巴跟著嘴巴走 */
  const FW=(x,y)=>{if(!AT)return x;const s=(x-200)/73,p=s*DR,c=1-((y-228)/27)**2;return x+YAW*(5.6*sm(y,212,272)+(c>0&&p>0?2.6*c*p:0))};
  const CW=(x,y)=>{if(!AT)return x;const p=(x-200)/73*DR;return FW(x,y)-YAW*(p<0?12*sm(-p,.25,1)*(1-sm(y,234,274)):4*sm(p,.5,1))};
  const EW=x=>{if(!AT)return x;const c=x<200?168.4:231.6;return c+(x-c)*((c-200)*DR>0?1-.1*AT:1+.03*AT)};   // 眼睛、眉毛：遠的那隻比較窄
  R.Z=Z;R.H=(x,y,z=Z(x,y))=>{H(x,y,z);return[ox,oy]};R.B=(x,y)=>{B(x,y);return[ox,oy]};
  /* 會慢半拍的東西（頭髮、耳朵、鈴鐺、帶子）都是節點：跟著父節點，用彈簧追上去 */
  const node=(x,y,q={})=>{const n={x,y,px:x,py:y,vx:0,vy:0,tx:x,ty:y,pa:null,fr:'h',z:0,om:14,ze:.45,wd:0,rot:.45,bo:0,ph:x*.021+y*.006,...q};nodes.push(n);return n};
  const HR=[],LK={L:[],R:[]},BG=[];
  const ROW=[112,182,252,322,392,462],HALF=[92,108,122,146,162,150];
  for(let j=0;j<5;j++){let pa=null;HR[j]=ROW.map((y,i)=>pa=node(200+(j/2-1)*HALF[i],y,{pa,z:-26,om:[0,17,14.5,12.5,11,10][i],ze:[0,.6,.52,.46,.42,.4][i],wd:[0,.25,.6,.95,1.2,1.3][i],rot:[0,.8,.55,.35,.2,.1][i],bo:only?0:[0,0,.1,.26,.3,.3][i],sh:BS}))}
  const lockX=[[118,172],[106,208],[102,246],[107,284],[120,320],[134,354]];
  for(const s of ['L','R']){let pa=null;LK[s]=lockX.map(([x,y],i)=>pa=node(s==='L'?x:400-x,y,{pa,z:42,om:[0,22,18,15.5,13.5,12][i],ze:[0,.55,.46,.4,.36,.34][i],wd:[0,.25,.6,1,1.4,1.7][i],rot:[0,.85,.6,.4,.25,.15][i],bo:only?0:[0,0,0,.1,.2,.24][i],ph:(s==='L'?0:1.7)+i*.35,sh:LS}))}
  [120,147,173,199,225,250,277].forEach((x,j)=>BG.push(node(x,[222,214,196,204,196,212,222][j],{z:null,om:[19,22,24,21,25,22,18][j],ze:.36,wd:[1.5,1.2,.9,1.1,.9,1.2,1.5][j],lag:1})));
  const EL=node(102,25,{z:-4,om:27,ze:.3,wd:.6,lag:1}),ER=node(298,25,{z:-4,om:25,ze:.3,wd:.6,lag:1}),AH=node(206,31,{z:4,om:17,ze:.17,wd:3,lag:1}),HT=node(200,30,{z:30,om:21,ze:.34,wd:0,lag:1});
  const BE=only?null:node(200,312,{fr:'b',om:17,ze:.11,wd:.5,lag:1});
  R.nodes=nodes;R.N={HR,LK,BG,EL,ER,AH,HT,BE};
  /* 二次 B 樣條權重：相鄰三個節點，轉彎才會滑順 */
  const spl=(s,n)=>{s=cl(s,0,n-1);const i=cl(Math.round(s),0,n-1),t=s-i+.5,w=[.5*(1-t)*(1-t),.75-(t-.5)**2,.5*t*t];return[[max(0,i-1),w[0]],[i,w[1]],[min(n-1,i+1),w[2]]]};
  const wts=(op,f)=>{const n=op.p.length/2,k=9;op.ni=new Array(n);op.nw=new Float32Array(n*k);op.hw=new Float32Array(n);for(let i=0;i<n;i++){const [l,h]=f(op.p[2*i],op.p[2*i+1]);op.ni[i]=l.map(q=>q[0]);l.forEach((q,j)=>op.nw[i*k+j]=q[1]);op.hw[i]=h}};
  const zs=(op,f)=>{const n=op.p.length/2;op.zz=new Float32Array(n);for(let i=0;i<n;i++)op.zz[i]=f(op.p[2*i],op.p[2*i+1])};
  const half=y=>{const t=cl((y-112)/70,0,5),i=min(4,floor(t));return mix(HALF[i],HALF[i+1],t-i)};
  const chain=(op,N,y0,y1,z)=>{zs(op,(x,y)=>z*Z(x,y)/86+(z<0?-8:10));wts(op,(x,y)=>[spl((y-y0)/(y1-y0)*(N.length-1),N.length).map(([i,w])=>[N[i],w]),1-sm(y,y0+8,y0+62)])};
  /* 每種骨頭：pre＝先算好不變的，run＝每一格 */
  const put=(q,i)=>{q[i]=(ox-VX)*K;q[i+1]=(oy-VY)*K};
  const poke=(x,y)=>{let a=0,b=0;for(const k of R.pokes){const dx=x-k.x,dy=y-k.y,t=1-(dx*dx+dy*dy)/(k.r*k.r);if(t>0){a+=k.dx*t*t;b+=k.dy*t*t}}ox=x+a;oy=y+b};
  const YE=207;   // 眨眼時往這條線收
  /* 眨眼：上眼皮（剪裁的邊）蓋下來，睫毛跟著往下、變平；瞳孔和亮點不動，才不會被壓扁。e＝張開多少 */
  const lid=(k,y,e)=>k==='X'?YE+(y-YE)*(y<YE?e:.6+.4*e):k==='U'?mix(YE-1,186,e)+(y-186)*(.4+.6*e):k==='S'?y+(YE-182)*(1-e):k==='C'?y+7*(1-e):k==='D'?y-3*(1-e):y;
  const bones={
    b:{run(o){const p=o.p,q=o.q;for(let i=0;i<p.length;i+=2){B(p[i],p[i+1]);put(q,i)}}},
    n:{pre(o){zs(o,(x,y)=>Z(x,y)*.55);const n=o.p.length/2;o.nw=new Float32Array(n);for(let i=0;i<n;i++)o.nw[i]=sm(o.p[2*i+1],292,248)},run(o){const p=o.p,q=o.q;for(let i=0,j=0;i<p.length;i+=2,j++){H(p[i],p[i+1],o.zz[j]);const a=ox,b=oy,t=o.nw[j];B(p[i],p[i+1]);ox=mix(ox,a,t);oy=mix(oy,b,t);put(q,i)}}},
    h:{pre(o){zs(o,o.z===.97?(x,y)=>mix(Z(x<200?171:229,202),Z(x,y),.55)*o.z:(x,y)=>Z(x,y)*o.z+(o.z>1?4:0));   // 眼睛當成一整塊移動，瞳孔才不會被拉歪
      o.eye=/^(eL|eR|sL|sR|wL)$/.test(o.f||'');o.W=o.z===.97?EW:o.z<.95&&o.z>.8?CW:FW},run(o){const p=o.p,q=o.q,pk=R.pokes.length,e=o.eye?1-R.blink[o.p[0]<200?0:1]:1,bx=o.ball?P.gx*4.4:0,by=o.ball?P.gy*3.4:0,e2=o.f==='eL'||o.f==='eR';for(let i=0,j=0;i<p.length;i+=2,j++){let x=p[i]+bx,y=p[i+1]+by;if(e2&&e<1)y=lid(o.k,y,e);if(pk){poke(x,y);x=ox;y=oy}H(o.W(x,y),y,o.zz[j]);put(q,i)}}},
    /* 眉毛、嘴巴：多一點自己的位移 */
    w:{pre(o){zs(o,(x,y)=>Z(x,y)*.98)},run(o){const p=o.p,q=o.q;for(let i=0,j=0;i<p.length;i+=2,j++){H(EW(p[i]),p[i+1]-P.bw,o.zz[j]);put(q,i)}}},
    m:{pre(o){zs(o,(x,y)=>mix(Z(200,246),Z(x,y),.5));o.top=o.bb[1]+1},run(o){const p=o.p,q=o.q,s=o.f==='talk'?R.mouth:/laugh|oh|yawn|sing|grin/.test(o.f||'')?.62+.38*R.mouthO:1,pk=R.pokes.length;for(let i=0,j=0;i<p.length;i+=2,j++){let x=p[i],y=o.top+(p[i+1]-o.top)*s;if(pk){poke(x,y);x=ox;y=oy}H(FW(x,y),y,o.zz[j]);put(q,i)}}},
    /* 瀏海：髮根黏著頭，髮尾慢半拍 */
    g:{pre(o){zs(o,(x,y)=>(Z(x,y)*1.06+5)*o.z);wts(o,(x,y)=>{const s=sm(y,78,226);return[spl((x-118)/27,7).map(([i,w])=>[BG[i],w*s*s*(.35+.65*s)]),1]})},run(o){const p=o.p,q=o.q,pk=R.pokes.length;for(let i=0,j=0;i<p.length;i+=2,j++){let x=p[i],y=p[i+1];if(pk){poke(x,y);x=ox;y=oy}HY(x+HS(x,o.zz[j]),y,o.zz[j]);const N=o.ni[j];for(let k=0;k<N.length;k++){const w=o.nw[j*9+k];ox+=N[k].lx*w;oy+=N[k].ly*w}put(q,i)}}},
    /* 長髮：上面跟頭，下面跟節點 */
    c:{pre(o){if(o.k==='bh')zs(o,(x,y)=>-24*(1-sm(y,120,260))),wts(o,(x,y)=>{const a=spl((y-112)/70,6),b=spl(((x-200)/half(y)+1)*2,5),l=[];for(const [i,u] of a)for(const [j,v] of b)l.push([HR[j][i],u*v]);return[l,1-sm(y,122,190)]});else{const k=o.k||'L';o.in=k.length>1?k[0]:0;chain(o,LK[k.endsWith('L')?'L':'R'],172,354,.9);o.rx=k.endsWith('L')?118:282}},
      run(o){const p=o.p,q=o.q,a=o.k==='bh'?0:R.pokes.length;for(let i=0,j=0;i<p.length;i+=2,j++){const N=o.ni[j],t=o.hw[j];let x=p[i],y=p[i+1];for(let k=0;k<N.length;k++){const w=o.nw[j*9+k];x+=N[k].dx*w;y+=N[k].dy*w}
        const s=o.rx?LS(p[i],o.in):BS(p[i]);if(o.rx)x+=(s-LS(o.rx))*(1-.3*sm(p[i+1],250,365));   // 變寬變窄（整條移動已經在節點裡）
        if(t>0){HY(p[i]+s,p[i+1],o.zz[j]);x=mix(x,ox,t);y=mix(y,oy,t)}ox=x;oy=y;put(q,i)}}},
    /* 耳朵、呆毛：越靠尖端轉越多 */
    e:{pre(o){const r=o.k==='R';o.cx=r?256:144;o.cy=112;o.len=88},run(o){const p=o.p,q=o.q,r=o.k==='R',N=r?ER:EL,s=r?1:-1,t=(r?P.eR:P.eL)*s+cl(N.lx*.013,-.5,.5),f=1-P.eF*.34,F=P.eF*s*.5,W=s*DR>0?1-.13*AT:1+.03*AT;for(let i=0;i<p.length;i+=2){const x=(p[i]-o.cx)*W,y=p[i+1]-o.cy,u=cl(-y/o.len,0,1.2),a=(t+F)*(.5+.62*u),c=cos(a),d=sin(a),Y=y*f;H(o.cx+x*c-Y*d,o.cy+x*d+Y*c,-3);put(q,i)}}},
    a:{run(o){const p=o.p,q=o.q,t=P.ah+cl(AH.lx*.03,-1.1,1.1),l=1+P.al;for(let i=0;i<p.length;i+=2){const x=p[i]-204,y=p[i+1]-73,u=cl(-y/42,0,1.1),a=t*(.35+.8*u),c=cos(a),d=sin(a),Y=y*l;H(204+x*c-Y*d,73+x*d+Y*c,6);put(q,i)}}},
    /* 帽子、髮飾：貼著頭，跳的時候會浮一下 */
    t:{pre(o){zs(o,(x,y)=>Z(x,min(y,110))*o.z+6)},run(o){const p=o.p,q=o.q,a=HT.lx*.12,b=cl(HT.ly,-22,10)*.3;for(let i=0,j=0;i<p.length;i+=2,j++){HY(p[i]+TS(p[i],o.zz[j]),p[i+1],o.zz[j]);const u=sm(p[i+1],110,20);ox+=a*u;oy+=b;put(q,i)}}},
    /* 鈴鐺：掛在項圈上晃 */
    j:{run(o){const p=o.p,q=o.q,t=cl(-BE.lx*.05,-1,1),c=cos(t),d=sin(t);for(let i=0;i<p.length;i+=2){const x=p[i]-200,y=p[i+1]-283;B(200+x*c-y*d,283+x*d+y*c);put(q,i)}}},
    /* 帶子、毛球、流蘇：data-d＝掛點 x,y,長度,0 身體 1 頭 */
    d:{pre(o){const [x,y,l,h]=o.d,k=o.d.join();let N=R.dg[k];if(!N){const b={fr:h?'h':'b',z:h?20:0,sh:h?X=>TS(X,Z(X,min(y,110))+6):null};N=R.dg[k]=[node(x,y,b)];for(let i=1;i<4;i++)N.push(node(x,y+l*i/3,{pa:N[i-1],om:[0,17,14,12][i],ze:.3,wd:[0,.5,1,1.5][i],rot:.12,dg:1}));N[0].dg=1}const cy=o.rd?(o.bb[1]+o.bb[3])/2:null;wts(o,(X,Y)=>[spl(((cy??Y)-y)/l*3,4).map(([i,w])=>[N[i],w]),0])},run(o){const p=o.p,q=o.q;for(let i=0,j=0;i<p.length;i+=2,j++){const N=o.ni[j];let x=p[i],y=p[i+1];for(let k=0;k<N.length;k++){const w=o.nw[j*9+k];x+=N[k].dx*w;y+=N[k].dy*w}ox=x;oy=y;put(q,i)}}},
    /* 頭旁邊的符號：只跟著頭平移 */
    s:{run(o){const p=o.p,q=o.q,r_=p[0]>200,a=NX-200+(r_?max(0,roll)*130:min(0,roll+.1)*130),b=NY-266+sin(T*2.4+(r_?0:2))*3,z=1+R.pop*.3;for(let i=0;i<p.length;i+=2){const cx=o.p[0]>200?345:58,cy=100;ox=cx+(p[i]-cx)*z+a;oy=cy+(p[i+1]-cy)*z+b;put(q,i)}}},
    o:{run(o){const p=o.p,q=o.q;for(let i=0;i<p.length;i+=2){ox=p[i]+P.x;oy=p[i+1];put(q,i)}}}};
  /* 手臂：上臂、前臂各一根骨頭。圖畫在手臂自己的座標：x＝沿著手臂，y＝外側 */
  const J={L:{},R:{}};R.J=J;
  const armSet=()=>{for(const k of ['L','R']){const a=A[k],j=J[k],s=k==='L'?1:-1,f=P.bz*.72;B(...SH[k]);j.sx=ox;j.sy=oy;j.s=s;const u=a.a[0]+f,v=a.a[1]+f;j.uc=cos(u);j.us=sin(u);j.lu=a.l[0];j.lf=a.l[1];j.f=f;j.ex=ox+AL*j.lu*j.uc;j.ey=oy+AL*j.lu*j.us;j.fc=cos(v);j.fs=sin(v);j.wx=j.ex+AF*j.lf*j.fc;j.wy=j.ey+AF*j.lf*j.fs;j.ub=cl(-a.v[0]*.0011,-.004,.004)*s;j.fb=cl(-a.v[1]*.0011,-.004,.004)*s;j.v=v;
      const w=v+(k==='L'?P.pL:P.pR)*s+cl(-a.v[1]*.03,-.35,.35);j.pc=cos(w);j.ps=sin(w);j.ps_=k==='L'?P.sL:P.sR}};
  /* 手要放到 (X,Y)（畫面座標）時兩根骨頭的角度；e＝手肘往哪邊彎 */
  R.ik=(k,X,Y,e=1,l=[1,1])=>{const j=J[k],a=AL*l[0],b=AF*l[1],dx=X-j.sx,dy=Y-j.sy,d=cl(hypot(dx,dy),abs(a-b)+.5,a+b-.5),t=atan2(dy,dx)+(k==='L'?e:-e)*acos(cl((a*a+d*d-b*b)/(2*a*d),-1,1)),q=[cos(t)*a,sin(t)*a],m=hypot(dx,dy)||1;return[t-j.f,atan2(dy/m*d-q[1],dx/m*d-q[0])-j.f]};
  const seg=(x,y,c,d,s,b,l,z)=>o=>{const p=o.p,q=o.q,X=x(),Y0=y(),C=c(),S=d(),s1=s(),b1=b(),z1=z();for(let i=0;i<p.length;i+=2){const u=p[i],v=(p[i+1]+b1*u*(u-l))*s1,w=u*z1;ox=X+w*C-v*S;oy=Y0+w*S+v*C;put(q,i)}};
  for(const k of ['L','R']){const j=J[k];bones['u'+k]={run:seg(()=>j.sx,()=>j.sy,()=>j.uc,()=>j.us,()=>j.s,()=>j.ub,AL,()=>j.lu)};bones['f'+k]={run:seg(()=>j.ex,()=>j.ey,()=>j.fc,()=>j.fs,()=>j.s,()=>j.fb,AF,()=>j.lf)};bones['p'+k]={run(o){const p=o.p,q=o.q,z=j.ps_,V=o.pv,f=V?A[k].f[V[2]]:0,c=cos(f),d=sin(f);for(let i=0;i<p.length;i+=2){let x=p[i],y=p[i+1];if(f){const a=x-V[0],b=y-V[1];x=V[0]+a*c-b*d;y=V[1]+a*d+b*c}const u=x*z,v=y*z*j.s;ox=j.wx+u*j.pc-v*j.ps;oy=j.wy+u*j.ps+v*j.pc;put(q,i)}}}}
  R.dg={};
  /* ===== 3. 畫 ===== */
  const load=(svg,q)=>{const l=build(svg,q);for(const o of l){bones[o.b].pre?.(o);if(o.clip&&typeof o.clip==='object'){o.clip.f=o.f;o.clip.k='X';bones[o.b].pre?.(o.clip)}}return l};R.load=load;
  const trace=o=>{const c=o.c,q=o.q;g.beginPath();for(let i=0,j=0;i<c.length;i++){const k=c[i];if(k===2){g.bezierCurveTo(q[j],q[j+1],q[j+2],q[j+3],q[j+4],q[j+5]);j+=6}else if(k===3)g.closePath();else{k?g.lineTo(q[j],q[j+1]):g.moveTo(q[j],q[j+1]);j+=2}}};
  const grad=(o,G)=>{if(o.gr)return o.gr;const [a,b,c,d]=o.bb,w=c-a||1,h=d-b||1,v=G.v;const r=G.t==='l'?g.createLinearGradient(a+v[0]*w,b+v[1]*h,a+v[2]*w,b+v[3]*h):g.createRadialGradient(0,0,0,0,0,1);for(const [s,k,p] of G.s)r.addColorStop(s,p<1?k+(p*255|0).toString(16).padStart(2,'0'):k);return o.gr=r};
  let cur=null;const unclip=()=>{if(cur){g.restore();cur=null}};
  const paint=o=>{if(o.clip!==cur){unclip();if(o.clip){const c=typeof o.clip==='string'?clipR[o.clip+(/^[uf][LR]$/.test(o.b)?o.b[1]:'')]:o.clip;g.save();trace(c);g.clip();cur=o.clip}}
    trace(o);if(o.fill){g.globalAlpha=o.a*o.fa;if(o.fill.s){const n=o.q.length,e=o.fill,[a,b,c,d]=o.bb;const X=o.q[n-2]-(a+c)/2*K,Y=o.q[n-1]-(b+d)/2*K;if(e.t==='l')g.setTransform(K,0,0,K,X,Y);else g.setTransform(K*(c-a)/2,0,0,K*(d-b)/2,o.q[n-2],o.q[n-1]);g.fillStyle=grad(o,e);g.fill();g.setTransform(1,0,0,1,0,0)}else{g.fillStyle=o.fill;g.fill()}}
    if(o.st){g.globalAlpha=o.a;g.strokeStyle=o.st;g.lineWidth=o.w*K;g.lineCap=o.cap;g.lineJoin=o.jn;if(o.da){g.setLineDash(o.da.map(v=>v*K));g.stroke();g.setLineDash([])}else g.stroke()}};
  const vis=o=>!o.f||feat.has(o.f)||o.f==='talk'&&R.closed&&R.mouth>.06;
  const run=l=>{if(!l)return;for(const o of l){if(!vis(o))continue;if(o.f==='eL'||o.f==='eR'){const b=R.blink[o.f==='eL'?0:1];if(b>.74)continue}bones[o.b].run(o);if(o.clip&&typeof o.clip==='object'&&o.clip!==cur)bones[o.b].run(o.clip);paint(o)}unclip()};
  const blinkRun=()=>{for(const [i,k] of [[0,'sL'],[1,'sR']])if(R.blink[i]>.74&&feat.has(i?'eR':'eL'))for(const o of L.lid||[])if(o.f===k){bones.h.run(o);paint(o)}unclip()};
  R.brush=(x,y,vx,vy)=>{for(const n of nodes)if(n.pa||n.lag){const d=hypot(n.px-x,n.py-y);if(d<44){const w=1-d/44;n.vx+=vx*w;n.vy+=vy*w*.6}}for(const n of TN){const d=hypot(n.x-x,n.y-y);if(d<36){const w=1-d/36;n.vx+=vx*w*1.3;n.vy+=vy*w*1.3}}};
  R.L=L;R.feat=f=>{feat=new Set(f)};R.has=k=>feat.has(k);R.clip=clipR;R.bones=bones;R.paint=paint;R.trace=trace;R.run=run;R.unclip=unclip;R.g=g;R.blinkRun=blinkRun;
  /* 尾巴：一條會傳波的鏈，畫的時候才長出粗細 */
  const TN=only?[]:Array.from({length:9},(_,i)=>({x:0,y:0,vx:0,vy:0,init:0}));R.TN=TN;const TR=[13,17,20.5,22,22,21,18.5,14,6];
  const TC=[.18,.34,.4,.34,.2,-.08,-.34,-.4];
  const tailStep=(dt,first)=>{let a=PI+P.ta+R.tk;B(146,460);let x=ox,y=oy;const w=R.tw||0;for(let i=0;i<9;i++){const n=TN[i];if(first||!i){n.x=x;n.y=y;n.vx=n.vy=0}else{const om=mix(30,13,i/8);n.vx+=((x-n.x)*om*om-n.vx*om*1.05+R.wind*i*30)*dt;n.vy+=((y-n.y)*om*om-n.vy*om*1.05)*dt;n.x+=n.vx*dt;n.y+=n.vy*dt}
      const s=i/8,l=i?26:48;x+=l*cos(a);y+=l*sin(a);if(i<8)a+=TC[i]+(P.tc+R.tk2)*(.05+.3*s*s)+sin(w-s*3.6)*(R.tamp||.1)*(.25+1.1*s)}};R.tailStep=tailStep;
  const tail=c=>{const N=TN,M=26,pf=cl((P.tp-.08)*1.25),at=t=>{const u=t*8,i=min(7,floor(u)),f=u-i,a=N[max(0,i-1)],b=N[i],d=N[i+1],e=N[min(8,i+2)],q=(p,r,s,v)=>.5*(2*r+(s-p)*f+(2*p-5*r+4*s-v)*f*f+(3*r-p-3*s+v)*f*f*f);return[q(a.x,b.x,d.x,e.x),q(a.y,b.y,d.y,e.y),mix(TR[i],TR[i+1],f)*(1+P.tp*.5)]};
    const rim=(t,s,e=1,fw=0)=>{const p=at(t),a=at(max(0,t-.02)),b=at(min(1,t+.02)),l=hypot(b[0]-a[0],b[1]-a[1])||1,x=(b[0]-a[0])/l,y=(b[1]-a[1])/l;return[p[0]-y*p[2]*s*e+x*fw,p[1]+x*p[2]*s*e+y*fw]};
    const X=v=>(v-VX)*K,Y=v=>(v-VY)*K,end=()=>{const a=at(1),b=at(.96),l=hypot(a[0]-b[0],a[1]-b[1])||1;return[a[0]+(a[0]-b[0])/l*7,a[1]+(a[1]-b[1])/l*7]};
    const curve=(l,go)=>{if(!go)g.moveTo(X(l[0][0]),Y(l[0][1]));for(let i=0;i<l.length-1;i++){const a=l[max(0,i-1)],b=l[i],d=l[i+1],e=l[min(l.length-1,i+2)];g.bezierCurveTo(X(b[0]+(d[0]-a[0])/6),Y(b[1]+(d[1]-a[1])/6),X(d[0]-(e[0]-b[0])/6),Y(d[1]-(e[1]-b[1])/6),X(d[0]),Y(d[1]))}};
    const out=t0=>{g.beginPath();if(!pf){const l=[];for(let i=Math.round(t0*M);i<=M;i++)l.push(rim(i/M,1));l.push(end());for(let i=M;i>=Math.round(t0*M);i--)l.push(rim(i/M,-1));curve(l);g.closePath();return}
      const n=Math.round((1-t0)*9),w=(1-t0)/n;let p=rim(t0,1);g.moveTo(X(p[0]),Y(p[1]));for(let i=0;i<n;i++){const a=t0+i*w,m=rim(a+w*.45,1,1+.2*pf),q=rim(min(1,a+w*.8),1,1+.3*pf,13*pf),v=rim(min(1,a+w),1);g.quadraticCurveTo(X(m[0]),Y(m[1]),X(q[0]),Y(q[1]));g.lineTo(X(v[0]),Y(v[1]))}const e=end();g.lineTo(X(e[0]),Y(e[1]));
      for(let i=n-1;i>=0;i--){const a=t0+i*w,m=rim(a+w*.45,-1,1+.2*pf),q=rim(min(1,a+w*.8),-1,1+.3*pf,13*pf),v=rim(a,-1),u=rim(min(1,a+w),-1);g.lineTo(X(u[0]),Y(u[1]));g.lineTo(X(q[0]),Y(q[1]));g.quadraticCurveTo(X(m[0]),Y(m[1]),X(v[0]),Y(v[1]))}g.closePath()};
    g.globalAlpha=1;g.lineJoin='round';g.lineCap='round';out(0);const y0=min(...TN.map(n=>n.y)),gr=g.createLinearGradient(0,Y(y0),0,Y(430));gr.addColorStop(0,c.a);gr.addColorStop(1,c.b);g.fillStyle=gr;g.fill();
    g.save();g.clip();   // 尾尖的顏色，交界像毛一樣
    g.beginPath();{const t0=.64,a=rim(t0,1.25),b=rim(t0,-1.25);g.moveTo(X(a[0]),Y(a[1]));const far=[rim(.82,1.9),end().map((v,i)=>v+(i?-1:-1)*0),rim(.82,-1.9)];g.lineTo(X(far[0][0]),Y(far[0][1]));const e=rim(1,0,1,30),e1=rim(1,6),e2=rim(1,-6);g.lineTo(X(e1[0]),Y(e1[1]));g.lineTo(X(e[0]),Y(e[1]));g.lineTo(X(e2[0]),Y(e2[1]));g.lineTo(X(far[2][0]),Y(far[2][1]));g.lineTo(X(b[0]),Y(b[1]));for(let k=1;k<=3;k++){const s=-1.25+k*.625,q=rim(t0+.075,s-.3),v=rim(t0-.02,s);g.quadraticCurveTo(X(q[0]),Y(q[1]),X(v[0]),Y(v[1]))}const q=rim(t0+.075,.95);g.quadraticCurveTo(X(q[0]),Y(q[1]),X(a[0]),Y(a[1]))}g.closePath();g.fillStyle=c.t;g.fill();
    g.globalAlpha=.2;g.lineWidth=13*K;g.strokeStyle=c.s;g.beginPath();curve(Array.from({length:M+1},(_,i)=>rim(i/M,1)));g.stroke();g.restore();
    g.globalAlpha=1;out(0);g.lineWidth=2.4*K;g.strokeStyle=c.l;g.stroke()};R.tail=tail;
  /* ===== 4. 每一步 ===== */
  const spring=(k,dt)=>{const [w,z]=PW[k];V[k]+=((G[k]-P[k])*w*w-2*z*w*V[k])*dt;P[k]+=V[k]*dt};
  let first=true;
  const step=dt=>{T+=dt;for(const k in PW)spring(k,dt);
    for(const s of ['L','R']){const a=A[s];for(let i=0;i<2;i++){a.l[i]+=(a.gl[i]-a.l[i])*min(1,dt*11);const w=(i?17:14)*(a.fast||1),z=.74;let d=(a.g[i]-a.a[i])%(2*PI);if(d>PI)d-=2*PI;if(d<-PI)d+=2*PI;a.v[i]+=(d*w*w-2*z*w*a.v[i])*dt;a.a[i]+=a.v[i]*dt}
      // 手指：手一動就慢半拍跟上，停著的時候也會微微動；小指慢一點
      const e=s==='L'?1:-1,vw=a.v[1]+V[s==='L'?'pL':'pR']*e;for(let i=0;i<5;i++){const o=i>3?1:i,w=21-o*2.4,t=cl(-vw*e*.045*(.75+o*.22),-.34,.34)*(i>3?.6:1)+sin(T*1.25+i*.8+(e>0?0:2))*.028-(i<4&&a.tap>0?max(0,sin(T*13-i*.95))**2*.3*min(1,a.tap*3):0);a.fv[i]+=((t-a.f[i])*w*w-1.05*w*a.fv[i])*dt;a.f[i]+=a.fv[i]*dt}if(a.tap>0)a.tap-=dt}
    headSet();if(!only)armSet();const cr=cos(roll),sr=sin(roll),W=R.wind;
    for(const n of nodes){if(n.lag||!n.pa){if(n.fr==='b')B(n.x,n.y);else if(n.sh)HY(n.x+n.sh(n.x),n.y,n.z);else H(n.x,n.y,n.z??Z(n.x,n.y)*1.06+5);n.tx=ox;n.ty=oy;if(!n.lag){n.px=ox;n.py=oy;n.dx=ox-n.x;n.dy=oy-n.y;continue}}
      else{const p=n.pa,a=n.x-p.x,b=n.y-p.y,r=n.rot;let x=p.px+mix(a,a*cr-b*sr,r),y=p.py+mix(b,a*sr+b*cr,r);if(n.bo){B(n.x,n.y);x=mix(x,ox,n.bo);y=mix(y,oy,n.bo)}n.tx=x;n.ty=y}
      if(first){n.px=n.tx;n.py=n.ty}else{const w=n.om,f=w*w*n.wd*(W*(.75+.5*sin(T*1.9-n.ph*2.2))+.3*sin(T*1.15-n.ph*3));n.vx+=((n.tx-n.px)*w*w-2*n.ze*w*n.vx+f)*dt;n.vy+=((n.ty-n.py)*w*w-2*n.ze*w*n.vy-abs(f)*.12)*dt;n.px+=n.vx*dt;n.py+=n.vy*dt;if(n.pa){const p=n.pa,a=n.px-p.px,b=n.py-p.py,l=hypot(a,b)||1,m=n.len||(n.len=hypot(n.x-p.x,n.y-p.y)),q=n.dg?.05:.09,w=l>m*(1+q)?m*(1+q)/l:l<m*(1-q)?m*(1-q)/l:1;if(w!==1){n.px=p.px+a*w;n.py=p.py+b*w}}}   // 不會被拉長
      n.dx=n.px-n.x;n.dy=n.py-n.y;n.lx=n.px-n.tx;n.ly=n.py-n.ty}
    if(!only)tailStep(dt,first)
    for(let i=R.pokes.length;i--;){const k=R.pokes[i];k.t+=dt;const h=k.hold?1:exp(-k.t*5)*cos(k.t*24);if(k.hold){k.dx+=(k.X-k.dx)*min(1,dt*18);k.dy+=(k.Y-k.dy)*min(1,dt*18)}else{k.dx=k.X*h;k.dy=k.Y*h}if(!k.hold&&k.t>1)R.pokes.splice(i,1)}
    first=false};R.step=step;R.settle=()=>{for(const k in P){P[k]=G[k];V[k]=0}for(const s of ['L','R']){A[s].a=[...A[s].g];A[s].l=[...A[s].gl];A[s].v=[0,0]}first=true;for(let i=0;i<360;i++){step(1/120);if(i<2){first=true}}};R.pop=0;R.mouthO=1;
  Object.defineProperty(R,'T',{get:()=>T});Object.defineProperty(R,'K',{get:()=>K});R.info=()=>({NX,NY,roll});
  R.size=(w,dpr)=>{const s=max(1,Math.round(w*dpr)),h=Math.round(s*VH/VW);K=s/VW;if(cv.width!==s||cv.height!==h){cv.width=s;cv.height=h}g.lineJoin='round'};
  R.clear=()=>{g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.clearRect(0,0,cv.width,cv.height)};R.at=(x,y)=>[(x-VX)*K,(y-VY)*K];
  headSet();if(!only)armSet();
  return R}
return{make,build,HM,VX,VY,VW,VH,SH,AL,AF,cl,sm,mix,PK,D}})();
