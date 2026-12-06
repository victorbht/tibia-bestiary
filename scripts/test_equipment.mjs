import{test}from'node:test';import assert from'node:assert/strict';
import{equipmentTotals,parseEquipmentLook}from'../frontend/src/equipment.mjs';
const item=(v={})=>({name:'Item',enabled:true,armor:0,protections_confirmed:true,protections:{physical:10},...v});
test('protections compound, keep vulnerabilities and unrounded intermediate values',()=>{
 const t=equipmentTotals({slots:{head:item({armor:5}),body:item({armor:10}),ring:item({enabled:false,armor:100,protections:{physical:99}})}});
 assert.ok(Math.abs(t.protections.physical-19)<1e-10);assert.equal(t.armor,15);assert.equal(t.count,2);
 assert.ok(Math.abs(equipmentTotals({slots:{body:item({protections:{fire:10}}),head:item({protections:{fire:-10}})}}).protections.fire-1)<1e-10);
 assert.equal(equipmentTotals({slots:{body:item({protections:{death:100}})}}).protections.death,100);
});
test('unknown protections excluded; defense values never summed or converted to reduction',()=>{
 const t=equipmentTotals({slots:{weapon:item({armor:null,defense:30,defense_modifier:3}),offhand:item({defense:40}),body:item({armor:10,protections_confirmed:false,protections:{physical:80}})}});
 assert.equal(t.unknownArmor,1);assert.equal(t.unknownProtections,1);assert.equal(t.defenses.length,2);assert.equal(t.defenses[0].defense,30);assert.ok(Math.abs(t.protections.physical-19)<1e-10);
});
test('Look preserves Def modifiers, negative protection and unknown stats pending confirmation',()=>{
 const v=parseEquipmentLook('You see a test sword (Def:35 +3, protection physical +5%, fire -10%). It is a two-handed weapon.');
 assert.equal(v.name,'test sword');assert.equal(v.defense,35);assert.equal(v.defense_modifier,3);assert.equal(v.armor,null);assert.equal(v.hands,2);assert.deepEqual(v.protections,{physical:5,fire:-10});assert.equal(v.protections_confirmed,false);
 assert.deepEqual(parseEquipmentLook('You see a sword (Atk:100, fire +20).').protections,{});assert.equal(equipmentTotals(undefined).count,0);
});
