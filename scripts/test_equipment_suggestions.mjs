import {test}from'node:test';import assert from'node:assert/strict';
import {suggestEquipment,catalogueEquipment}from'../frontend/src/equipmentSuggestions.mjs';
const item=(name,slot,fire,extra={})=>({name,slot,protections:{fire},armor:0,temporary:false,...extra});
const price=(name,unit_price,world='Yubra')=>({name,unit_price,world,updated_at:'2026-12-06'});
test('budget optimizer finds a joint solution that a greedy item choice misses',()=>{
 const items=[item('A','head',10),item('B','head',8),item('C','legs',9)];
 const result=suggestEquipment({items,element:'fire',prices:[price('A',100),price('B',50),price('C',50)],world:'Yubra',budget:100});
 assert.equal(result.budget.cost,100);assert.deepEqual(result.budget.changes.map(c=>c.item.name),['B','C']);assert.ok(Math.abs(result.budget.totals.protections.fire-16.28)<1e-9);
 assert.equal(result.theoretical.changes[0].item.name,'A');
});
test('unknown and wrong-world prices are excluded; explicit zero counts; equal protection prefers cheaper',()=>{
 const items=[item('No price','head',20),item('Wrong world','head',18),item('Free','head',5),item('Cheap','legs',10),item('Expensive','legs',10)];
 const r=suggestEquipment({items,element:'fire',prices:[price('Wrong world',1,'Antica'),price('Free',0),price('Cheap',25),price('Expensive',30)],world:'Yubra',budget:100});
 assert.equal(r.budget.cost,25);assert.deepEqual(r.budget.changes.map(c=>c.item.name),['Free','Cheap']);assert.equal(r.theoretical.cost,null);
});
test('weapons remain unchanged and two-handed weapons do not receive a shield',()=>{
 const baseline={id:'base',name:'Base',slots:{weapon:{name:'Two-handed sword',enabled:true,hands:2,protections_confirmed:true,protections:{}},ring:{name:'Old ring',enabled:false,protections:{fire:100}}}};
 const r=suggestEquipment({items:[item('Shield','offhand',100)],baseline,element:'fire',world:'Yubra',prices:[price('Shield',0)],budget:0});
 assert.equal(r.budget.set.slots.weapon.name,'Two-handed sword');assert.equal(r.budget.set.slots.offhand,undefined);assert.equal(r.budget.changes.length,0);
});
test('temporary items excluded and an unconfirmed baseline remains flagged partial',()=>{
 const r=suggestEquipment({items:[item('Temporary','head',90,{temporary:true})],baseline:{id:'x',name:'X',slots:{head:{name:'Unknown',enabled:true,protections_confirmed:false,protections:{fire:50}}}},element:'fire',prices:[price('Temporary',0)],world:'Yubra',budget:0});
 assert.equal(r.partialBaseline,true);assert.equal(r.budget.totals.unknownProtections,1);assert.equal(r.budget.changes.length,0);
});
test('frontier matches exhaustive search with exact GP costs',()=>{
 const items=[item('H1','head',2),item('H2','head',8),item('B1','body',6),item('B2','body',10),item('L1','legs',4),item('L2','legs',9)];
 const prices=items.map((i,n)=>price(i.name,[11,37,17,40,13,36][n]));
 for(let budget=0;budget<=110;budget++){
  const r=suggestEquipment({items,prices,world:'Yubra',element:'fire',budget});let factor=1,cost=0;
  for(const h of [null,...items.filter(i=>i.slot==='head')])for(const b of [null,...items.filter(i=>i.slot==='body')])for(const l of [null,...items.filter(i=>i.slot==='legs')]){
   const selected=[h,b,l].filter(Boolean),c=selected.reduce((n,i)=>n+prices.find(p=>p.name===i.name).unit_price,0),f=selected.reduce((n,i)=>n*(1-i.protections.fire/100),1);
   if(c<=budget&&(f<factor-1e-12||Math.abs(f-factor)<1e-12&&c<cost)){factor=f;cost=c}
  }
  assert.equal(r.budget.cost,cost);assert.ok(Math.abs(r.budget.totals.protections.fire-(1-factor)*100)<1e-9);
 }
});

test('catalogue preserves two-handed weapon information',()=>{assert.equal(catalogueEquipment(item('Soulkamas','weapon',0,{hands:2})).hands,2);assert.equal(catalogueEquipment(item('Shield','offhand',5)).hands,1)});
