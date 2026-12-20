// Ca giả lập: nhà máy xi măng, số liệu mẫu của web + 10.000 GJ hơi mua, hệ số 0,07 t CO2/GJ.
// Kỳ vọng: 700 t nằm ở phạm vi 2 trong kiểm kê (TT 38/2023/TT-BCT) và ở phát thải trực tiếp khi chuyển sang CBAM (Điều 3(21) Quy định (EU) 2023/956).
// Chạy: python3 -m http.server 8765 trong thư mục gốc, rồi node tests/cbam-hoi-mua.js
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const c=await b.newContext({viewport:{width:1400,height:900}});
await c.addInitScript(()=>{try{localStorage.setItem('ct.mode','"int"');localStorage.setItem('ct.lang','"vi"')}catch(e){}});
const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/index.html');await p.waitForTimeout(1600);
if(await p.$('#wGo'))await p.click('#wGo');await p.waitForTimeout(400);
const hb=await p.$('#splashHost button[data-v=home]');if(hb)await hb.click();await p.waitForTimeout(500);
await p.evaluate(()=>document.querySelector('.lang button[data-lang=vi]').click());
await p.click('nav.tabs [data-v=inventory]');await p.waitForTimeout(800);
const fac=await p.evaluate(()=>{const s=document.getElementById('kFac');const o=[...s.options].find(o=>/xi măng|cement/i.test(o.text)&&!/nhiệt|thép/i.test(o.text))||[...s.options].find(o=>/But Son|Bút Sơn|Hoang Thach|Hoàng Thạch/i.test(o.text));s.value=o.value;s.dispatchEvent(new Event('change',{bubbles:true}));return o.text});
await p.waitForTimeout(500);
await p.evaluate(()=>{const s=document.getElementById('kYear');s.value='2025';s.dispatchEvent(new Event('change',{bubbles:true}));});await p.waitForTimeout(400);
await p.click('#kSample');await p.waitForTimeout(500);
await p.click('#kTabs [data-k=other]');await p.waitForTimeout(400);
for(const [k,v] of [['steam.q','10000'],['steam.ef','0.07']]){await p.fill(`[data-x="${k}"]`,v);await p.dispatchEvent(`[data-x="${k}"]`,'change');await p.waitForTimeout(250);}
await p.click('#kTabs [data-k=res]');await p.waitForTimeout(500);
const res=await p.evaluate(()=>document.getElementById('kRes').innerText.slice(0,1500));
await p.click('#kToCbam');await p.waitForTimeout(900);
const dir=await p.evaluate(()=>document.getElementById('bDir').value);
const split=await p.evaluate(()=>document.getElementById('bSplit')?.innerText);
await p.locator('#bSplit').screenshot({path:'tests/cbam-hoi-mua.png'});
console.log('FAC',fac);console.log('RES',res);console.log('DIR',dir);console.log('SPLIT\n',split);console.log('ERR',errs);await b.close();})();
