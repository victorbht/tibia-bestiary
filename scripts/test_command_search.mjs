import{test}from'node:test';import assert from'node:assert/strict';
import{commandResults,isHuntReport,editableTarget}from'../frontend/src/commandSearch.mjs';
test('search is accent-insensitive and does not offer another character selection',()=>{
 const actions=[{id:'quests',label:'Quests e acessos',keywords:'missões',needsCharacter:true}];
 assert.equal(commandResults({actions,query:'missoes',hasCharacter:true})[0].id,'quests');
 assert.equal(commandResults({actions,query:'quests'})[0].disabled,true);
 assert.equal(commandResults({query:'dragon',creatures:[{id:'1',label:'Dragon'}]}).length,0);
 assert.equal(commandResults({query:'dragon',hasCharacter:true,creatures:[{id:'1',label:'Dragon'}]})[0].kind,'creature');
});
test('paste recognises only reports and ignores editable targets',()=>{
 assert.equal(isHuntReport('Session data: From 2026-12-23\nKilled Monsters:\n 10x dragon'),true);
 for(const text of ['Killed Monsters:','session draft','From Monday',null])assert.equal(isHuntReport(text),false);
 assert.equal(editableTarget({closest:()=>({})}),true);assert.equal(editableTarget({}),false);assert.equal(editableTarget(null),false);
});
