/** Synthetic chart interactions: no production credentials or private data. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const require=createRequire(path.join(root,'frontend/package.json'));
const {chromium}=require('playwright'),{createServer}=await import(require.resolve('vite'));
const html=path.join(root,'frontend/.summary-charts-check.html'),entry=path.join(root,'frontend/.summary-charts-check.tsx');
let server,browser;
try{
 await fs.writeFile(html,'<html><meta name="viewport" content="width=device-width,initial-scale=1"><div id="root"></div><script type="module" src="/.summary-charts-check.tsx"></script></html>');
 await fs.writeFile(entry,`
 import React,{useState} from 'react';import{createRoot}from'react-dom/client';
 import{CharmPointsSummary,WeeklyKillsSummary}from'./src/DashboardProgressCards';
 import './src/styles.css';import './src/themes.css';
 window.addEventListener('tracker:open-hunt-history',event=>window.dayFocus=event.detail);window.chartMock={fail:false,partial:false,zero:false,missing:false,delay:false,calls:0};
 const request=async path=>{
  const m={...window.chartMock};window.chartMock.calls++;
  if(m.fail)throw Error('synthetic failure');
  if(m.delay)await new Promise(resolve=>setTimeout(resolve,500));
  const second=path.includes('/2/');
  const period=previous=>{
   const dates=previous?['2026-12-21','2026-12-22','2026-12-23','2026-12-24','2026-12-25','2026-12-26','2026-12-27']:['2026-12-28','2026-12-29','2026-12-30','2026-12-31','2027-01-01','2027-01-02','2027-01-03'];
   const counts=m.zero?[0,0,0]:previous?[50,0,10]:second?[1,1,1]:[100,0,17];
   const xp=previous?[1000,0,500]:[2000,0,1000],profit=previous?[-50,0,-50]:[-100,0,200];
   const days=dates.map((date,i)=>({date,since:i>2?null:date+'T00:00:00Z',until:i>2?null:i===2?date+'T14:00:00Z':new Date(Date.parse(date+'T00:00:00Z')+86400000).toISOString(),valid_kills:i>2?null:counts[i],future:i>2,known:!m.partial||i!==0,hunts:m.zero?0:i===0||i===2?1:0,
    xp_gain:i>2||m.missing&&i!==1?null:m.zero?0:xp[i],xp_known:!m.missing||i>2||i===1,profit:i>2?null:m.zero?0:profit[i],profit_known:true,
    xp_known_hunts:m.zero||m.missing?0:i===0||i===2?1:0,profit_known_hunts:m.zero?0:i===0||i===2?1:0}));
   return{timezone:'UTC',date_basis:'imported_at',today:dates[2],start:dates[0],end:dates[6],total_valid_kills:counts.reduce((a,b)=>a+b,0),known:!m.partial,hunts:m.zero?0:2,days,
    metrics:{valid_kills:{total:counts.reduce((a,b)=>a+b,0),known:!m.partial},xp_gain:{total:m.zero?0:m.missing?null:xp.reduce((a,b)=>a+b,0),known:!m.missing},profit:{total:m.zero?0:profit.reduce((a,b)=>a+b,0),known:true}}};
  };return{...period(false),previous:period(true)};
 };
 function App(){const[id,setId]=useState(1),[rev,setRev]=useState(0),[zero,setZero]=useState(false);return <main className="workspace"><div className="dashboard-summary dashboard-refined"><div className="summary-primary"><CharmPointsSummary total={zero?0:601} base={zero?0:561} echo={zero?0:40} wardens={8} masteries={3} bossPoints={450} onCatalog={()=>window.lastAction='catalog'} onBosses={()=>window.lastAction='bosses'}/></div><WeeklyKillsSummary characterId={id} revision={rev} request={request} dailyKills={17} dailyError={false} goal={500} onDaily={()=>window.lastAction='daily'} onProgress={()=>window.lastAction='evolution'}/><button onClick={()=>setRev(v=>v+1)}>Atualizar teste</button><button onClick={()=>setId(v=>v===1?2:1)}>Trocar char de teste</button><button onClick={()=>setZero(v=>!v)}>Alternar CP zero</button></div></main>};createRoot(document.getElementById('root')!).render(<App/>);
 `);
 server=await createServer({root:path.join(root,'frontend'),server:{host:'127.0.0.1',port:5194,strictPort:true},logLevel:'error'});
 await server.listen();browser=await chromium.launch({headless:true,...(process.env.CI?{}:{channel:'chrome'})});
 const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:5194/.summary-charts-check.html');await page.locator('.week-bars').waitFor();
 assert.equal(await page.locator('.week-total>strong').innerText(),'117');
 assert.equal(await page.locator('.week-day').count(),7);assert.equal(await page.locator('.week-day:disabled').count(),4);
 await page.getByRole('img',{name:'601 Charm Points: 561 base e 40 por Echo Warden.'}).waitFor();
 await page.getByRole('button',{name:/Qua, 30\/12, hoje/}).click();assert.equal(await page.locator('.week-insight').innerText(),'30/12 · 17 kills válidas');await page.getByRole('dialog',{name:'Resumo de 30/12',exact:true}).waitFor();await page.keyboard.press('Escape');
 await page.getByRole('button',{name:/Ter, 29\/12/}).focus();assert.equal(await page.locator('.week-insight').innerText(),'29/12 · 0 kills válidas');
 assert.equal(await page.locator('.week-day').nth(1).locator('i').evaluate(el=>el.getBoundingClientRect().height),0);
 await page.getByRole('button',{name:/Qua, 30\/12, hoje/}).click();const dayDialog=page.getByRole('dialog',{name:'Resumo de 30/12',exact:true});await dayDialog.waitFor();assert.equal(await dayDialog.locator('.weekly-day-metrics>div').count(),4);await dayDialog.getByRole('button',{name:'Ver hunts desse dia',exact:true}).click();const dayFocus=await page.evaluate(()=>window.dayFocus);assert.equal(dayFocus.returnTo,'dashboard');assert.equal(dayFocus.characterId,1);assert.equal(dayFocus.day,'2026-12-30');assert.equal(dayFocus.since,'2026-12-30T00:00:00Z');assert.equal(dayFocus.until,'2026-12-30T14:00:00Z');assert.equal(dayFocus.spotSlug,undefined);
 await page.getByRole('button',{name:/Ter, 29\/12/}).click();await page.getByRole('dialog',{name:'Resumo de 29/12',exact:true}).waitFor();assert.equal(await page.getByRole('button',{name:'Ver hunts desse dia',exact:true}).isDisabled(),true);await page.keyboard.press('Escape');
 const calls=await page.evaluate(()=>window.chartMock.calls);
 await page.getByRole('tab',{name:'XP',exact:true}).click();assert.equal(await page.locator('.week-total>strong').innerText(),'3.000');
 assert.ok((await page.locator('.week-comparison').innerText()).startsWith('+100%'));
 await page.getByRole('tab',{name:'XP',exact:true}).press('ArrowRight');
 assert.equal(await page.getByRole('tab',{name:'Profit',exact:true}).getAttribute('aria-selected'),'true');
 assert.equal(await page.locator('.week-total>strong').innerText(),'100 gp');
 assert.ok((await page.locator('.week-comparison').innerText()).startsWith('+200%'));
 await page.getByRole('button',{name:/Seg, 28\/12/}).click();assert.equal(await page.locator('.week-insight').innerText(),'28/12 · -100 gp');await page.getByRole('dialog',{name:'Resumo de 28/12',exact:true}).waitFor();assert.ok((await page.locator('.weekly-day-metrics').innerText()).includes('-100'));await page.keyboard.press('Escape');
 const neg=await page.locator('.week-day.is-negative i').evaluate(el=>({height:el.getBoundingClientRect().height,bottom:parseFloat(el.style.bottom)}));
 assert.ok(neg.height>0&&neg.bottom>=0);assert.equal(await page.evaluate(()=>window.chartMock.calls),calls,'Switching metrics must reuse the same request');
 for(const [width,height] of [[320,740],[390,844],[640,900],[1366,900]]){
  await page.setViewportSize({width,height});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  for(const theme of ['light','dark']){await page.evaluate(theme=>document.documentElement.dataset.theme=theme,theme);for(const tab of ['Kills válidas','XP','Profit']){await page.getByRole('tab',{name:tab,exact:true}).click();assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)}}
 }
 for(const[label,action]of[['Ver Charm Points no Bestiary','catalog'],['Ver Bosstiary: 450 Boss Points','bosses'],['Ver ou ajustar a meta diária','daily'],['Ver evolução e detalhes da semana','evolution']]){await page.getByRole('button',{name:label,exact:true}).click();assert.equal(await page.evaluate(()=>window.lastAction),action)}
 await page.getByRole('button',{name:'Alternar CP zero'}).click();assert.equal(await page.locator('.charm-base-arc,.charm-echo-arc').count(),0);await page.getByRole('button',{name:'Alternar CP zero'}).click();
 await page.getByRole('tab',{name:'Kills válidas',exact:true}).click();
 await page.getByRole('button',{name:'Trocar char de teste'}).click();await page.waitForFunction(()=>document.querySelector('.week-total>strong')?.textContent==='3');
 await page.evaluate(()=>window.chartMock.fail=true);await page.getByRole('button',{name:'Atualizar teste'}).click();await page.getByText('Resumo semanal indisponível.',{exact:true}).waitFor();assert.equal(await page.locator('.week-bars').count(),0);
 await page.evaluate(()=>window.chartMock.fail=false);await page.getByRole('button',{name:'Tentar novamente',exact:true}).click();await page.waitForFunction(()=>document.querySelector('.week-total>strong')?.textContent==='3');
 await page.evaluate(()=>window.chartMock.partial=true);await page.getByRole('button',{name:'Atualizar teste'}).click();await page.waitForFunction(()=>document.querySelector('.week-total>strong')?.textContent==='3+');assert.equal(await page.locator('.week-day.is-partial').count(),1);
 assert.equal(await page.locator('.week-comparison').getAttribute('data-direction'),'unknown');
 await page.evaluate(()=>{window.chartMock.partial=false;window.chartMock.missing=true});await page.getByRole('button',{name:'Atualizar teste'}).click();await page.locator('.week-bars').waitFor();await page.getByRole('tab',{name:'XP',exact:true}).click();assert.equal(await page.locator('.week-total>strong').innerText(),'—');
 await page.getByRole('button',{name:/Seg, 28\/12/}).click();assert.equal(await page.locator('.week-insight').innerText(),'28/12 · não informado · parcial');await page.getByRole('dialog',{name:'Resumo de 28/12',exact:true}).waitFor();assert.ok((await page.locator('.weekly-day-metrics').innerText()).includes('Não informado'));await page.keyboard.press('Escape');
 await page.evaluate(()=>{window.chartMock.missing=false;window.chartMock.zero=true});await page.getByRole('button',{name:'Atualizar teste'}).click();await page.waitForFunction(()=>document.querySelector('.week-total>strong')?.textContent==='0');assert.equal(await page.locator('.week-total>strong').innerText(),'0');assert.equal(await page.locator('.week-day:not(:disabled) i').evaluateAll(nodes=>nodes.every(el=>el.getBoundingClientRect().height===0)),true);
 await page.evaluate(()=>{window.chartMock.zero=false;window.chartMock.delay=true});await page.getByRole('button',{name:'Atualizar teste'}).click();await page.evaluate(()=>window.chartMock.delay=false);await page.getByRole('button',{name:'Trocar char de teste'}).click();await page.getByRole('tab',{name:'Kills válidas',exact:true}).click();await page.waitForFunction(()=>document.querySelector('.week-total>strong')?.textContent==='117');await page.waitForTimeout(600);assert.equal(await page.locator('.week-total>strong').innerText(),'117');
 if(process.env.TRACKER_UI_EVIDENCE_DIR){await fs.mkdir(process.env.TRACKER_UI_EVIDENCE_DIR,{recursive:true});await page.setViewportSize({width:390,height:844});await page.getByRole('tab',{name:'Profit',exact:true}).click();await page.screenshot({path:path.join(process.env.TRACKER_UI_EVIDENCE_DIR,'summary-profit-mobile-dark.png'),fullPage:true});await page.getByRole('button',{name:/Seg, 28\/12/}).click();await page.getByRole('dialog',{name:'Resumo de 28/12',exact:true}).waitFor();await page.screenshot({path:path.join(process.env.TRACKER_UI_EVIDENCE_DIR,'weekly-day-mobile-dark.png'),fullPage:true});await page.keyboard.press('Escape')}
 assert.deepEqual(errors,[]);console.log('Summary charts verified: metric tabs, equal-period comparisons, signed profit, missing/zero/partial values, retry, character isolation, themes and responsive layout.');
}finally{await browser?.close();await server?.close();await fs.rm(html,{force:true});await fs.rm(entry,{force:true})}
