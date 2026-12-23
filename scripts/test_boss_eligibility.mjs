import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bossReadiness} from '../frontend/src/bossEligibility.ts';
import {compareNextBossReward} from '../frontend/src/bossObjectives.ts';
const boss={name:'Oberon',required_level:250,recommended_level:300};
const char={id:1,level:270};
const step={key:'falcon:oberon',quest_slug:'falcon',quest_name:'Falcon',title:'Sala de Oberon',unlocked:true};
function checklist(status='unlocked',unlocked=true,questStatus='in_progress'){
 return {character:{id:1},quests:[{slug:'falcon',status:questStatus}],boss_access:{oberon:{status,requirements:[{...step,unlocked}]}}};
}
test('confirmed level and checklist allow planning without turning recommendation into a gate',()=>{
 const result=bossReadiness(boss,char,checklist());
 assert.equal(result.status,'ready');assert.equal(result.belowRecommended,true);
 assert.equal(result.level,'met');assert.deepEqual(result.missing,[]);
});
test('confirmed minimum blocks an underlevel character even with unlocked quests',()=>{
 assert.equal(bossReadiness(boss,{...char,level:249},checklist()).status,'level_blocked');
 assert.equal(bossReadiness(boss,{...char,level:249},null).status,'level_blocked');
});
test('unknown minimum is not replaced by recommendation, kills or the character level',()=>{
 for(const required_level of [null,undefined,-1,NaN])assert.equal(bossReadiness({...boss,required_level,kills:999},char,checklist()).status,'unconfirmed');
 for(const level of [0,NaN])assert.equal(bossReadiness(boss,{...char,level},checklist()).status,'unconfirmed');
});
test('missing and stale checklist data never unlocks another character',()=>{
 for(const data of [null,{...checklist(),character:{id:2}},{...checklist(),boss_access:{}}])assert.equal(bossReadiness(boss,char,data).status,'unconfirmed');
 assert.equal(bossReadiness(boss,null,checklist()).status,'unconfirmed');
});
test('known missing access and unknown quest progress remain distinct',()=>{
 const pending=bossReadiness(boss,char,checklist('pending',false,'not_started'));
 assert.equal(pending.status,'access_pending');assert.equal(pending.missing[0].confirmed,true);
 assert.equal(pending.missing[0].key,'falcon:oberon');
 assert.equal(bossReadiness(boss,char,checklist('unknown',false,'unknown')).status,'unconfirmed');
});
test('completed requirements do not erase conditions or seasonal availability',()=>{
 const data=checklist('conditional');data.boss_access.oberon.conditions=['Pagar a entrada'];
 assert.equal(bossReadiness(boss,char,data).status,'conditional');
 for(const type of ['event','raid'])assert.equal(bossReadiness({...boss,appearance_types:[type]},char,checklist()).status,'conditional');
});
test('evaluation stays read-only and responds to checklist corrections',()=>{
 const data=checklist();const before=JSON.stringify(data);
 bossReadiness(boss,char,data);assert.equal(JSON.stringify(data),before);
 data.boss_access.oberon.status='pending';data.boss_access.oberon.requirements[0].unlocked=false;
 assert.equal(bossReadiness(boss,char,data).status,'access_pending');
});
const stages={boss_id:1,name:'Example',kills:0,stage_1_kills:5,stage_2_kills:20,stage_3_kills:60,stage_1_points:10,stage_2_points:30,stage_3_points:60};
test('reward order compares next milestone rather than final completion and keeps completed bosses last',()=>{
 const close={...stages,boss_id:2,kills:19},far={...stages,kills:3},complete={...stages,boss_id:3,kills:60};
 assert.deepEqual([complete,far,close].sort(compareNextBossReward).map(b=>b.boss_id),[2,1,3]);
 const first={...stages,name:'A',kills:4},reward={...stages,name:'Z',kills:19};
 assert.ok(compareNextBossReward(reward,first)<0);
 assert.equal(Number.isNaN(compareNextBossReward(complete,complete)),false);
});
