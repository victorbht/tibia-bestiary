import{test}from'node:test';import assert from'node:assert/strict';
import{serverReachable}from'../frontend/src/reconnect.mjs';
test('reconnect probes health without cached state or navigator availability',async()=>{
 let request;const signal=new AbortController().signal;
 assert.equal(await serverReachable(signal,async(url,options)=>{request={url,options};return{ok:true,json:async()=>({status:'ok'})}}),true);
 assert.match(request.url,/^\/health\?reconnect=\d+$/);assert.equal(request.options.cache,'no-store');assert.equal(request.options.signal,signal);
});
test('offline, aborted, malformed and unavailable servers leave the client disconnected',async()=>{
 for(const fetcher of [async()=>{throw Error('offline')},async()=>({ok:false}),async()=>({ok:true,json:async()=>{throw Error('html response')}}),async()=>({ok:true,json:async()=>({status:'unavailable'})})])assert.equal(await serverReachable(undefined,fetcher),false);
});
