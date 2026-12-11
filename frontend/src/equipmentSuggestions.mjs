import {equipmentSlots,equipmentTotals} from './equipment.mjs';
const key=n=>String(n??'').trim().replace(/\s+/g,' ').toLowerCase();
const factor=(item,element)=>item?.enabled!==false&&item?.protections_confirmed===true?1-(item.protections?.[element]??0)/100:1;
export function catalogueEquipment(item){return {name:item.name,enabled:true,armor:item.armor,defense:item.defense,defense_modifier:item.defense_modifier,hands:item.hands??1,offhand_kind:item.offhand_kind??'shield',protections:item.protections,protections_confirmed:true}}
export function suggestEquipment({items,baseline,element,prices=[],world,budget}){
 const priceMap=new Map(prices.filter(p=>key(p.world)===key(world)).map(p=>[key(p.name),p.unit_price]));
 const baseSlots=baseline?.slots??{}, groups=[];let unpriced=0;
 for(const [slot]of equipmentSlots){
  if(slot==='weapon')continue;
  const base=baseSlots[slot];
  if(slot==='offhand'&&(!baseSlots.weapon?.enabled||baseSlots.weapon.hands===2))continue;
  // Keep the user's item; never treat an unconfirmed percentage as verified.
  const keep={item:base,cost:0,factor:factor(base,element),changed:false};
  const choices=[keep];
  for(const row of items.filter(i=>i.slot===slot&&!i.temporary)){
   if(base?.enabled&&key(base.name)===key(row.name))continue;
   const item=catalogueEquipment(row),cost=priceMap.get(key(row.name));
   if(cost===undefined)unpriced++;
   choices.push({item,cost:cost??null,factor:factor(item,element),changed:true});
  }
  groups.push({slot,choices});
 }
 const theoretical={...baseSlots};
 for(const {slot,choices}of groups){const sorted=[...choices].sort((a,b)=>a.factor-b.factor||(b.item?.armor??0)-(a.item?.armor??0)||Number(a.changed)-Number(b.changed));const best=sorted[0];if(best.item)theoretical[slot]=best.item;else delete theoretical[slot]}
 // Pareto frontier: preserve every lower-cost or lower-damage solution. No budget rounding.
 let states=[{cost:0,factor:1,slots:{...baseSlots}}];
 for(const {slot,choices}of groups){
  const next=[];
  for(const state of states)for(const choice of choices){if(choice.cost===null||state.cost+choice.cost>budget)continue;const slots={...state.slots};if(choice.item)slots[slot]=choice.item;else delete slots[slot];next.push({cost:state.cost+choice.cost,factor:state.factor*choice.factor,slots})}
  next.sort((a,b)=>a.cost-b.cost||a.factor-b.factor);states=[];let best=Infinity;
  for(const state of next)if(state.factor<best-1e-12){states.push(state);best=state.factor}
 }
 states.sort((a,b)=>a.factor-b.factor||a.cost-b.cost);const selected=states[0]??{cost:0,slots:baseSlots};
 const changed=slots=>Object.entries(slots).filter(([slot,item])=>key(item.name)!==key(baseSlots[slot]?.name)||item.enabled!==baseSlots[slot]?.enabled).map(([slot,item])=>({slot,item,cost:priceMap.get(key(item.name))??null}));
 const wrap=(slots,cost)=>{const set={id:'preview',name:'Sugestão',slots};return {set,cost,changes:changed(slots),totals:equipmentTotals(set)}};
 const fullChanges=changed(theoretical),fullCost=fullChanges.some(c=>c.cost===null)?null:fullChanges.reduce((v,c)=>v+c.cost,0);
 return {theoretical:wrap(theoretical,fullCost),budget:wrap(selected.slots,selected.cost),unpriced,baseline:equipmentTotals(baseline),partialBaseline:Object.values(baseSlots).some(i=>i.enabled!==false&&!i.protections_confirmed),emptyBaseline:!Object.values(baseSlots).some(i=>i.enabled!==false)};
}
