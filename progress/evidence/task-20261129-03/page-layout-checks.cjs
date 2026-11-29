const { chromium, webkit, devices } = require('@playwright/test');
(async()=>{
 const out={};
 for (const [name,eng,dev,vp] of [['iphone-14-portrait',webkit,'iPhone 14',{width:390,height:664}],['desktop-720',chromium,'Desktop Chrome',{width:1280,height:720}],['pixel-7-landscape',chromium,'Pixel 7 landscape',{width:863,height:360}]]) {
  const b=await eng.launch(); const c=await b.newContext({...devices[dev],viewport:vp}); const p=await c.newPage();
  const msgs=[]; p.on('console',m=>{if(['error','warning'].includes(m.type()))msgs.push(m.text())}); p.on('pageerror',e=>msgs.push(e.message));
  await p.goto('http://127.0.0.1:4173/mamak-mania-2d/progress/'); await p.waitForSelector('html[data-ready=true]');
  await p.waitForTimeout(3000);
  out[name]=await p.evaluate(()=>({innerWidth:innerWidth,docScrollWidth:document.documentElement.scrollWidth,bodyScrollWidth:document.body.scrollWidth,h1:document.querySelectorAll('h1').length,h2:[...document.querySelectorAll('h2')].map(h=>h.textContent),imgs:document.images.length,imgsWithoutAlt:[...document.images].filter(i=>!i.alt).length,sha:document.querySelector('[data-testid=commit-sha]').textContent,metaCommit:document.querySelector('meta[name=commit]').content,ci:document.querySelector('[data-testid=ci-status]').textContent,tasks:document.querySelectorAll('.task').length,taskByStatus:Object.fromEntries([...document.querySelectorAll('[data-status]')].map(e=>[e.dataset.status,e.querySelectorAll('.task').length]))}));
  out[name].consoleMessages=msgs; await b.close();
 }
 console.log(JSON.stringify(out,null,2));
})();
