import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import vm from 'node:vm';
import {offlineFiles,serviceWorkerSource} from '../frontend/pwa-worker.mjs';
const origin='https://tracker.test';
function harness({network=async()=>new Response('network'),entries=new Map([['/offline.html',new Response('offline tools')]]),names=[]}={}){
 const listeners={},added=[],deleted=[];let skipped=0,claimed=0;
 const cache={addAll:async requests=>added.push(...requests),match:async key=>entries.get(key)?.clone()};
 const self={location:{origin},clients:{claim:async()=>claimed++},skipWaiting:()=>skipped++,addEventListener:(name,fn)=>listeners[name]=fn};
 vm.runInNewContext(serviceWorkerSource(['/offline.html','/assets/offline-123.js'],'test'),{self,caches:{open:async()=>cache,keys:async()=>names,delete:async name=>deleted.push(name)},fetch:network,URL,Response,Request:class extends Request{constructor(url,options){super(new URL(url,origin),options)}}});
 async function lifecycle(name){let pending;listeners[name]({waitUntil:promise=>pending=promise});await pending}
 function request(path,{method='GET',mode='cors',auth=false}={}){let response;listeners.fetch({request:{url:new URL(path,origin).href,method,mode,headers:new Headers(auth?{authorization:'Bearer private'}:{})},respondWith:promise=>response=promise});return response}
 return{listeners,added,deleted,lifecycle,request,get skipped(){return skipped},get claimed(){return claimed}};
}
test('offline build follows the offline dependency graph and excludes the main application',()=>{
 const files=offlineFiles({
  'offline.js':{type:'chunk',isEntry:true,name:'offline',fileName:'offline.js',imports:['shared.js'],dynamicImports:[],viteMetadata:{importedCss:new Set(['offline.css'])}},
  'shared.js':{type:'chunk',fileName:'shared.js',imports:[],dynamicImports:[]},
  'main.js':{type:'chunk',isEntry:true,name:'main',fileName:'main.js',imports:['shared.js'],dynamicImports:[]},
 });
 assert(files.includes('/offline.js')&&files.includes('/shared.js')&&files.includes('/offline.css'));
 assert(!files.includes('/main.js')&&!files.includes('/')&&!files.includes('/index.html'));
 assert.throws(()=>offlineFiles({}),/Offline tools entry/);
});
test('install caches only static tools without cookies and activation removes only its own old caches',async()=>{
 const h=harness({names:['tibia-tracker-offline-old','other-application','tibia-tracker-offline-test']});
 await h.lifecycle('install');assert.equal(h.added.length,2);
 assert(h.added.every(request=>request.credentials==='omit'&&request.cache==='reload'));
 assert.equal(h.skipped,0);await h.lifecycle('activate');
 assert.deepEqual(h.deleted,['tibia-tracker-offline-old']);assert.equal(h.claimed,1);
 h.listeners.message({data:{type:'unknown'}});assert.equal(h.skipped,0);
 h.listeners.message({data:{type:'ACTIVATE_UPDATE'}});assert.equal(h.skipped,1);
});
test('API, authenticated, mutation and external requests never enter the worker cache path',()=>{
 const h=harness();
 for(const path of ['/characters/1','/online/config','/auth/callback','/daily-boosts','https://elsewhere.test/'])assert.equal(h.request(path),undefined);
 assert.equal(h.request('/',{method:'POST',mode:'navigate'}),undefined);
 assert.equal(h.request('/',{mode:'navigate',auth:true}),undefined);
 assert.equal(h.request('/assets/offline-123.js?token=secret'),undefined);
 assert.equal(h.request('/assets/unlisted.js'),undefined);
});
test('navigation uses the current network page; failures open tools without caching account HTML',async()=>{
 const online=harness();assert.equal(await (await online.request('/',{mode:'navigate'})).text(),'network');assert.equal(online.added.length,0);
 const offline=harness({network:async()=>{throw Error('offline')}});
 assert.equal(await (await offline.request('/?code=auth-code',{mode:'navigate'})).text(),'offline tools');assert.equal(offline.added.length,0);
 const unavailable=harness({network:async()=>new Response('unavailable',{status:503})});
 assert.equal(await (await unavailable.request('/',{mode:'navigate'})).text(),'offline tools');
 const denied=harness({network:async()=>new Response('denied',{status:403})});
 assert.equal((await denied.request('/',{mode:'navigate'})).status,403);
});
test('missing offline storage returns a clear error, while offline scripts come from static cache',async()=>{
 const empty=harness({network:async()=>{throw Error('offline')},entries:new Map()});
 assert.equal((await empty.request('/',{mode:'navigate'})).status,503);
 const h=harness({network:async()=>{throw Error('offline')},entries:new Map([['/assets/offline-123.js',new Response('tool code')]])});
 assert.equal(await (await h.request('/assets/offline-123.js')).text(),'tool code');
});
test('install manifest has real PNG icons in the advertised dimensions',()=>{
 const manifest=JSON.parse(readFileSync(new URL('../frontend/public/manifest.webmanifest',import.meta.url)));
 assert.equal(manifest.start_url,'/');assert.equal(manifest.scope,'/');assert.equal(manifest.display,'standalone');
 for(const icon of manifest.icons){const bytes=readFileSync(new URL('../frontend/public'+icon.src,import.meta.url));assert.equal(bytes.subarray(1,4).toString(),'PNG');const[size]=icon.sizes.split('x').map(Number);assert.equal(bytes.readUInt32BE(16),size);assert.equal(bytes.readUInt32BE(20),size)}
 assert(existsSync(new URL('../frontend/public/icons/apple-touch-icon.png',import.meta.url)));
});

test('push shows stamina notification and clicking opens only the tracker origin',async()=>{
 const listeners={},shown=[],opened=[];
 const self={location:{origin},registration:{showNotification:async(...args)=>shown.push(args)},clients:{matchAll:async()=>[],openWindow:async url=>opened.push(url)},addEventListener:(name,fn)=>listeners[name]=fn};
 vm.runInNewContext(serviceWorkerSource([],'test'),{self,URL,Number,String});
 let pending;listeners.push({data:{json:()=>({kind:'stamina',character_id:42,title:'My character',body:'Goal reached',tag:'stamina-42-1'})},waitUntil:p=>pending=p});await pending;
 assert.equal(shown.length,1);assert.equal(shown[0][1].data.url,'/?stamina=1&stamina_character=42');
 let closed=false;listeners.notificationclick({notification:{data:{url:'https://evil.test/'},close:()=>closed=true},waitUntil:p=>pending=p});await pending;
 assert(closed);assert.equal(opened[0],origin+'/?stamina=1');
 listeners.push({data:{json:()=>({kind:'unknown'})},waitUntil:p=>pending=p});await pending;assert.equal(shown.length,1);
});
