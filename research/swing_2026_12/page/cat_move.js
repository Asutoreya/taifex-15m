/* ---------- 小季的姿勢和動作（build.py 把 cat_move.js 插進 app.js）----------
   ARMS＝手的位置，MOODS＝每種心情的表情＋全身姿勢＋手＋尾巴，ACT＝動作（t 是秒，G 是目標值，會先加上心情的姿勢）。
   目標值都交給彈簧去追，所以從哪個姿勢接到哪個動作都是順的，不會跳格。 */
const KTAIL={a:'#fdeedd',b:'#f3d6bd',t:'#f4a45c',s:'#c98c6c',l:LN};
/* [跟著誰：w 窗台（不動）、b 身體、h 頭, 手腕 x, y（左手的位置，右手自動左右翻）, 手肘往哪彎, 上臂長, 前臂長, 手的樣子, 手多轉幾度, 上臂畫在胸前多長]
   手放到下巴、嘴邊時，手肘是往前、往下的：上臂朝鏡頭所以短，前臂立起來所以長，最後一格讓上臂整段畫在胸前（不然看起來像手肘反折，前臂從胸口長出來） */
const ARMS={sill:['w',166,413,1,1,1,'flat',0],fold:['w',192,390,-1,.43,1,'flat',.08],neko:['b',93,323,-1,1,1,'neko',0],wave:['b',64,300,-1,1,1,'open',0],up:['b',68,206,-1,1.08,1.1,'open',0],half:['b',74,284,-1,1,1,'open',0],fist:['b',100,300,-1,.9,.95,'fist',0],pump:['b',84,250,-1,1,1,'fist',0],
 cheek:['h',112,268,-1,.62,1,'back',.25],chin:['h',170,300,1,.6,1.16,'fistb',-.1,44],mouth:['h',176,290,1,.6,1.12,'back',.45,44],eyes:['h',132,238,-1,.92,.95,'back',.2],wipe:['h',122,256,-1,.7,1,'fistb',.1],brow:['h',118,214,-1,1,1,'back',.35],
 chest:['b',168,336,1,.74,1.08,'back',.1],heart:['b',168,340,1,.8,1.08,'back',.1],hold:['h',154,312,1,.72,1.16,'back',-.1],hip:['b',120,402,1,.8,.75,'fistb',.5],cross:['b',188,380,1,.88,1,'flat',0],down:['b',112,480,1,1,1,'fistb',0],point:['b',66,240,-1,1,1,'open',-.1],stick:['b',55,285,-1,.68,1,'stick',-.2],crown:['h',108,178,-1,1.1,1.1,'back',.55],prop:['w',108,404,1,1,1,'back',0],punch:['b',152,322,1,.7,.62,'open',.05,44],
 rest:['h',128,276,1,1,.95,'back',.1],edge:['w',80,419,-1,1,1,'neko',0],clap:['b',176,324,1,.74,1.22,'back',.05],mic:['h',171,321,1,.6,1.1,'mic',.4,44],spec:['h',118,232,-1,.95,1,'back',.3]};
const MOODS={
 calm:{f:'eL eR omega bn',a:'sill neko'},
 go:{f:'eL eR laugh bn',p:{hy:.1,bz:-.04,eL:-.06,eR:-.06,sq:.02,hz:-.04},a:'point neko',w:[.2,4.4]},
 worry:{f:'eL eR wave bw sweat',p:{hy:-.06,hz:.12,eL:.3,eR:.3,eF:.35,bz:.03,hd:3,sq:-.015,bw:2},a:'chest chest',w:[.07,1.4],tc:-.5},
 happy:{f:'smile laugh bn',p:{hz:.14,hy:.05,eL:.08,eR:.08,bw:1.5},a:'sill neko',w:[.26,4.6],b:.6},
 sleep:{f:'shut omega bn zz',p:{y:108,hy:-.1,hz:.2,eF:.3,eL:.2,eR:.2,ah:.5},a:'fold fold',w:[.07,.8],slow:1},
 shock:{f:'round oh bn sweat ex',p:{hy:.08,sq:.055,hs:.03,eL:-.14,eR:-.14,tp:.8,al:.5,bw:5},a:'half half',w:[.05,2],tc:.2},
 angry:{f:'eL eR pout ba vein',p:{hy:-.08,eF:.8,eL:.25,eR:.25,tp:.45,bw:-2,sq:-.01},a:'hip hip',w:[.42,9]},
 shy:{f:'eL eR wave bw hot',g:[-.95,.6],p:{hz:.16,hx:-.16,hy:-.12,bx:-.6,eF:.4,eL:.3,eR:.3,hd:4,bz:.03},a:'cheek cheek',w:[.12,2.2],tc:.5},
 star:{f:'star laugh bn spark',p:{hy:.14,sq:.03,eL:-.12,eR:-.12,bw:3,al:.2},a:'fist fist',w:[.34,7],b:1},
 love:{f:'heart laugh bn hearts',p:{hz:.14,hy:.06,eL:.1,eR:.1},a:'cheek cheek',w:[.3,5],b:.7,tc:.4},
 cry:{f:'eL eR tear wave bw',p:{hy:-.14,hd:6,sq:-.03,eF:.7,eL:.45,eR:.45,bw:2,ah:.4},a:'wipe wipe',w:[.05,1.2],tc:-.6,sob:1},
 wink:{f:'wL eR laugh bn',p:{hz:.2,hy:.05,hx:.08},a:'sill cheek',w:[.24,4]},
 smug:{f:'eL eR half smirk b1',g:[.15,.25],p:{hy:.16,hz:-.1,hx:.12,bz:-.03},a:'hip chin',w:[.22,2.4]},
 dizzy:{f:'spiral wave bw sweat',p:{eF:.3,eL:.3,eR:.3,ah:.4},a:'sill sill',w:[.1,2],swirl:1},
 think:{f:'eL eR pout b1 dots',g:[.6,-.9],p:{hy:.1,hz:.13,hx:.1},a:'cross chin',w:[.13,1.8]},
 eat:{f:'smile eat bn hot',p:{hy:-.04,eL:.1,eR:.1},a:'hold hold',w:[.24,4]},
 yawn:{f:'shut yawn bn',p:{hy:.2,sq:.03,eF:.4,eL:.2,eR:.2},a:'sill mouth',w:[.1,1.2]},
 cool:{f:'cool smirk b1',p:{hy:.1,hz:-.05,bz:-.03},a:'cross cross',w:[.16,2]},
 teach:{f:'eL eR omega bn glass',p:{hy:.05,hz:-.02},a:'stick hip',w:[.15,2.4]},
 blank:{f:'dot flat bn dots',p:{ah:.25,hd:2},a:'sill sill',w:[.05,1]},
 pain:{f:'squint wave bw ex',p:{hy:-.1,hd:5,sq:-.04,eF:.85,eL:.4,eR:.4,tp:.5},a:'crown crown',w:[.3,8]},
 tease:{f:'smile tongue bn',p:{hz:.18,hx:-.08,hy:.05},a:'sill neko',w:[.28,4.4]},
 sing:{f:'smile sing bn note',p:{hy:.1},a:'half mic',w:[.26,5.2],b:1},
 ask:{f:'eL eR sing b1 q',p:{hz:.24,hy:.04,eL:-.1,eR:.35,ah:.5},a:'sill chin',w:[.16,2.6]},
 proud:{f:'shut smirk bn spark',p:{hy:.2,sq:.035,bz:-.03,eL:-.05,eR:-.05},a:'hip hip',w:[.24,3]},
 grin:{f:'eL eR grin bn',p:{hy:.04,hz:.05},a:'neko neko',w:[.28,5],b:.6},
 pout:{f:'eL eR pout ba hot',g:[-1,.2],p:{hx:-.24,hy:.02,hz:-.1,bx:-.5,eF:.55,eL:.2,eR:.2},a:'cross cross',w:[.36,7]}};
/* 動作。k＝{G 目標, R 骨架, e 淡入淡出 0～1, arm(手,姿勢,{x,y,r 前臂多轉, p 手多轉}), jump(t,高度), look(x,y), eye 閉眼, sin…} */
const ACT={
 wave:{n:'揮揮手',d:1.8,f(t,k){k.arm('R','wave',{r:.44*k.sin(t*12)});k.G.hz+=.1*k.e;k.G.bz+=.022*k.sin(t*6)*k.e}},
 flick:{n:'甩尾巴',d:1.5,f(t,k){k.R.tk+=(.04+.2*k.sin(t*11))*k.e;k.R.tk2+=(.25+1.15*k.sin(t*11-1.3))*k.e;k.G.bz+=.012*k.sin(t*14)*k.e}},
 nod:{n:'點點頭',d:1.1,f(t,k){const v=.5-.5*k.cos(t*11);k.R.qy-=.3*v*k.e;k.G.hd+=6*v*k.e;k.G.eF+=.12*v*k.e}},
 shake:{n:'搖搖頭',d:1.25,f(t,k){const v=k.sin(t*12.6)*k.e;k.R.qx+=.4*v;k.G.hz+=.1*v;k.G.bx+=.5*v;k.look(-.45*v,0)}},
 tilt:{n:'歪頭',d:1.9,f(t,k){k.G.hz+=.24*k.e*k.s;k.G.hx+=.06*k.e*k.s;k.G.bz+=.03*k.e*k.s;k.G.eL-=.12*k.e;k.G.eR+=.12*k.e}},
 hop:{n:'跳一下',d:1.35,f(t,k){k.jump(t,34);k.jump(t-.6,24);if(t<1){k.G.hy+=.06*k.e}}},
 tremble:{d:1,f(t,k){k.R.dx+=2*k.sin(t*88)*k.e;k.G.sq-=.03*k.e;k.G.tp+=.4*k.e}},
 droop:{d:1.7,f(t,k){k.G.eF+=.7*k.e;k.G.eL+=.45*k.e;k.G.eR+=.45*k.e;k.G.ah+=.8*k.e;k.G.hy-=.13*k.e;k.G.hd+=5*k.e;k.G.sq-=.02*k.e}},
 chew:{d:2.6,f(t,k){k.both('hold',{y:2*k.sin(t*25)});if(k.food)k.prop(k.food,1.3*k.sm(t,0,.18)*(t<.7?1:t<1.25?.84:t<1.8?.66:t<2.25?.44:0));k.R.dy+=1.5*k.sin(t*22)*k.e;k.R.ds-=.008*(.5+.5*k.sin(t*22))*k.e;k.R.mouthO=.5+.5*k.sin(t*25)}},
 hold:{d:2.8,f(t,k){k.both('hold',{y:1.5*k.sin(t*3)});if(k.food)k.prop(k.food,1.3*k.sm(t,0,.18)*(1-k.sm(t,2.5,2.8)));k.G.hy-=.05*k.e}},
 stretch:{n:'伸懶腰',d:3,f(t,k){const u=k.sm(t,.1,1)*(1-k.sm(t,2.05,2.4));k.both('up',{y:-10*u,x:6*u});k.G.sq+=.085*u-.05*k.sm(t,2.1,2.35)*k.e;k.G.hy+=.24*u;k.G.hz+=.07*u*k.s;k.G.bz-=.05*u*k.s;k.R.dx+=.5*k.sin(t*75)*u*k.sm(t,1,1.5);k.G.eF+=.4*u;k.eye(u>.4);k.G.tc-=.9*u}},
 dance:{n:'跳舞',d:4.6,f(t,k){const b=k.sin(t*6.8),h=k.abs(k.cos(t*6.8));k.arm('L','half',{y:-46*k.max(0,b),x:-6*b,r:.2*b});k.arm('R','half',{y:-46*k.max(0,-b),x:-6*b,r:.2*b});k.G.bz+=.085*b*k.e;k.G.hz-=.13*k.sin(t*6.8-.5)*k.e;k.G.hx+=.14*b*k.e;k.R.dy-=9*(1-h*h)*k.e;k.R.ds-=.035*h*h*k.e;k.G.tc+=.8*b*k.e}},
 wash:{n:'洗臉',d:3.9,f(t,k){k.G.hz+=.13*k.e;k.G.hy-=.06*k.e;k.eye(k.e>.5);if(t<1.1){k.arm('R','mouth',{y:6*k.sin(t*19)});k.G.hy+=.03*k.sin(t*19)}else{const u=.5-.5*k.cos((t-1.1)*4.9);k.arm('R','brow',{x:-14*u,y:-70+122*u,p:.5*u,z:1});k.G.eR+=.75*k.max(0,1-k.abs(u-.18)*3.2);k.G.eF+=.12*(1-u);k.G.hy-=.07*u}}},
 maneki:{n:'招財貓',d:2.6,f(t,k){const u=.5-.5*k.cos(t*9.8);k.arm('R','neko',{y:-20,p:-.5*u,r:.1*u});k.G.hz+=.06*k.sin(t*4.9)*k.e;k.G.hy+=.04*k.e}},
 heart:{n:'比愛心',d:2.8,f(t,k){k.both('heart',{y:-6*k.abs(k.sin(t*5))});k.prop('heart',k.sm(t,.3,.62)*(1-k.sm(t,2.3,2.6)));k.G.hz+=.12*k.sin(t*2.6)*k.e;k.R.dy-=4*k.abs(k.sin(t*5))*k.e}},
 cheer:{n:'加油',d:2.4,f(t,k){const u=k.abs(k.sin(t*7.9));k.both('pump',{y:-44*u,r:.1*u});k.R.dy-=9*u*k.e;k.R.ds+=.03*(u-.5)*k.e;k.G.hy+=.12*k.e}},
 clap:{n:'拍拍手',d:2.1,f(t,k){const u=k.abs(k.sin(t*9.5));k.both('clap',{x:-15*u});k.R.dy-=3*u*k.e;k.G.hy+=.05*k.e;k.G.hz+=.05*k.sin(t*4.7)*k.e}},
 salute:{n:'敬禮',d:2,f(t,k){k.arm('R','brow',{y:-2,x:-4});k.G.sq+=.035*k.e;k.G.hy+=.05*k.e;k.G.eL-=.1*k.e;k.G.eR-=.1*k.e}},
 bow:{n:'鞠躬',d:2.3,f(t,k){k.both('chest',{y:10});k.G.hy-=.34*k.e;k.G.hd+=22*k.e;k.G.y+=20*k.e;k.G.sq-=.04*k.e;k.G.eF+=.3*k.e;k.eye(k.e>.6)}},
 boo:{n:'躲貓貓',d:3.2,f(t,k){if(t<1.75){k.both('eyes',{});k.G.hd+=6*k.e;k.G.hy-=.1*k.e;k.eye(1);k.G.hz+=.05*k.sin(t*4)}else{k.both('half',{y:-10});k.G.hs+=.05*(1-k.sm(t,1.8,2.4));k.G.hy+=.12;k.G.tp+=.3;k.face('star');if(t<2.1)k.R.dy-=10*k.sin((t-1.75)*9)}}},
 nuzzle:{n:'蹭蹭',d:2.8,f(t,k){k.G.x-=15*k.e;k.G.bz-=.07*k.e;k.G.ho-=(6+7*k.sin(t*8.5))*k.e;k.G.hz-=(.16-.08*k.sin(t*8.5))*k.e;k.G.hx-=.18*k.e;k.G.eF+=.45*k.e;k.face('happy');k.both('cheek',{x:-2,y:6})}},
 look:{n:'左看右看',d:3,f(t,k){k.look(t<1.05?-1:t<2.2?1:0,t<2.2?.05:0,k.e);k.G.eL-=.1;k.G.eR-=.1}},
 startle:{n:'炸毛',d:1.8,f(t,k){k.once('k',()=>k.R.kick(0,-520));k.jump(t+.08,40);k.G.tp+=1.25*k.e;k.G.eL-=.12*k.e;k.G.eR-=.12*k.e;k.G.al+=.9*k.e;k.both('half',{y:-12});k.R.dx+=1.2*k.sin(t*80)*k.e}},
 doze:{n:'打瞌睡',d:4.6,f(t,k){const u=k.sm(t,.3,2.6)*(t<2.75?1:0);k.G.hy-=.3*u-.1*k.sin(t*2.2)*u;k.G.hd+=17*u;k.G.hz+=.16*u;k.G.eF+=.35*u;k.eye(t<2.75);if(t>=2.75){k.once('w',()=>k.R.kick(0,-160));k.G.hy+=.12*k.e;k.G.eL-=.12*k.e;k.G.eR-=.12*k.e;k.G.al+=.4*k.e}}},
 punch:{n:'貓拳',d:2.6,f(t,k){const i=k.floor(t/.36),u=k.sin(((t/.36)%1)*k.PI),q=i%2?'R':'L',w=t<2.16?u*u:0;for(const s of ['L','R'])k.arm(s,s===q&&w>.02?'punch':'fist',s===q&&w>.02?{y:-22*w,z:1+.5*w,w:'neko',now:1}:{y:8,w:'neko',now:1});k.G.bx+=(q==='L'?.5:-.5)*w;k.G.hy-=.04;k.G.bz+=(q==='L'?.03:-.03)*w;k.G.eF+=.25*k.e}},
 giggle:{n:'偷笑',d:2,f(t,k){k.arm('R','mouth',{});k.arm('L','chest',{});k.R.dy-=2.6*k.abs(k.sin(t*17))*k.e;k.R.ds-=.012*k.abs(k.sin(t*17))*k.e;k.G.hy-=.05*k.e;k.G.hz+=.1*k.e;k.eye(k.e>.3)}},
 sway:{n:'搖擺',d:3.6,f(t,k){k.G.bz+=.075*k.sin(t*3.6)*k.e;k.G.hz+=.12*k.sin(t*3.6-.55)*k.e;k.G.hx+=.08*k.sin(t*3.6)*k.e;k.R.dy-=3*k.abs(k.sin(t*3.6))*k.e}},
 loaf:{n:'趴下來',d:5,f(t,k){k.G.y+=104*k.e;k.both('fold',{});k.G.hy+=.05*k.e;k.G.hz+=.12*k.s*k.e;k.G.tc+=.4*k.e;k.G.eL+=.06*k.sin(t*2);k.slow()}},
 leap:{n:'大跳',d:1.7,f(t,k){k.jump(t,66,.2,.52);if(t<.85)k.both('up',{});else k.both('half',{});k.G.hy+=.1*k.e;k.G.tc-=.6*k.e}},
 ears:{n:'動耳朵',d:1.7,f(t,k){k.G.eL+=.42*k.sin(t*15)*k.e;k.G.eR+=.42*k.sin(t*15+2.2)*k.e;k.G.eF+=.2*k.e;k.G.hy+=.04*k.e}},
 comb:{n:'順頭髮',d:3,f(t,k){const u=.5-.5*k.cos(t*4.2);k.arm('R','cheek',{x:-20+4*u,y:-20+44*u,p:.35*u});k.G.hz+=.16*k.e;k.G.hx+=.1*k.e;k.look(.7,.7,k.e);k.once('a'+k.floor(t/.5),()=>k.R.brush(290,240+60*u,16,44))}},
 specs:{n:'推眼鏡',d:1.7,f(t,k){k.arm('R','spec',{y:-4*k.sm(t,.5,.7)});k.G.hy+=.1*k.sm(t,.5,.75)*k.e;k.G.hz-=.04*k.e}},
 scratch:{n:'抓抓耳朵',d:2,f(t,k){k.arm('R','brow',{y:-46+16*k.sin(t*27),x:-16,p:.4*k.sin(t*27)});k.G.hz+=.22*k.e;k.G.eR+=(.35+.16*k.sin(t*30))*k.e;k.G.hy-=.06*k.e;k.eye(k.e>.5);k.R.dx+=.7*k.sin(t*30)*k.e}},
 sneeze:{n:'打噴嚏',d:2.3,f(t,k){if(t<1.05){const u=k.sm(t,0,.95);k.G.hy+=.24*u;k.G.sq+=.04*u;k.G.eF+=.3*u;k.eye(u>.5);k.R.dx+=.8*k.sin(t*50)*u}else{k.once('s',()=>k.R.kick(0,-420));const u=1-k.sm(t,1.35,2.1);k.G.hy-=.42*u;k.G.hd+=14*u;k.G.sq-=.09*u;k.both('mouth',{});k.eye(u>.4);k.G.tp+=.7*u}}},
 grab:{n:'抓東西',d:2.6,f(t,k){k.look(-.6,-1,k.e);const u=k.sm(t,.35,.85);k.arm('L','up',{x:22*k.sin(t*4),y:-16*u+(t>1.15&&t<1.4?22:0),w:t>1.2?'fist':'open'});k.G.hy+=.14*k.e;k.G.sq+=.03*u*k.e;if(t>1.55)k.look(-.7,-.2,1)}},
 melt:{n:'融化',d:4,f(t,k){k.G.y+=74*k.e;k.G.sq-=.12*k.e;k.G.hz+=.1*k.s*k.e;k.G.eF+=.75*k.e;k.G.ah+=1*k.e;k.both('fold',{});k.G.hs-=.06*k.e;k.eye(k.e>.6);k.slow()}},
 ppoint:{n:'指上面',d:2.2,f(t,k){k.arm('L','point',{y:-9*k.abs(k.sin(t*6))});k.look(-.7,-.8,k.e);k.G.sq+=.02*k.e}}};
/* 沒人理她時自己做的小動作：半分鐘到一分多鐘一次，表情不變，以小的為主（2026/12/25 照使用者的意思減少：大部分時間就是呼吸、眨眼、微笑） */
const FID=[['tilt',4],['ears',4],['flick',3],['look',3],['nod',2],['sway',2],['comb',1],['maneki',1],['scratch',.8],['wash',.8],['stretch',.6],['doze',0],['grab',0]];
function catMake(cv,opt={}){
  const only=!!opt.head,R=KR.make(cv,opt),{P,G,L,g,arm:A}=R,{cl,sm,mix,PK}=KR,{sin,cos,abs,min,max,floor,random:rand,PI,hypot}=Math,HMx={m:KR.HM};let outfit=null;
  if(!only){L.hairB=R.load(HAIRB);L.neck=R.load(NECK);L.choke=R.load(CHOKE);L.bell=R.load(BELLG);L.signs=R.load(SIGNS)}else KR.build(DEFS);L.ears=R.load(DEFS+EARS,HMx);L.face=R.load(FACES,HMx);L.lid=R.load(LIDS,{...HMx,b:'h',z:.97});L.sides=R.load(SIDES);L.locks=R.load(LOCKS);{const m=KR.build(`<path d="${LKO}"/><path d="${LKO}" transform="${MR}"/>`);for(const o of L.locks)o.main=!!o.fill&&!o.st&&m.some(q=>q.bb.every((v,i)=>abs(v-o.bb[i])<.5)&&q.c.length===o.c.length)}L.bangs=R.load(BANGS,HMx);L.front=R.load(FRONT,HMx);
  const paws={};if(!only)for(const k in PAWS)for(const s of ['L','R'])paws[k+s]=R.load(PAWS[k],{b:'p'+s});
  const one=(d,b)=>R.load(`<path d="${d}"/>`,{b})[0],torso=only?null:one(TP,'b');R.clip.T=torso;
  const props={};if(!only)for(const k in PROPS)props[k]=R.load(DEFS+PROPS[k].g,{b:'o'});
  /* ---- 狀態 ---- */
  let t=0,md='calm',fc='calm',pend=null,bl={t:0,next:2,n:1},shut=0,act=null,look=null,ptr=null,gz={x:0,y:0,next:1},talk=0,gust={t:0,a:0,next:6},nextF=20,nextT=6,tw=0,pk=0,pr={};
  R.paw={L:'flat',R:'neko'};const pw={L:{n:'flat'},R:{n:'neko'}},side={};R.mood=()=>md;
  const M=k=>MOODS[k]||MOODS.calm,setF=k=>{fc=k;R.feat(M(k).f.split(' '));R.closed=/omega|flat|wave|smirk|pout|eat/.test(M(k).f)};setF('calm');
  const DQ=['dx','dy','ds','tk','tk2','qx','qy'];let cut=0,rs=DQ.map(()=>0),ro=rs;   // 動作換到一半：跳的高度不會突然歸零，用零點幾秒收掉
  R.setMood=k=>{if(!MOODS[k])k='calm';if(k!==md){md=k;cut=1;if(R.still)setF(k);else{pend=k;if(!bl.t)bl.t=1e-4}}};
  R.setAct=(k,o)=>{const a=ACT[k];if(!a)return;act={a,k,t:0,s:rand()<.5?-1:1,one:{},...o};cut=1;R.pop=1};R.acting=()=>act?.k||'';
  R.kick=(vx,vy)=>{if(R.soft){vx*=.3;vy*=.3}for(const n of R.nodes)if(n.pa||n.lag){const w=n.pa?1:.6;n.vx+=vx*w*(.6+rand()*.8)+(n.x-200)*(abs(vy)*.006);n.vy+=vy*w*(.5+rand()*.7)}};
  R.talk=on=>talk=on?1:0;R.lookAt=(x,y,h)=>{ptr=x==null?null:{x,y,t,hold:h}};R.peek=on=>{pk=on?1:0};
  /* ---- 抓著拉：z＝哪裡，(x,y)＝滑鼠或手指（圖的座標） ---- */
  let gb=null,gp=null;R.grab=(z,x,y)=>{gb={z,x0:x,y0:y,x,y,s:x<R.info().NX?'L':'R'};if(z==='cheek'){gp={x:gb.s==='L'?144:256,y:224,r:74,hold:1,dx:0,dy:0,X:0,Y:0,t:0};R.pokes.push(gp)}};
  R.pull=(x,y)=>{if(!gb)return;gb.x=x;gb.y=y;if(gp){const q=R.info().roll,a=x-gb.x0,b=y-gb.y0,l=hypot(a,b)||1,m=min(l,40+(l>40?(l-40)*.15:0),58)/l,X=a*m,Y=b*m;gp.X=X*cos(q)+Y*sin(q);gp.Y=Y*cos(q)-X*sin(q)}};
  R.drop=()=>{if(gp){gp.hold=0;gp.t=0;gp.X=gp.dx;gp.Y=gp.dy;gp=null}gb=null};R.held=()=>gb?.z||'';
  /* 點一下：軟軟地凹下去再彈回來 */
  R.poke=(z,x,y)=>{const h=(a,b,c,d,r=46)=>R.pokes.push({x:a,y:b,r,X:c,Y:d,dx:0,dy:0,t:0}),I=R.info(),L_=x<I.NX;if(z==='cheek')h(L_?146:254,226,L_?9:-9,-3,50);else if(z==='nose'){h(200,232,0,5,40);P.hy-=.04}else if(z==='chin')h(200,266,0,-6,44);else if(z==='pat'){P.hs-=.035;P.hd+=4;R.brush(x,y,0,60)}else if(z==='bell'&&R.N.BE){R.N.BE.vx+=(L_?1:-1)*420}else if(z==='ear'){const n=L_?R.N.EL:R.N.ER;n.vx+=(L_?-1:1)*620}else if(z==='aho')R.N.AH.vx+=(rand()<.5?-1:1)*620;else if(z==='hat'){R.N.HT.vy+=170}else R.brush(x,y,(rand()-.5)*200,-70)};
  /* 摸到哪裡 */
  R.zone=(x,y)=>{const I=R.info(),d=(a,b)=>hypot(x-a,y-b),px=(x-KR.VX)*R.K,py=(y-KR.VY)*R.K,hit=o=>{R.trace(o);return g.isPointInPath(px,py)},big=l=>l.some(o=>o.fill&&(!o.f||R.has(o.f))&&hit(o));let q;
    if(!only)for(const s of ['R','L']){const j=R.J[s];if(d(j.wx+24*j.pc,j.wy+24*j.ps)<27)return'paw'}
    if(earO&&big(L.earsN))return'ear';if(L.hat.length&&outfit&&(big(L.hat)||big(L.hatF)))return'hat';const n=R.N.AH;if(!hideA&&d((n.px+R.H(204,73)[0])/2,(n.py+R.H(204,73)[1])/2)<17)return'aho';
    q=R.H(200,230);if(d(...q)<12)return'nose';q=R.H(200,268);if(d(...q)<15)return'chin';if(R.N.BE){const [a,b]=R.B(200,293);if(d(a,b)<15)return'bell'}
    for(const a of [144,256]){q=R.H(a,226);if(d(...q)<21)return'cheek'}if(big(L.earsN||L.ears))return'ear';if(big(L.locks))return y<I.NY-40?'pat':'hair';if(big(L.bangs))return'pat';if(hit(L.face[0]))return'cheek';if(only)return'pat';
    if(['T','UL','UR','FL','FR'].some(k=>hit(R.clip[k])))return'body';if(R.TN.some((n,i)=>i&&d(n.x,n.y)<23))return'tail';if(big(L.hairB))return y<150?'pat':'hair';return''};
  /* ---- 手：目標位置 → 兩根骨頭的角度 ---- */
  const aim=(s,name,o={})=>{const q=ARMS[name]||ARMS.sill,m=s==='R'?-1:1;let x=(m<0?400-q[1]:q[1])+(o.x||0)*m,y=q[2]+(o.y||0);if(q[0]==='b')[x,y]=R.B(x,y);else if(q[0]==='h')[x,y]=R.H(x,y,52);else x+=P.x*.15;
    const a=A[s];a.gl=[q[4],q[5]];a.g=R.ik(s,x,y,q[3],a.gl);a.g[1]+=(o.r||0)*m;const w=o.w||q[6];if(pw[s].n!==w)pw[s].n=w;G['p'+s]=q[7]+(o.p||0);a.cg=q[8]||22.6;G['s'+s]=(o.z||1)*(R.paw[s]!==w?.5:1);if(o.now)P['s'+s]=G['s'+s];if(R.paw[s]!==w&&(P['s'+s]<.72||R.still))R.paw[s]=w};
  const env=(u,d)=>min(sm(u,0,min(.22,d*.2)),1-sm(u,d-min(.34,d*.25),d));
  const jump=(u,h,c=.13,a=.37)=>{if(u<=0)return;if(u<c)R.ds-=.1*sin(u/c*PI/2);else if(u<c+a){const v=(u-c)/a;R.dy-=h*4*v*(1-v);R.ds+=.075*sin(v*PI)-.1*(1-min(1,v*5))}else{const v=u-c-a;R.ds-=.15*Math.exp(-v*9)*sin(v*23)}};
  /* ---- 每一格 ---- */
  R.frame=dt=>{dt=min(dt,.05);t+=dt;const m=M(md),p=m.p||{},slow=m.slow||act?.slow;for(const k in PK)G[k]=PK[k]+(p[k]||0);for(const c of DQ)R[c]=0;shut=0;let lx=0,ly=0,la=null,forced=null;pr={};
    // 呼吸、重心慢慢換腳、風
    R.phB=(R.phB||0)+dt*(slow?1.25:md==='shock'||m.b===1?2.6:1.75);const ph=R.phB,br=sin(ph)+.22*sin(2*ph-.7);R.br=br*(slow?1.35:1);G.hd-=br*.9;
    const sw=sin(t*.86)*.6+sin(t*.37+1)*.4,li=slow?.3:1;G.bz+=sw*.024*li;G.x+=sw*2.2*li;G.hz+=(-sw*.03+sin(t*.53+2)*.016)*li;G.hy+=sin(t*.71)*.014*li;
    if(m.b){const b=sin(t*(m.b===1?9.2:5.4));R.dy-=(m.b===1?4.4:2.6)*b*b;G.hz+=.035*sin(t*(m.b===1?4.6:2.7))}
    if(m.swirl){G.ho+=9*cos(t*4.4);G.hd+=5*sin(t*4.4);G.hz+=.12*sin(t*4.4)}if(m.sob){R.dy-=2.2*max(0,sin(t*7))*(sin(t*.9)>0?1:.2)}
    if(t>gust.next){gust.t=t;gust.a=(.6+rand()*.9)*(rand()<.5?-1:1);gust.next=t+9+rand()*14}const gu=t-gust.t<3.2?gust.a*sin((t-gust.t)/3.2*PI)**2:0;R.wind=(sin(t*.7)*.5+sin(t*1.63+2)*.3+sin(t*2.9)*.14)*.62+gu*2.3;
    // 看哪裡：滑鼠優先，沒有就自己到處看
    if(ptr&&t-ptr.t<(ptr.hold||5)){const I=R.info();lx=cl((ptr.x-I.NX)/150,-1,1);ly=cl((ptr.y-(I.NY-70))/130,-1,1)}else{if(t>gz.next){const a=rand();[gz.x,gz.y]=a<.6?[(rand()-.5)*.24,(rand()-.5)*.16]:a<.72?[-.6,-.25]:a<.81?[-.5,.22]:a<.92?[.58,(rand()-.5)*.6]:[(rand()-.5)*.9,-.5];gz.next=t+1.8+rand()*4;if(rand()<.3&&!bl.t)bl.t=1e-4}lx=gz.x*(slow?0:1);ly=gz.y*(slow?0:1)}
    // 動作
    const k={G,R,sin,cos,abs,max,min,floor,sm,PI,s:1,e:1,arm:(s,n,o)=>{side[s]=[n,o]},both:(n,o)=>{side.L=[n,o];side.R=[n,o]},jump,look:(x,y,w=1)=>{la=[x,y,w]},eye:v=>{if(v)shut=1},face:f=>forced=f,prop:(n,z)=>pr[n]=z,once:(n,f)=>{if(!act.one[n]){act.one[n]=1;f()}},slow:()=>{act.slow=1}};
    const [aL,aR]=(m.a||'sill neko').split(' ');side.L=[aL];side.R=[aR];if(pk){side.L=['edge'];side.R=['edge'];G.y=182;G.hy=.02;G.eF=PK.eF;for(const q of ['hs','hd','sq'])G[q]=0}
    if(act){act.t+=dt;if(act.t>=act.a.d)act=null;else{k.s=act.s;k.food=act.food;k.e=env(act.t,act.a.d);act.a.f(act.t,k)}}
    {const q=DQ.map(c=>R[c]);if(cut){cut=0;rs=ro.map((v,i)=>v-q[i])}ro=q.map((v,i)=>v+rs[i]);const w=Math.exp(-dt*13);rs=rs.map(v=>v*w);DQ.forEach((c,i)=>R[c]=ro[i])}
    if(R.soft){R.dx*=.2;R.dy*=.25;R.ds*=.4;R.qx*=.6;R.qy*=.7;R.tk*=.5;R.tk2*=.5;R.wind*=.5}   // 輕輕動：不跳、不晃，其他照做
    if(la){lx=mix(lx,la[0],la[2]);ly=mix(ly,la[1],la[2])}const av=m.g&&!la;if(av){const f=(md==='shy'||md==='pout')&&ptr&&t-ptr.t<4&&lx<-.15?-1:1;G.gx=m.g[0]*f;G.gy=m.g[1];if(f<0){G.hx=-G.hx;G.bx=-G.bx}lx*=.25;ly*=.25}else{G.gx=lx;G.gy=ly}
    G.hx+=lx*.24;G.hy-=ly*.15;G.bx+=lx*.6;G.bz+=lx*.018;G.hz+=lx*.03;G.eL-=lx*.05;G.eR+=lx*.05;
    if(talk){const v=sin(t*23)*.5+sin(t*14.3+1)*.5;R.mouth=max(0,R.mouth+(max(0,.25+.75*v)-R.mouth)*min(1,dt*30));G.hy+=.022*sin(t*7.4);G.hd-=.8*max(0,v)}else R.mouth*=max(0,1-dt*16);
    if(!/^(chew)$/.test(act?.k||''))R.mouthO=talk?.35+.65*R.mouth:R.mouthO+(1-R.mouthO)*min(1,dt*12);
    // 眨眼；換表情在閉眼的那一瞬間換
    if(!bl.t&&t>bl.next&&!shut)bl.t=1e-4;let b=0;if(bl.t){bl.t+=dt;const u=bl.t;b=u<.075?sm(u,0,.075):u<.11?1:1-sm(u,.11,.23);if(u>=.075&&pend){setF(pend);pend=null}if(u>.23){bl.t=0;bl.n--;if(bl.n>0)bl.next=t+.07;else{bl.next=t+1.9+rand()*4.2;bl.n=rand()<.16?2:1}}}
    const want=forced||(md);if(!pend&&fc!==want)setF(want);R.sh=(R.sh||0)+((shut?1:0)-(R.sh||0))*min(1,dt*20);const z=max(b,R.sh>.5?sm(R.sh,.4,.85):0);R.blink=[z,z];
    if(gb){const I=R.info();if(gb.z==='pat'||gb.z==='chin'){lx=cl((gb.x-I.NX)/90,-1,1);G.hz+=.16*lx;G.hx+=.1*lx;G.ho+=5*lx;G.eF+=.3;shut=1}else if(gb.z==='aho'){const [a,b]=R.H(204,73);G.ah=cl(Math.atan2(gb.x-a,b-gb.y)-I.roll,-1.7,1.7);G.al=cl(hypot(gb.x-a,gb.y-b)/42-1,-.3,1.5)}else if(gb.z==='ear'){const [a,b]=R.H(gb.s==='L'?144:256,112),q=cl(Math.atan2(gb.x-a,b-gb.y)-I.roll,-1.5,1.5);if(gb.s==='L')G.eL=-q-.35;else G.eR=q-.35}else if(gb.z==='cheek'){G.hx+=cl((gb.x-gb.x0)*.002,-.12,.12);G.hz+=cl((gb.x-gb.x0)*.0016,-.1,.1)}else if(gb.z==='tail'){G.hx-=.2;G.gx=-.9;G.gy=.6;G.bz-=.02}}
    if(!only){for(const s of ['L','R']){aim(s,...side[s]);const a=A[s];a.cr=a.cr==null?a.cg:a.cr+(a.cg-a.cr)*min(1,dt*9)}if(gb?.z==='paw'){const a=A[gb.s];a.gl=[1.05,1.05];a.g=R.ik(gb.s,gb.x,gb.y+12,-1,a.gl);if(pw[gb.s].n!=='open')pw[gb.s].n=R.paw[gb.s]='open'}}R.order=/cross/.test(side.L[0]+side.R[0])?['R','L']:['L','R'];
    // 尾巴
    const [ta,ts]=m.w||[.13,2.1];tw+=dt*ts;R.tw=tw;R.tamp=ta;G.tc+=m.tc||0;R.pop=max(0,R.pop-dt*3.2);
    let n=min(8,Math.max(1,Math.round(dt*120)));for(let i=0;i<n;i++){R.step(dt/n);if(gb?.z==='tail'){const N=R.TN,b=N[0],l=hypot(gb.x-b.x,gb.y-b.y)||1,m=min(1,200/l),X=b.x+(gb.x-b.x)*m,Y=b.y+(gb.y-b.y)*m;for(let j=4;j<9;j++){const w=(j-3)/6*.34;N[j].x+=(mix(b.x,X,j/8)-N[j].x)*w;N[j].y+=(mix(b.y,Y,j/8)-N[j].y)*w;N[j].vx*=.9;N[j].vy*=.9}}}
    if(t>nextT){nextT=t+7+rand()*12;const s=R.paw.L==='flat'?'L':R.paw.R==='flat'?'R':'';if(s&&!act&&!slow)A[s].tap=.9+rand()*1.1}   // 手閒著的時候敲敲窗台
    // 自己做小動作
    if(R.idle&&!act&&!pk&&t>nextF){nextF=t+30+rand()*45;const l=FID.map(([n,w])=>[n,R.idle[n]??w]),s=l.reduce((a,q)=>a+q[1],0);let u=rand()*s;for(const [n,w] of l)if((u-=w)<0){if(['calm','happy','sing','proud','smug','grin'].includes(md))R.setAct(n);break}}};
  /* ---- 衣服 ---- */
  let hideA=0,earO=false;L.bangsN=L.bangs.filter(o=>o.b!=='a');R.wear=(o,W={})=>{outfit=o;hideA=W.a;const v=SLV[o.sl||'n'];for(const s of ['L','R']){R.clip['U'+s]=one(v.u,'u'+s);R.clip['F'+s]=one(v.f,'f'+s);R.clip['K'+s]=one(v.k,'f'+s);L['up'+s]=o.up?R.load(`<g clip-path="url(#U)">${o.up()}</g>`,{b:'u'+s}):[];L['fo'+s]=o.fo?R.load(`<g clip-path="url(#F)">${o.fo()}</g>`,{b:'f'+s}):[]}
    for(let i=R.nodes.length;i--;)if(R.nodes[i].dg)R.nodes.splice(i,1);R.dg={};L.body=R.load(`<g clip-path="url(#T)">${o.body?.()||''}</g>`);L.over=R.load(o.over?.()||'');L.cback=R.load(o.back?.()||'');const hq={...HMx,b:W.h===1?'h':'t',z:W.h===1?1.1:W.h===2?.2:1},hl=s=>s?R.load(s,hq):[];
    // 帽子：b 後面那一層（畫在頭髮後面）、g 主體、f 前面（帽簷）；o＝耳朵從帽子的洞穿出來（洞裡的顏色）；ears＝換掉耳朵的圖
    earO=!!W.o;L.hatB=hl(W.b);L.hat=hl((W.g||'')+(W.o&&W.o!=='-'?holes(W.o):''));L.hatF=hl((W.o&&W.o!=='-'?HOLEL:'')+(W.f||''));L.earsN=W.ears?R.load(W.ears,HMx):L.ears;L.earC=earO?R.load(EARC,HMx):[];
    R.hc=null;const b=L.hat.filter(o=>o.b==='t').map(o=>o.bb);if(b.length&&!W.h){const a=min(...b.map(q=>q[0])),c=max(...b.map(q=>q[2])),y=(min(...b.map(q=>q[1]))+max(...b.map(q=>q[3])))/2,x=(a+c)/2;if(c-a<95&&abs(x-200)>25)R.hc={x,z:R.Z(x,min(y,110))+6}}};
  /* ---- 畫 ---- */
  const X=v=>(v-KR.VX)*R.K,Y=v=>(v-KR.VY)*R.K;
  const cloth=c=>{const y=(P.y+R.dy)*.8,q=g.createLinearGradient(0,Y(292+y),0,Y(436+y));q.addColorStop(0,c[0]);q.addColorStop(1,c[1]);return q};
  const fill=(o,c)=>{R.trace(o);g.globalAlpha=1;g.fillStyle=c;g.fill()},line=(o,w,c=LN)=>{R.trace(o);g.globalAlpha=1;g.lineWidth=w*R.K;g.strokeStyle=c;g.lineJoin='round';g.stroke()},calc=o=>R.bones[o.b].run(o);
  function arm(s,c){const f=R.clip['F'+s],u=R.clip['U'+s],k=R.clip['K'+s],j=R.J[s],w=R.paw[s],late=w==='neko';calc(f);calc(k);const ring=r=>{g.beginPath();g.arc(X(j.ex),Y(j.ey),r*R.K,0,7);g.clip()},cr=R.arm[s].cr||22.6;
    if(cr>23){g.save();ring(cr);line(u,4.8);fill(u,c);R.run(L['up'+s]);R.trace(u);g.clip();R.run(L.locks);g.restore()}   // 上臂在胸前：先畫上臂，頭髮垂在上臂前面，最後才是前臂和手
    line(f,4.8);fill(f,c);R.run(L['fo'+s]);g.save();ring(SLV[outfit.sl||'n'].r||22.6);fill(u,c);R.run(L['up'+s]);g.restore();
    const cuff=()=>{line(k,4.4);fill(k,outfit.c[3])};if(late)cuff();R.run(paws[w+s]);if(!late)cuff()}
  // 瀏海落在側髮上的影子（前後兩層才分得開）
  const bangSh=()=>{const b=L.bangs[0];calc(b);for(const o of L.locks)if(o.main){calc(o);g.save();R.trace(o);g.clip();g.setTransform(1,0,0,1,2*R.K,8*R.K);R.trace(b);g.globalAlpha=.16;g.fillStyle='#4a2440';g.fill();g.restore()}};
  // 帽子落在頭髮上的影子（data-k="M" 的那幾塊）
  const hatSh=()=>{const l=[...L.hat,...L.hatF].filter(o=>o.k==='M');if(!l.length)return;l.forEach(calc);for(const h of [L.bangs[0],...L.locks.filter(o=>o.main)]){g.save();R.trace(h);g.clip();g.setTransform(1,0,0,1,1.5*R.K,8*R.K);g.globalAlpha=.2;g.fillStyle='#4a2440';for(const o of l){R.trace(o);g.fill()}g.restore()}};
  // 耳朵從帽子的洞穿出來：只畫洞上面的部分
  const earsUp=()=>{for(const c of L.earC){calc(c);g.save();R.trace(c);g.clip();R.run(L.earsN.filter(o=>o.k===c.k));g.restore()}};
  R.draw=()=>{R.clear();if(only){g.save();g.beginPath();g.moveTo(X(20),Y(-96));g.lineTo(X(380),Y(-96));g.lineTo(X(380),Y(168));g.lineTo(X(320),Y(168));g.ellipse(X(200),Y(168),120*R.K,114*R.K,0,0,PI);g.lineTo(X(20),Y(168));g.closePath();g.clip();for(const k of ['sides','ears','face'])R.run(L[k]);R.blinkRun();R.run(L.locks);bangSh();for(const k of ['bangs','front'])R.run(L[k]);g.restore();return}const c0=cloth(outfit.c),c=outfit.sc?cloth(outfit.sc):c0,uL=R.clip.UL,uR=R.clip.UR,all=[torso,uL,uR];
    R.run(L.hatB);R.run(L.hairB);R.run(L.cback);R.tail(KTAIL);R.run(L.neck);all.forEach(calc);all.forEach(o=>line(o,4.8));fill(uL,c);fill(uR,c);if(outfit.sc)line(torso,2.4);fill(torso,c0);
    R.run(L.body);R.run(L.upL);R.run(L.upR);
    // 頭髮落在衣服上的影子
    g.save();R.trace(torso);g.clip();g.setTransform(1,0,0,1,5*R.K,9*R.K);g.globalAlpha=.17;g.fillStyle='#4a2440';for(const o of L.locks)if(o.fill){calc(o);R.trace(o);g.fill()}g.restore();
    R.run(L.over);R.run(L.choke);R.run(L.bell);R.run(L.sides);if(!earO)R.run(L.earsN);R.run(L.face);R.blinkRun();R.run(L.locks);bangSh();for(const o of [hideA?L.bangsN:L.bangs])R.run(o);hatSh();R.run(L.hat);if(earO)earsUp();R.run(L.hatF);R.run(L.front);
    for(const n in pr)if(pr[n]>.02&&!PROPS[n].top)prop(n,pr[n]);
    for(const s of R.order||['L','R'])arm(s,c);for(const n in pr)if(pr[n]>.02&&PROPS[n].top)prop(n,pr[n]);if(R.tint){g.globalCompositeOperation='source-atop';g.globalAlpha=1;const q=g.createLinearGradient(0,Y(20),0,Y(420));q.addColorStop(0,R.tint[0]);q.addColorStop(1,R.tint[1]);g.fillStyle=q;g.fillRect(0,0,cv.width,cv.height);g.globalCompositeOperation='source-over'}R.run(L.signs)};
  /* 手上拿的東西：畫在兩隻手中間 */
  function prop(n,z){const q=PROPS[n],a=R.J.L,b=R.J.R,x=(a.wx+b.wx)/2+(q.x||0),y=(a.wy+b.wy)/2+(q.y??-34);for(const o of props[n]){for(let i=0;i<o.p.length;i+=2){o.q[i]=X(x+o.p[i]*z);o.q[i+1]=Y(y+o.p[i+1]*z)}R.paint(o)}R.unclip()}
  /* 不能動的裝置：把姿勢算到穩定，只畫一張 */
  R.snap=()=>{for(let i=0;i<100;i++)R.frame(1/60);R.draw()};R.shift=(x,y)=>{for(const n of R.nodes)if(n.pa||n.lag){n.px+=x;n.py+=y}for(const n of R.TN){n.x+=x*.6;n.y+=y*.6}};
  L.hat=L.hat||[];L.hatF=L.hatF||[];L.earsN=L.earsN||L.ears;if(!only&&opt.wear)R.wear(...opt.wear);
  return R}
