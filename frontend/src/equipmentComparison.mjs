import {equipmentTotals} from './equipment.mjs';
import {equipmentUsage} from './equipmentSelection.mjs';
import {catalogueEquipment} from './equipmentSuggestions.mjs';
const key=value=>String(value??'').trim().toLowerCase().replace(/\s+/g,' ').replace(/^(a|an) /,'');
const identity=item=>JSON.stringify(item?{name:key(item.catalog_name||item.name),enabled:item.enabled!==false,tier:item.tier??0,imbuements:[...(item.imbuements??[])].sort((a,b)=>a.name.localeCompare(b.name))}:null);
export function presetEquipment(preset,includeImbuements=false){
 const slots={};
 for(const ref of preset.items){
  const preferences=ref.slot==='head'?['Void']:ref.slot==='body'?['Vampirism']:ref.slot==='weapon'?['Strike','Void','Vampirism']:[];
  const imbuements=includeImbuements?preferences.filter(name=>ref.imbuement_options.includes(name)).slice(0,ref.imbue_slots??0).map(name=>({name,rank:Math.min(3,ref.imbuement_max_rank?.[name]??3)})):[];
  slots[ref.slot]={...catalogueEquipment(ref),catalog_name:ref.name,tier:0,imbuements};
 }
 return slots;
}
export function compareEquipment(before,after,catalog,prices=[],world=''){
 const oldUsage=equipmentUsage(before,catalog),newUsage=equipmentUsage(after,catalog);
 const oldSet=oldUsage.validEquipment.sets?.find(set=>set.id===before.active_id),newSet=newUsage.validEquipment.sets?.find(set=>set.id===after.active_id);
 const oldOriginal=before.sets?.find(set=>set.id===before.active_id),newOriginal=after.sets?.find(set=>set.id===after.active_id);
 const priceMap=new Map();
 for(const price of prices){
  if(key(price.world)!==key(world)||typeof price.unit_price!=='number'||!Number.isFinite(price.unit_price)||price.unit_price<0)continue;
  const current=priceMap.get(key(price.name));
  if(!current||String(price.updated_at??'')>String(current.updated_at??''))priceMap.set(key(price.name),price);
 }
 const changes=[];let cost=0,unknownPrices=0;
 for(const slot of new Set([...Object.keys(oldOriginal?.slots??{}),...Object.keys(newOriginal?.slots??{})])){
  const previous=oldOriginal?.slots?.[slot],next=newOriginal?.slots?.[slot];
  if(identity(previous)===identity(next))continue;
  const purchase=!!next&&next.enabled!==false&&(!previous||key(previous.catalog_name||previous.name)!==key(next.catalog_name||next.name));
  const quote=purchase?priceMap.get(key(next.catalog_name||next.name)):null;
  if(purchase){if(quote)cost+=quote.unit_price;else unknownPrices++}
  changes.push({slot,before:previous??null,after:next??null,purchase,price:quote?.unit_price??null,priceUpdatedAt:quote?.updated_at??null});
 }
 return {before:equipmentTotals(oldSet),after:equipmentTotals(newSet),changes,cost,unknownPrices,baselineMissing:!oldUsage.rows.length,issues:[...oldUsage.issues,...newUsage.issues]};
}
