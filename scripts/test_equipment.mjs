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
test('natural protections remain separate; multiple protection imbuements compound on remaining damage',()=>{
 const t=equipmentTotals({slots:{head:item({protections:{fire:10}}),body:item({protections:{physical:12},imbuements:[{name:'Dragon Hide',rank:3}]}),offhand:item({protections:{physical:5},imbuements:[{name:'Dragon Hide',rank:3}]})}});
 assert.ok(Math.abs(t.protections.fire-10)<1e-10);
 assert.ok(Math.abs(t.imbuementProtections.fire-27.75)<1e-10);
 assert.ok(Math.abs(t.totalProtections.fire-34.975)<1e-10);
 assert.equal(t.activeImbuements.length,2);
 assert.ok(Math.abs(t.totalProtections.physical-t.protections.physical)<1e-10);
});
test('death uses 2/5/10; other elemental wards use 3/8/15 at their respective ranks',()=>{
 for(const [name,element,rates]of [['Lich Shroud','death',[2,5,10]],['Dragon Hide','fire',[3,8,15]],['Snake Skin','earth',[3,8,15]],['Cloud Fabric','energy',[3,8,15]],['Demon Presence','holy',[3,8,15]],['Quara Scale','ice',[3,8,15]]]){
  for(let rank=1;rank<=3;rank++){
   const t=equipmentTotals({slots:{body:item({protections:{},imbuements:[{name,rank}]})}});
   assert.ok(Math.abs(t.totalProtections[element]-rates[rank-1])<1e-10);
  }
 }
});
test('disabled items, non-protection imbuements and Tier never add resistance',()=>{
 const t=equipmentTotals({slots:{body:item({protections:{},tier:10,imbuements:[{name:'Vampirism',rank:3},{name:'Blockade',rank:3}]}),offhand:item({enabled:false,imbuements:[{name:'Lich Shroud',rank:3}]})}});
 assert.equal(t.activeImbuements.length,0);assert.deepEqual(t.totalProtections,t.protections);
});
test('partial base protection, vulnerability and invalid imported ranks do not cause additive math or NaN',()=>{
 const t=equipmentTotals({slots:{head:item({protections:{fire:-10}}),body:item({protections_confirmed:false,protections:{fire:90},imbuements:[{name:'Dragon Hide',rank:3},{name:'Dragon Hide',rank:3},{name:'Lich Shroud',rank:0},{name:'Snake Skin',rank:4}]})}});
 assert.equal(t.unknownProtections,1);assert.equal(t.activeImbuements.length,1);
 assert.ok(Math.abs(t.totalProtections.fire-6.5)<1e-10);
 assert.equal(equipmentTotals(undefined).totalProtections.fire,0);
});
