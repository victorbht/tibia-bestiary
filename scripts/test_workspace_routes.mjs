import{test}from'node:test';import assert from'node:assert/strict';
import{workspacePages,parseWorkspaceRoute,workspaceHash,setWorkspaceRoute}from'../frontend/src/workspaceRoutes.mjs';
test('all workspace pages round-trip without character selection or draft data',()=>{
 for(const page of workspacePages)assert.equal(parseWorkspaceRoute(workspaceHash({page})).page,page);
 assert.deepEqual(parseWorkspaceRoute('#/quests/oramond'),{page:'quests',questSlug:'oramond'});
 assert.equal(parseWorkspaceRoute('#/quests/../../bad'),null);
 assert.equal(parseWorkspaceRoute('#/not-a-page'),null);
 assert.equal(parseWorkspaceRoute('#/dashboard/private'),null);
 assert.equal(workspaceHash({page:'quests',questSlug:'<bad>'}),'#/quests');
});
test('existing community and shared map links remain supported',()=>{
 assert.deepEqual(parseWorkspaceRoute('#community/character/2'),{page:'profiles',profileId:2});
 assert.equal(workspaceHash({page:'profiles',profileId:2}),'#community/character/2');
 assert.equal(parseWorkspaceRoute('#map=100,200,7').page,'world-map');
});
test('writes save prior scroll, preserve query and do not add duplicate entries',()=>{
 const calls=[];globalThis.window={location:{hash:'#/dashboard',pathname:'/',search:'?installed=1'},scrollY:320,history:{state:{known:true},replaceState:(...args)=>calls.push(['replace',...args]),pushState:(state,title,url)=>{calls.push(['push',state,title,url]);window.location.hash=url.slice(url.indexOf('#'))}},dispatchEvent:e=>calls.push(['event',e.type])};
 globalThis.CustomEvent=class{constructor(type,{detail}){this.type=type;this.detail=detail}};
 try{setWorkspaceRoute({page:'quests',questSlug:'oramond'});assert.equal(calls[0][1].trackerScroll,320);assert.equal(calls[1][3],'/?installed=1#/quests/oramond');setWorkspaceRoute({page:'quests',questSlug:'oramond'});assert.equal(calls.length,3)}finally{delete globalThis.window;delete globalThis.CustomEvent}
});
