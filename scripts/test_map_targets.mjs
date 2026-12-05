import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mapNameKey,closestMapIds,pointTargets,coveredTargetIds} from '../frontend/src/mapTargets.mjs';
const row=(id,name,kills=1,goal=100)=>({creature_id:id,name,kills,kills_required:goal,completed:kills>=goal});
const rows=[row(1,'Werefox',969,1000),row(2,'Vampire',1000,1000),row(3,'War Golem',0,1000),row(4,'Crypt Shambler',95,100)];
const indexed=new Map(rows.map(r=>[mapNameKey(r.name),r]));
const point={spots:[{creatures:[{name:'WEREFOX'},{name:'Vampire'}]},{creatures:[{name:'Werefox'},{name:'Missing'}]}]};
test('nearest completion counts only started incomplete species and limits the selection',()=>{
 assert.deepEqual([...closestMapIds(rows)],[4,1]);assert.deepEqual([...closestMapIds(rows,1)],[4]);assert.deepEqual([...closestMapIds([])],[]);
});
test('one point can serve weekly and objectives without duplicating species, including complete weekly targets',()=>{
 const result=pointTargets(point,indexed,new Set([1,2]),new Set([1]),closestMapIds(rows));
 assert.deepEqual(result.weekly.map(r=>r.creature_id),[1,2]);assert.deepEqual(result.objectives.map(r=>r.creature_id),[1]);assert.deepEqual(result.close.map(r=>r.creature_id),[1]);
 assert.equal(result.weekly[1].completed,true);
});
test('coverage counts unique targets, not the number of entrances or respawns',()=>{
 assert.deepEqual([...coveredTargetIds([point,point],indexed,new Set([1,2,3]))],[1,2]);
 const empty=pointTargets(point,indexed,new Set(),new Set(),new Set());assert.deepEqual(empty,{weekly:[],objectives:[],close:[]});
});
