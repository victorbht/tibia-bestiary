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

const {slotCandidates,equipmentUsage}=await import('../frontend/src/equipmentSelection.mjs');
const ref=(name,slot,extra={})=>({name,slot,armor:0,defense:null,defense_modifier:null,hands:1,offhand_kind:'shield',protections:{},imbue_slots:0,bonuses:null,...extra});
const catalog=[ref('One hand','weapon',{category:'Sword Weapons'}),ref('Two hands','weapon',{category:'Sword Weapons',hands:2}),ref('Bow','weapon',{category:'Bows',hands:2}),ref('Shield','offhand'),ref('Quiver','offhand',{offhand_kind:'quiver'}),ref('Helmet','head',{armor:5,imbue_slots:1}),ref('Armor','body',{armor:10,protections:{physical:10},imbue_slots:2,bonuses:'shielding +2'})];
const selected=(name,extra={})=>item({name,catalog_name:name,...extra});
test('slot options respect two hands and quivers without restricting unrelated armor slots',()=>{
 assert.deepEqual(slotCandidates(catalog,'weapon',{slots:{offhand:selected('Shield')}}).map(v=>v.name),['One hand']);
 assert.deepEqual(slotCandidates(catalog,'weapon',{slots:{offhand:selected('Quiver')}}).map(v=>v.name),['Bow']);
 assert.deepEqual(slotCandidates(catalog,'offhand',{slots:{weapon:selected('Two hands')}}).map(v=>v.name),[]);
 assert.deepEqual(slotCandidates(catalog,'offhand',{slots:{weapon:selected('Bow')}}).map(v=>v.name),['Quiver']);
 assert.deepEqual(slotCandidates(catalog,'head',{slots:{weapon:selected('Two hands'),offhand:selected('Shield')}}).map(v=>v.name),['Helmet']);
 assert.equal(slotCandidates(catalog,'weapon',{slots:{offhand:selected('Shield',{enabled:false})}}).length,3);
});
test('usage excludes incompatible and inactive legacy items; catalogue attributes drive the final protection summary',()=>{
 const gear={active_id:'one',sets:[{id:'one',name:'Set',slots:{head:selected('Helmet',{armor:999,tier:1,imbuements:[{name:'Void',rank:3}]}),body:selected('Armor',{armor:999,protections:{physical:99}}),weapon:selected('Other vocation',{armor:999}),ring:selected('Disabled old ring',{enabled:false,armor:999})}}]};
 const before=JSON.stringify(gear),usage=equipmentUsage(gear,catalog),totals=equipmentTotals(usage.validEquipment.sets[0]);
 assert.equal(usage.rows.length,2);assert.equal(usage.disabled,1);assert.equal(usage.issues.length,1);assert.equal(usage.issues[0].slot,'weapon');
 assert.equal(usage.capacity,3);assert.equal(usage.imbuements,1);assert.equal(usage.tiered,1);
 assert.equal(totals.armor,15);assert.ok(Math.abs(totals.protections.physical-10)<1e-10);
 assert.equal(JSON.stringify(gear),before);
});
test('invalid hand combination is flagged and its offhand does not inflate the displayed protections',()=>{
 const usage=equipmentUsage({active_id:'one',sets:[{id:'one',slots:{weapon:selected('Two hands'),offhand:selected('Shield')}}]},catalog);
 assert.equal(usage.issues.length,1);assert.equal(usage.rows.length,1);assert.equal(usage.validEquipment.sets[0].slots.offhand,undefined);
});
test('summary reviews every set while totals and disabled counts describe only the active set',()=>{
 const usage=equipmentUsage({active_id:'one',sets:[{id:'one',slots:{head:selected('Helmet')}},{id:'two',slots:{body:selected('Not compatible'),feet:selected('Inactive',{enabled:false})}}]},catalog);
 assert.equal(usage.issues[0].setId,'two');assert.equal(usage.rows.length,1);assert.equal(usage.disabled,0);
});

const {compareEquipment,presetEquipment}=await import('../frontend/src/equipmentComparison.mjs');
test('comparison compounds multiple item and imbuement replacements rather than adding percentages',()=>{
 const baseline={active_id:'a',sets:[{id:'a',slots:{body:selected('Armor')}}]};
 const after={active_id:'a',sets:[{id:'a',slots:{body:selected('Armor',{imbuements:[{name:'Dragon Hide',rank:3}]}),offhand:selected('Shield',{imbuements:[{name:'Dragon Hide',rank:3}]})}}]};
 const enriched=catalog.map(row=>['body','offhand'].includes(row.slot)?{...row,imbue_slots:2}:row);
 const data=compareEquipment(baseline,after,enriched,[],'Deslumbra');
 assert.equal(data.changes.length,2);assert.equal(data.before.totalProtections.fire,0);assert.ok(Math.abs(data.after.totalProtections.fire-27.75)<1e-10);
});
test('purchase comparison uses latest same-world quotes, preserves zero, and excludes imbue-only changes from purchases',()=>{
 const before={active_id:'a',sets:[{id:'a',slots:{head:selected('Helmet')}}]};
 const after={active_id:'a',sets:[{id:'a',slots:{head:selected('Helmet',{imbuements:[{name:'Void',rank:3}]}),body:selected('Armor'),offhand:selected('Shield')}}]};
 const prices=[{name:'Armor',world:'Antica',unit_price:1,updated_at:'2026-12-21'},{name:'Armor',world:'Deslumbra',unit_price:50,updated_at:'2026-12-19'},{name:'Armor',world:'Deslumbra',unit_price:100,updated_at:'2026-12-20'},{name:'Shield',world:'Deslumbra',unit_price:0,updated_at:'2026-12-20'}];
 const data=compareEquipment(before,after,catalog,prices,'deslumbra');
 assert.equal(data.cost,100);assert.equal(data.unknownPrices,0);assert.equal(data.changes.filter(row=>row.purchase).length,2);
 assert.equal(compareEquipment(before,after,catalog,[],'Deslumbra').unknownPrices,2);
});
test('preset imbuements respect options and capacity and do not mutate the source preset',()=>{
 const preset={items:[{...catalog[5],imbuement_options:['Void'],imbuement_max_rank:{Void:2}},{...catalog[6],imbuement_options:['Vampirism']}]};
 const snapshot=JSON.stringify(preset),plain=presetEquipment(preset),imbued=presetEquipment(preset,true);
 assert.deepEqual(plain.head.imbuements,[]);assert.deepEqual(imbued.head.imbuements,[{name:'Void',rank:2}]);
 assert.equal(imbued.body.imbuements[0].name,'Vampirism');assert.equal(JSON.stringify(preset),snapshot);
});
test('invalid old potency is flagged and excluded until the user fixes the item',()=>{
 const refs=[{...catalog[5],imbuement_options:['Void'],imbuement_max_rank:{Void:2},max_tier:2}];
 const usage=equipmentUsage({active_id:'a',sets:[{id:'a',slots:{head:selected('Helmet',{imbuements:[{name:'Void',rank:3}]})}}]},refs);
 assert.equal(usage.issues.length,1);assert.equal(usage.rows.length,0);
});
