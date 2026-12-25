const fs=require('fs'),{chromium}=require('playwright');
const [,,page,cases]=process.argv;
(async()=>{
  let h=fs.readFileSync(page,'utf8'); const i=h.lastIndexOf('}\n</script>'); if(i<0)throw Error('no hook');
  const hook=`window.__T={set(s,c){for(const k in s)S[k]=s[k];CAPS.TW=c},q(){const b=flat2();return{b,g:dayStat(S.gap10),n:dayStat(S.night),og:dayOff(S.gap10),on:dayOff(S.night)}}}\n`;
  const f=process.env.OUT+'/cmp.html'; fs.writeFileSync(f,h.slice(0,i)+hook+h.slice(i));
  const b=await chromium.launch(),p=await b.newPage(),errs=[]; p.on('pageerror',e=>errs.push(String(e)));
  await p.goto('file://'+f); await p.waitForFunction(()=>window.__T);
  const C=JSON.parse(fs.readFileSync(cases)); let bad=0,ex=[];
  for(let j=0;j<C.length;j+=250){const part=C.slice(j,j+250);
    const R=await p.evaluate(cs=>cs.map(c=>{__T.set(c.sig,c.cap);return __T.q()}),part);
    R.forEach((r,k)=>{const c=part[k],e=(x,y)=>Math.abs(x-y)<=6e-5; const ok=r.b.n===c.b.n&&e(r.b.cum,c.b.cum)&&e(r.b.dd,c.b.dd)&&e(r.b.md,c.b.maxDD)&&r.b.stop===c.b.stop&&JSON.stringify(r.g)===JSON.stringify(c.own[0])&&JSON.stringify(r.n)===JSON.stringify(c.own[1])
      &&!!r.og===(c.own[0].stop||c.b.stop)&&!!r.on===(c.own[1].stop||c.b.stop); if(!ok){bad++;if(ex.length<3)ex.push([c.cap,c.sig.tx.atr,r.b,c.b,r.og,r.on,c.own.map(o=>o.stop)])}})}
  console.log(C.length,'組，不一樣的',bad,'；頁面錯誤',errs.length,errs.slice(0,2)); ex.forEach(x=>console.log(JSON.stringify(x)));
  await b.close();
})();
