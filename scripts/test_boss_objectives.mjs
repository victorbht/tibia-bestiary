import {test} from 'node:test';
import assert from 'node:assert/strict';
import {nextBossStage,closestBossStages} from '../frontend/src/bossObjectives.ts';
const boss={boss_id:1,name:'Archfoe',kills:0,stage_1_kills:5,stage_2_kills:20,stage_3_kills:60,stage_1_points:10,stage_2_points:30,stage_3_points:60};
test('targets the next reward, not the final completion',()=>{
 assert.deepEqual(nextBossStage({...boss,kills:4}),{stage:1,goal:5,remaining:1,points:10,percent:80});
 assert.equal(nextBossStage({...boss,kills:5}).remaining,15);
 assert.equal(nextBossStage({...boss,kills:20}).points,60);
 assert.equal(nextBossStage({...boss,kills:60}),null);
 assert.equal(nextBossStage({...boss,kills:100}),null);
});
test('ranks by kills to next stage and excludes completed and unstarted',()=>{
 const close={...boss,boss_id:2,name:'Second',kills:19};
 const far={...boss,kills:3};
 assert.deepEqual(closestBossStages([far,{...boss,kills:0},close,{...boss,kills:70}]),[close,far]);
 assert.equal(far.kills,3);
});
test('supports Bane and Nemesis milestones and rewards',()=>{
 assert.equal(nextBossStage({...boss,kills:24,stage_1_kills:25,stage_2_kills:100,stage_3_kills:300,stage_1_points:5}).points,5);
 assert.equal(nextBossStage({...boss,kills:3,stage_1_kills:1,stage_2_kills:3,stage_3_kills:5}).remaining,2);
});
