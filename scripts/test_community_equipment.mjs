import {test} from 'node:test';
import assert from 'node:assert/strict';
import {equipmentSlotDifferences} from '../frontend/src/communityEquipmentDiff.mjs';
import {equipmentTotals} from '../frontend/src/equipment.mjs';
const set=item=>({slots:{body:item}});
test('same item and unordered imbuements compare equally, Tier differs',()=>{
 const item={name:'Falcon Plate',imbuements:[{name:'Void',rank:3},{name:'Dragon Hide',rank:2}]};
 assert.equal(equipmentSlotDifferences(set(item),set({...item,imbuements:[...item.imbuements].reverse()})).filter(d=>d.changed).length,0);
 assert.deepEqual(equipmentSlotDifferences(set(item),set({...item,tier:1})).filter(d=>d.changed).map(d=>d.slot),['body']);
});
test('disabled equipment is empty and aliases compare by catalogue name',()=>{
 assert.equal(equipmentSlotDifferences(set({name:'Plate',enabled:false}),null).some(d=>d.changed),false);
 assert.equal(equipmentSlotDifferences(set({name:'Alias',catalog_name:'Falcon Plate'}),set({name:'Falcon Plate'})).some(d=>d.changed),false);
 assert.equal(equipmentSlotDifferences(set({name:'Plate'}),null).filter(d=>d.changed).length,1);
});
test('natural and imbued totals compose without summing defenses',()=>{
 const total=equipmentTotals({slots:{body:{name:'A',protections_confirmed:true,protections:{fire:10},imbuements:[{name:'Dragon Hide',rank:3}]},offhand:{name:'B',protections_confirmed:true,protections:{fire:10},defense:30},weapon:{name:'C',defense:40}}});
 assert.ok(Math.abs(total.protections.fire-19)<1e-8);
 assert.ok(Math.abs(total.totalProtections.fire-31.15)<1e-8);
 assert.deepEqual(total.defenses.map(d=>d.defense),[30,40]);
 assert.equal(total.unknownProtections,1);
});
