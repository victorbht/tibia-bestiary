import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {weaponProfile,equipmentBonuses} from '../frontend/src/weaponProfile.mjs';
const catalogue=JSON.parse(readFileSync(new URL('../backend/app/data/item_catalog.json',import.meta.url),'utf8')).items;
const reference=name=>catalogue.find(item=>item.name===name);
test('elemental melee attack is a sum of physical and elemental attributes, preserving each component',()=>{
 const item=reference('Soulshredder'),before=JSON.stringify(item),view=weaponProfile(item);
 assert.equal(view.attack,57);assert.equal(view.complete,true);assert.equal(view.hands,2);assert.equal(view.kind,'Espada');
 assert.deepEqual(view.parts,[{element:'physical',value:10},{element:'ice',value:47}]);
 assert.equal(JSON.stringify(item),before);
});
test('physical weapons retain attack and one-handed identity without invented elemental damage',()=>{
 const view=weaponProfile({slot:'weapon',category:'Sword Weapons',attack:35,hands:1});
 assert.equal(view.attack,35);assert.equal(view.hands,1);assert.equal(view.complete,true);
 assert.deepEqual(view.parts,[{element:'physical',value:35}]);
});
test('wands and rods show damage ranges instead of summing those ranges into Atk',()=>{
 const view=weaponProfile(reference('Falcon Wand'));
 assert.equal(view.magic,true);assert.equal(view.attack,null);assert.equal(view.damageRange,'86–102');
 assert.equal(view.damageType,'energy');assert.equal(view.range,5);assert.equal(view.hands,null);
 assert.deepEqual(view.parts,[]);
});
test('bows and crossbows keep weapon modifiers separate from ammunition damage',()=>{
 const view=weaponProfile({...reference('Falcon Bow'),attack:7});
 assert.equal(view.usesAmmo,true);assert.equal(view.attackModifier,7);assert.equal(view.attack,null);assert.deepEqual(view.parts,[]);
 assert.equal(weaponProfile({...reference('Cobra Crossbow'),attack:-2}).attackModifier,-2);
 assert.equal(weaponProfile(reference('Falcon Bow')).attackModifier,null);
});
test('missing physical component remains partial; explicit zero remains a known value',()=>{
 const partial=weaponProfile({slot:'weapon',elemental_attack:{fire:40}});
 assert.equal(partial.complete,false);assert.equal(partial.attack,40);assert.equal(partial.parts.some(p=>p.element==='physical'),false);
 assert.equal(weaponProfile({slot:'weapon',attack:0,elemental_attack:{fire:40}}).complete,true);
});
test('invalid attributes never fabricate a complete attack total or a one-handed weapon',()=>{
 for(const attack of [null,undefined,NaN,Infinity,'56',false])assert.equal(weaponProfile({slot:'weapon',attack}).complete,false);
 const view=weaponProfile({slot:'weapon',attack:10,elemental_attack:{physical:10,ice:NaN}});
 assert.equal(view.attack,10);assert.equal(view.complete,false);assert.equal(view.hands,null);
 assert.equal(weaponProfile({slot:'weapon',range:0,hands:3}).range,null);
});
test('non-weapons do not become weapons just because they have bonuses or a damage property',()=>{
 assert.equal(weaponProfile({slot:'offhand',category:'Shields',bonuses:'shielding +3'}).isWeapon,false);
});
test('bonuses preserve English skill names and signs without calculating totals',()=>{
 assert.deepEqual(equipmentBonuses('sword fighting +4, magic level +2\nlife leech amount +5%'),[{label:'sword fighting',value:'+4'},{label:'magic level',value:'+2'},{label:'life leech amount',value:'+5%'}]);
 assert.deepEqual(equipmentBonuses('special effect, speed -5'),[{label:'special effect',value:null},{label:'speed',value:'-5'}]);
 assert.deepEqual(equipmentBonuses(null),[]);
});
