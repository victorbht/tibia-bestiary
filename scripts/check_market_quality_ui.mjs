import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),require=createRequire(path.join(root,'frontend/package.json'));
const{createServer}=await import(require.resolve('vite')),{chromium}=require('playwright');
const html=path.join(root,'frontend/.market-quality-check.html'),entry=path.join(root,'frontend/.market-quality-check.tsx');
let browser,server;
try{
 await fs.writeFile(html,'<html lang="pt-BR"><meta name="viewport" content="width=device-width,initial-scale=1"><div id="root"></div><script type="module" src="/.market-quality-check.tsx"></script></html>');
 await fs.writeFile(entry,`import React from 'react';import{createRoot}from'react-dom/client';import MarketQuality from './src/MarketQuality';import './src/styles.css';import './src/themes.css';window.calls=[];const quote={id:-1000000000001,version:'a'.repeat(64),display_name:'Gold Token',world:'Antica',buy_offer:null,sell_offer:null,empty_buy:true,empty_sell:true,source:'system_capture',observed_at:new Date().toISOString()};const request=async(path,opts)=>{window.calls.push({path,opts});if(path.includes('/resolve'))return {};if(opts?.method==='POST')return {id:1,status:'pending'};if(path.startsWith('/admin/'))return {total:1,items:[{id:1,quote,reason:'price',details:'Conferir valor',status:'pending',revision:0,changed:false}]};return {target_total:3,counts:{recent:1,stale:1,missing:1},total:3,items:[{name:'Gold Token',state:'recent',quote},{name:'Silver Token',state:'stale',quote:{...quote,id:2,display_name:'Silver Token',source:'community',empty_buy:false,empty_sell:false,buy_offer:null,sell_offer:12345}},{name:'Tibia Coin',state:'missing',quote:null}]}};function App(){const[admin,setAdmin]=React.useState(false),[world,setWorld]=React.useState('Antica'),[focus,setFocus]=React.useState(null);return <main style={{maxWidth:960,margin:'auto',padding:16}}><button onClick={()=>setFocus(quote)}>Reportar pelo histórico</button><button onClick={()=>setAdmin(!admin)}>Alternar administrador</button><button onClick={()=>setWorld(world==='Antica'?'Deslumbra':'Antica')}>Trocar mundo</button><MarketQuality characterId={1} world={world} focusQuote={focus} onCloseReport={()=>setFocus(null)} request={request} admin={admin} onChanged={()=>window.changed=true} renderDialog={(title,content,close)=><div role="dialog" aria-label={title} onKeyDown={e=>{if(e.key==='Escape')close()}}><h2>{title}</h2><button onClick={close}>Fechar</button>{content}</div>}/></main>}createRoot(document.getElementById('root')).render(<App/>);`);
 server=await createServer({root:path.join(root,'frontend'),server:{host:'127.0.0.1',port:5199,strictPort:true},logLevel:'error'});await server.listen();
 browser=await chromium.launch({headless:true,...(process.env.CI?{}:{channel:'chrome'})});const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.setViewportSize({width:390,height:844});await page.goto('http://127.0.0.1:5199/.market-quality-check.html');
 assert.equal(await page.evaluate(()=>window.calls.length),0,'Collapsed quality must not fetch');
 await page.getByRole('button',{name:'Reportar pelo histórico',exact:true}).click();await page.getByRole('dialog',{name:'Reportar cotação'}).waitFor();await page.getByLabel('Detalhes opcionais').focus();await page.keyboard.press('Escape');assert.equal(await page.getByRole('dialog').count(),0);assert.equal(await page.evaluate(()=>window.calls.length),0);

 await page.locator('.market-quality>summary').click();await page.getByRole('button',{name:'Reportar cotação de Gold Token',exact:true}).waitFor();
 assert.equal(await page.getByText('Sem oferta',{exact:true}).count(),2);
 assert.equal(await page.getByText('Não informado',{exact:true}).count(),3);
 assert.equal(await page.getByText('Revisar reportes · Administração',{exact:true}).count(),0);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'Mobile overflow');
 await page.getByRole('button',{name:'Reportar cotação de Gold Token',exact:true}).click();await page.getByLabel('Detalhes opcionais').fill('Valor conferido');await page.getByRole('button',{name:'Enviar reporte',exact:true}).click();await page.getByText('Reporte recebido.',{exact:false}).waitFor();
 assert.equal(await page.evaluate(()=>window.calls.filter(c=>c.opts?.method==='POST').length),1);
 await page.getByRole('button',{name:'Reportar cotação de Silver Token',exact:true}).click();await page.getByLabel('Detalhes opcionais').focus();await page.keyboard.press('Escape');assert.equal(await page.getByRole('dialog').count(),0);
 await page.getByRole('button',{name:'Trocar mundo',exact:true}).click();await page.waitForFunction(()=>window.calls.some(c=>c.path.includes('world=Deslumbra')));
 await page.getByRole('button',{name:'Alternar administrador',exact:true}).click();await page.getByText('Revisar reportes · Administração',{exact:true}).click();await page.getByRole('button',{name:'Revisar',exact:true}).click();
 assert.equal(await page.getByRole('button',{name:'Confirmar decisão',exact:true}).isDisabled(),true);
 await page.getByLabel('Decisão',{exact:true}).selectOption('exclude');await page.getByLabel('Justificativa',{exact:true}).fill('Valor incorreto confirmado');await page.getByRole('button',{name:'Confirmar decisão',exact:true}).click();await page.waitForFunction(()=>window.changed===true);
 assert.equal(await page.evaluate(()=>JSON.parse(window.calls.find(c=>c.path.includes('/resolve')).opts.body).revision),0);
 await page.evaluate(()=>document.documentElement.setAttribute('data-theme','dark'));
 const bg=await page.locator('.market-quality').evaluate(el=>getComputedStyle(el).backgroundColor);assert.notEqual(bg,'rgb(255, 255, 255)','Quality panel must use dark theme surface');
 if(process.env.TRACKER_UI_EVIDENCE_DIR){await fs.mkdir(process.env.TRACKER_UI_EVIDENCE_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.TRACKER_UI_EVIDENCE_DIR,'market-quality-mobile-dark.png'),fullPage:true})}
 await page.setViewportSize({width:1280,height:900});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 assert.deepEqual(errors,[]);console.log('Market quality UI passed: collapsed loading, mobile, themes, reports, permissions and moderation.');
}finally{await browser?.close();await server?.close();await fs.rm(html,{force:true});await fs.rm(entry,{force:true})}
