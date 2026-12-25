// Kiểm thử độc lập các phép tính của nền tảng bằng ca giả lập (không dùng số liệu doanh nghiệp).
// Chạy: python3 -m http.server 8765 trong thư mục gốc, rồi node tests/kiem-thu-doc-lap.js [đường dẫn JSON ra]
// Kết quả web được ghi ra JSON; tests/kiem-thu-doc-lap.py tính lại bằng công thức gốc và so sánh.
const {chromium}=require('playwright');
const OUT=process.argv[2]||'kiem-thu-ket-qua.json';
const M12=(o)=>Array.from({length:12},()=>Object.assign({},o));
(async()=>{
const b=await chromium.launch();const c=await b.newContext({viewport:{width:1400,height:900}});
await c.addInitScript(()=>{try{localStorage.clear();localStorage.setItem('ct.mode','"int"');localStorage.setItem('ct.lang','"vi"')}catch(e){}});
const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto(process.env.URL||'http://localhost:8766/index.html');await p.waitForTimeout(1800);
if(await p.$('#wGo'))await p.click('#wGo');await p.waitForTimeout(300);
const hb=await p.$('#splashHost button[data-v=home]');if(hb)await hb.click();await p.waitForTimeout(400);
const out={errs};

// Ca A, B, C: gọi đúng hàm tính của trang (kCalc, kSources, kUncTot, kFlags, kCbamSplit) với số liệu giả lập
out.calc=await p.evaluate(()=>{
  const pick=f=>DATA.assets.filter(f).sort((a,b)=>b.e-a.e)[0];
  const cem=pick(a=>a.s==='cement'),stl=pick(a=>a.s==='iron-and-steel'&&/BF\/BOF/.test(a.t)),pwr=pick(a=>a.s==='electricity-generation'&&/coal/.test(a.t));
  const M=o=>Array.from({length:12},()=>Object.assign({},o));
  const caseA={rows:M({clinker:80000,cem:100000,bituminous:9000,fo:150,buy:9000}),x:{steam:{q:10000,ef:0.07},mob:{diesel:20000},ref:[{gas:'R-410A',kg:50}]}};
  const caseB={rows:M({bof:200000,bituminous:30000,buy:30000}),x:{}};
  const rowsC=M({bituminous:150000,gen:300000,buy:1500});rowsC[3].bituminous=Math.round(150000*1.45);rowsC[8].bituminous=150;
  const caseC={rows:rowsC,x:{}};
  const run=(a,cs)=>{const R=kCalc(a,cs.rows,cs.x);const fl=kFlags(a,cs.rows,R);
    return {id:a.id,s:a.s,n:a.n,s1:R.s1,s2:R.s2,prod:R.prod,src:R.src.map(s=>({id:s.id,cat:s.cat,scope:s.scope,co2:s.co2,ch4:s.ch4,n2o:s.n2o,oth:s.oth,e:s.e,u:s.u})),
      u1:kUncTot(R.src,1),u2:kUncTot(R.src,2),uAll:kUncTot(R.src),flags:fl.map(f=>[f[0],f[2]]),hr:R.months.map(m=>m.hr),
      split:a.s==='electricity-generation'?null:(()=>{const z=kCbamSplit(a,R);return {dir:z.dir,ind:z.ind,rows:z.rows.map(r=>({lab:r.lab,cb:r.cb,val:r.val}))};})()};};
  const r={gwp:S.gwp,grid:S.grid,A:run(cem,caseA),B:run(stl,caseB),C:run(pwr,caseC)};
  const g0=S.gwp;S.gwp='AR6';r.A_AR6=run(cem,caseA);S.gwp=g0;
  return r;});

// Ca A qua giao diện: nhập số liệu ở trang Kiểm kê, bấm chuyển sang CBAM, đọc bảng chi phí
await p.click('nav.tabs [data-v=inventory]');await p.waitForTimeout(700);
await p.evaluate(id=>{const s=document.getElementById('kFac');s.value=id;s.dispatchEvent(new Event('change',{bubbles:true}));},out.calc.A.id);await p.waitForTimeout(400);
await p.evaluate(()=>{const s=document.getElementById('kYear');s.value='2025';s.dispatchEvent(new Event('change',{bubbles:true}));});await p.waitForTimeout(300);
await p.evaluate(()=>{const M=o=>Array.from({length:12},()=>Object.assign({},o));kSave(M({clinker:80000,cem:100000,bituminous:9000,fo:150,buy:9000}),'test','ca A');kSetX('steam.q',10000);kSetX('steam.ef',0.07);kSetX('mob.diesel',20000);const x=kX();x.ref=[{gas:'R-410A',kg:50}];kPatch({x},'test','ca A');kTable();kCompute();});
await p.waitForTimeout(400);
out.uiInv=await p.evaluate(()=>({s1:INV.last.R.s1,s2:INV.last.R.s2}));
await p.click('#kToCbam');await p.waitForTimeout(800);
await p.fill('#bVol','10000');await p.dispatchEvent('#bVol','input');await p.waitForTimeout(300);
const readTbl=()=>p.evaluate(()=>({dir:+document.getElementById('bDir').value,elec:+(document.getElementById('bElec')||{}).value,efEl:+(document.getElementById('bEfEl')||{}).value,
  rows:[...document.querySelectorAll('#bTbl tbody tr')].map(tr=>[...tr.children].map(td=>td.textContent.trim())),cap:document.getElementById('bC').textContent,last:CB.last.rows.map(r=>({y:r.y,cA:r.cA,eA:r.eA}))}));
out.cbamApprox=await readTbl();
await p.fill('#bBm','0.666');await p.dispatchEvent('#bBm','input');await p.waitForTimeout(300);
out.cbamBm=await readTbl();
await p.fill('#bEfEl','0.70');await p.dispatchEvent('#bEfEl','input');await p.waitForTimeout(300);
out.cbamEf=await readTbl();
await p.locator('#bSplit').screenshot({path:process.env.SHOT||'bang-phan-loai.png'});

// Ca E: trang Hạn ngạch, cơ sở THERMAL-04, năm 2025
await p.evaluate(()=>show('quota'));await p.waitForTimeout(700);
const qrun=(em,off,price)=>p.evaluate(([em,off,price])=>{QS.pick='THERMAL-04';QS.year=2025;QS.em=em;QS.off=off;QS.price=price;qSim();
  return {kp:[...document.querySelectorAll('#qSim .kp .k')].map(k=>k.querySelector('.v').textContent.trim()),warn:!!document.querySelector('#qSim .callout.warn')};},[em,off,price]);
out.quota1=await qrun(12000000,0,136000);
out.quota2=await qrun(12000000,500000,136000);
out.quota3=await qrun(15000000,3500000,136000);

// Ca F: trang Tra cứu, quy đổi 1.000 t than bitum
await p.evaluate(()=>{LOOK.tab='convert';LOOK.conv='fuel';LOOK.cv.fuel={k:'bituminous',v:1000};show('lookup');});await p.waitForTimeout(600);
out.conv=await p.evaluate(()=>[...document.querySelectorAll('#cvOut .o')].map(o=>[o.children[0].textContent,o.children[1].textContent]));

// Ca G: trang Đối chiếu, khai báo trực tiếp, so với ước tính Climate TRACE
await p.evaluate(()=>show('check'));await p.waitForTimeout(600);
out.check=await p.evaluate(()=>{const a=DATA.assets.filter(a=>a.s==='cement'&&a.e>0).sort((x,y)=>y.e-x.e)[0];CHK.fac=a.id;CHK.year=BASE();CHK.mode='direct';RENDER.check();
  const sat=emis(a,BASE());document.getElementById('iDirect').value=String(Math.round(sat*1.25));cRun();const r=CHK.last;return {id:a.id,c:a.c,sat,inv:r.inv,z:r.v.z,cls:r.v.cls,gap:r.v.gap,u:r.v.unc,zRep:S.zRep};});
await b.close();
require('fs').writeFileSync(OUT,JSON.stringify(out,null,1));
console.log('errors:',errs.length?errs:'none');console.log('written',OUT);
})();
