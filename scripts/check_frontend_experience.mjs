import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),require=createRequire(path.join(root,'frontend/package.json'));
const {createServer}=await import(require.resolve('vite')),{chromium}=require('playwright');
const html=path.join(root,'frontend/.experience-check.html'),entry=path.join(root,'frontend/.experience-check.tsx');
const built=await fs.readdir(path.join(root,'frontend/dist/assets'));const cardChunks=built.filter(name=>/^CharacterShareCard-.*\.js$/.test(name));assert.equal(cardChunks.length,1);assert.ok((await fs.stat(path.join(root,'frontend/dist/assets',cardChunks[0]))).size<100000,'Card JavaScript must not embed the avatar atlas');
let server,browser;
try{
 await fs.writeFile(html,'<html><meta name="viewport" content="width=device-width,initial-scale=1"><div id="root"></div><script type="module" src="/.experience-check.tsx"></script></html>');
 await fs.writeFile(entry,`import React from 'react';import{createRoot}from'react-dom/client';import MyJourney from './src/MyJourney';import RecoveryBoundary from './src/RecoveryBoundary';import{CharacterCardArtwork}from'./src/CharacterShareCard';import{characterCardPng}from'./src/characterCardExport';import{characterSummary}from'./src/characterSummary.mjs';import './src/styles.css';import './src/themes.css';let data={character:{id:2,name:'Personagem de teste'},items:[{key:'creature:1',kind:'creature',roles:['creature','weekly'],title:'Dragon',current:400,total:1000,percent:40,subtitle:'Favorito · Weekly task',action:{kind:'creature',creature_id:1}},{key:'cosmetic:citizen',kind:'cosmetic',roles:['cosmetic'],title:'Citizen',current:0,total:1,percent:0,subtitle:'Quero obter',action:{kind:'cosmetic',reward_id:'citizen'}},{key:'quest:citizen',kind:'quest',roles:['quest'],title:'Citizen Outfits',current:1,total:2,percent:50,subtitle:'Addon do chapéu',action:{kind:'quest',quest_slug:'citizen-outfits'}}],primary:null,primary_unavailable:false,revision:0,summary:{creature:1,weekly:1,cosmetic:1,quest:1},order:'Objetivo principal primeiro; demais por progresso e nome.'};function result(){return {...data,next_actions:[...(data.primary?[data.primary]:[]),...data.items.filter(r=>r.key!==data.primary?.key)].slice(0,3)}}const request=async(path,options)=>{if(options?.method==='PUT'){const body=JSON.parse(options.body);data={...data,revision:data.revision+1,primary:data.items.find(r=>r.key===body.primary)??null}}return result()};window.__fail=false;function Crash(){if(window.__fail)throw Error('Synthetic render failure');return <p>Área recuperada</p>}function App(){const[area,setArea]=React.useState('journey'),[cycle,setCycle]=React.useState(0),[card,setCard]=React.useState('cosmetic'),[png,setPng]=React.useState('');const ref=React.useRef();const summary=characterSummary({name:'Personagem de teste',gender:'female',vocation:'Elite Knight',cosmetics:card==='cosmetic'?{avatar:'citizen',rewards:{citizen:{status:'owned'}}}:null});return <main style={{maxWidth:1000,margin:'auto',padding:16}}><aside><button onClick={()=>setArea('journey')}>Minha jornada</button><button onClick={()=>setArea('crash')}>Testar área</button></aside><RecoveryBoundary resetKey={area}>{area==='journey'?<MyJourney characterId={2} request={request} onOpen={row=>window.lastOpened=row}/>:<><button onClick={()=>{window.__fail=true;setCycle(cycle+1)}}>Provocar falha</button><Crash key={cycle}/></>}</RecoveryBoundary><div style={{maxWidth:'100%',overflow:'hidden'}}><select aria-label="Avatar do teste" value={card} onChange={e=>{setCard(e.target.value);setPng('')}}><option value="cosmetic">Cosmético</option><option value="vocation">Vocação</option></select><div style={{maxWidth:'100%',overflow:'hidden'}}><CharacterCardArtwork data={summary} date="2026-12-24T12:00:00Z" svgRef={ref}/></div><button onClick={()=>characterCardPng(ref.current).then(blob=>setPng(String(blob.size))).catch(e=>setPng('error:'+e.message))}>Gerar PNG</button><output>{png}</output></div></main>}createRoot(document.getElementById('root')).render(<App/>);`);
 server=await createServer({root:path.join(root,'frontend'),server:{host:'127.0.0.1',port:5198,strictPort:true},logLevel:'error'});await server.listen();
 browser=await chromium.launch({headless:true,...(process.env.CI?{}:{channel:'chrome'})});
 const page=await browser.newPage();await page.setViewportSize({width:390,height:844});
 await page.goto('http://127.0.0.1:5198/.experience-check.html');
 await page.getByRole('button',{name:'Fixar Citizen',exact:true}).click();
 assert.equal(await page.locator('.journey-next article').count(),3);
 assert.equal(await page.locator('.journey-next article').first().locator('strong').innerText(),'Citizen');
 if(process.env.TRACKER_UI_EVIDENCE_DIR){await fs.mkdir(process.env.TRACKER_UI_EVIDENCE_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.TRACKER_UI_EVIDENCE_DIR,'journey-mobile-light.png'),fullPage:true})}
 assert.equal(await page.locator('.journey-grid article').count(),0); // No duplicate cards below next actions.
 await page.getByRole('button',{name:/Weekly/}).click();assert.equal(await page.locator('.journey-grid article').count(),1);
 await page.getByRole('button',{name:'Abrir Dragon',exact:true}).click();assert.equal(await page.evaluate(()=>window.lastOpened.action.creature_id),1);
 await page.getByRole('button',{name:/Cosméticos/}).click();assert.ok(await page.getByRole('button',{name:'Desafixar Citizen',exact:true}).isVisible());
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 await page.evaluate(()=>document.documentElement.setAttribute('data-theme','dark'));
 assert.ok(await page.getByRole('button',{name:'Abrir Citizen',exact:true}).isVisible());
 if(process.env.TRACKER_UI_EVIDENCE_DIR)await page.screenshot({path:path.join(process.env.TRACKER_UI_EVIDENCE_DIR,'journey-mobile-dark.png'),fullPage:true});
 await page.getByRole('button',{name:'Testar área',exact:true}).click();await page.getByRole('button',{name:'Provocar falha',exact:true}).click();
 await page.getByRole('alert').waitFor();assert.ok(await page.getByRole('button',{name:'Minha jornada',exact:true}).isVisible());
 await page.evaluate(()=>window.__fail=false);await page.getByRole('button',{name:'Tentar abrir novamente',exact:true}).click();await page.getByText('Área recuperada',{exact:true}).waitFor();
 await page.getByRole('button',{name:'Minha jornada',exact:true}).click();await page.getByRole('button',{name:'Desafixar Citizen',exact:true}).waitFor();
 for(const value of ['cosmetic','vocation']){
  await page.getByRole('combobox',{name:'Avatar do teste'}).selectOption(value);
  const href=await page.locator('svg image').last().getAttribute('href');assert.ok(href&&!href.startsWith('data:'));
  await page.getByRole('button',{name:'Gerar PNG',exact:true}).click();await page.waitForFunction(()=>Number(document.querySelector('output')?.textContent)>1000);
 }
 await page.setViewportSize({width:1280,height:1000});assert.ok(await page.locator('.my-journey').isVisible());
 console.log('Frontend: mobile/desktop journey, pin/filter/actions, error recovery and PNG avatars verified');
}finally{await browser?.close();await server?.close();await fs.rm(html,{force:true});await fs.rm(entry,{force:true})}
