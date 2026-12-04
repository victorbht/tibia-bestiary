import{test}from'node:test';import assert from'node:assert/strict';
import{createThemeTransition}from'../frontend/src/themeTransition.ts';
function deferred(){let resolve,reject;const promise=new Promise((ok,no)=>{resolve=ok;reject=no});return{promise,resolve,reject}}
function environment({supported=true,reduced=false,hidden=false}={}){
 const classes=new Set(),animations=[],views=[],listeners=new Set();
 const media={matches:reduced,addEventListener:(_,fn)=>listeners.add(fn),removeEventListener:(_,fn)=>listeners.delete(fn)};
 const root={classList:{add:x=>classes.add(x),remove:x=>classes.delete(x)},animate:(frames,options)=>{const animation={cancelled:false,cancel(){this.cancelled=true}};animations.push({frames,options,animation});return animation}};
 const doc={documentElement:root,visibilityState:hidden?'hidden':'visible'};
 if(supported)doc.startViewTransition=update=>{const ready=deferred(),finished=deferred();const view={ready:ready.promise,finished:finished.promise,skipped:false,update,resolveReady:ready.resolve,rejectReady:ready.reject,finish:finished.resolve,skipTransition(){this.skipped=true;update()}};views.push(view);return view};
 const win={innerWidth:1000,innerHeight:800,matchMedia:()=>media};
 return{controller:createThemeTransition(doc,win),classes,animations,views,media,listeners};
}
const settle=()=>new Promise(resolve=>setImmediate(resolve));
test('unsupported, hidden and reduced-motion environments still apply the theme immediately',()=>{
 for(const options of [{supported:false},{reduced:true},{hidden:true}]){const e=environment(options);let value='light';e.controller.change(()=>value='dark');assert.equal(value,'dark');assert.equal(e.views.length,0);assert.equal(e.classes.size,0)}
});
test('the new theme is applied once and animated from the control before cleanup',async()=>{
 const e=environment();let calls=0;e.controller.change(()=>calls++,{x:20,y:30});
 assert.equal(calls,0);e.views[0].update();assert.equal(calls,1);e.views[0].resolveReady();await settle();
 assert.equal(e.animations.length,1);assert.equal(e.animations[0].options.pseudoElement,'::view-transition-new(root)');assert.equal(e.animations[0].frames.clipPath[0],'circle(0px at 20px 30px)');
 e.views[0].finish();await settle();assert.equal(calls,1);assert.equal(e.classes.size,0);assert.equal(e.listeners.size,0);
});
test('a quick second choice wins even if skipping runs the old callback later',async()=>{
 const e=environment();let value='light';e.controller.change(()=>value='dark');e.controller.change(()=>value='light');
 e.views[0].update();e.views[0].resolveReady();e.views[0].finish();await settle();assert.equal(value,'light');assert.equal(e.animations.length,0);assert.equal(e.classes.size,0);
});
test('a rejected snapshot falls back without losing or repeating the selected theme',async()=>{
 const e=environment();let count=0;e.controller.change(()=>count++);e.views[0].rejectReady(Error('Unsupported snapshot'));await settle();e.views[0].update();e.views[0].finish();await settle();assert.equal(count,1);assert.equal(e.classes.size,0);
});
test('cancellation prevents stale updates after a storage or system preference change',async()=>{
 const e=environment();let value='light';e.controller.change(()=>value='dark');e.controller.cancel();e.views[0].update();e.views[0].resolveReady();e.views[0].finish();await settle();assert.equal(value,'light');assert.equal(e.animations.length,0);assert.equal(e.classes.size,0);
});
test('turning on reduced motion mid-transition applies the choice and stops motion',async()=>{
 const e=environment();let value='light';e.controller.change(()=>value='dark');e.media.matches=true;for(const listener of [...e.listeners])listener();e.views[0].resolveReady();e.views[0].finish();await settle();assert.equal(value,'dark');assert.equal(e.animations.length,0);assert.equal(e.listeners.size,0);
});
