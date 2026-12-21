import {catalogueEquipment} from './equipmentSuggestions.mjs';
const key=value=>String(value??'').trim().toLowerCase().replace(/\s+/g,' ').replace(/^(a|an) /,'');
export function equipmentReference(item,catalog,slot){return item?catalog.find(row=>row.slot===slot&&key(row.name)===key(item.catalog_name||item.name)):undefined}
export function equipmentPairError(weapon,offhand){
 if(!weapon||!offhand)return '';
 if(offhand.offhand_kind==='quiver')return ['Bows','Crossbows'].includes(weapon.category)?'':'Aljava requer bow ou crossbow.';
 return weapon.hands===2?'Arma de duas mãos ocupa o espaço do escudo ou spellbook.':'';
}
export function slotCandidates(catalog,slot,set){
 const weapon=set?.slots?.weapon,offhand=set?.slots?.offhand;
 const otherWeapon=weapon?.enabled===false?undefined:equipmentReference(weapon,catalog,'weapon');
 const otherOffhand=offhand?.enabled===false?undefined:equipmentReference(offhand,catalog,'offhand');
 return catalog.filter(row=>row.slot===slot&&(!['weapon','offhand'].includes(slot)||!equipmentPairError(slot==='weapon'?row:otherWeapon,slot==='offhand'?row:otherOffhand)));
}
export function equipmentUsage(equipment,catalog){
 const issues=[],validSets=[],activeRows=[];
 let disabled=0,capacity=0,unknownCapacity=0,imbuements=0,tiered=0;
 for(const set of equipment.sets??[]){
  const slots={},rows=[];
  for(const [slot,item]of Object.entries(set.slots??{})){
   if(item.enabled===false){if(set.id===equipment.active_id)disabled++;continue}
   const reference=equipmentReference(item,catalog,slot);
   if(!reference){issues.push({setId:set.id,slot,name:item.name,reason:'Fora das opções da vocação, level ou slot. Selecione um item compatível ou desative-o.'});continue}
   const imbues=item.imbuements??[];
   if((reference.max_tier!=null&&(item.tier??0)>reference.max_tier)||imbues.length>(reference.imbue_slots??0)||new Set(imbues.map(i=>i.name)).size!==imbues.length||imbues.some(i=>!Number.isInteger(i.rank)||i.rank<1||i.rank>(reference.imbuement_max_rank?.[i.name]??3)||(reference.imbuement_options&&!reference.imbuement_options.includes(i.name)))){
    issues.push({setId:set.id,slot,name:item.name,reason:'Confira o Tier, os slots e a potência dos imbuements permitidos para este item.'});continue;
   }
   const normalized={...item,...catalogueEquipment(reference),catalog_name:reference.name,tier:item.tier??0,imbuements:item.imbuements??[]};
   slots[slot]=normalized;rows.push({slot,item:normalized,reference});
  }
  const conflict=equipmentPairError(rows.find(row=>row.slot==='weapon')?.reference,rows.find(row=>row.slot==='offhand')?.reference);
  if(conflict){issues.push({setId:set.id,slot:'offhand',name:slots.offhand.name,reason:conflict});delete slots.offhand}
  validSets.push({...set,slots});
  if(set.id===equipment.active_id)for(const row of rows){
   if(!slots[row.slot])continue;
   activeRows.push(row);imbuements+=row.item.imbuements.length;tiered+=Number(row.item.tier>0);
   if(row.reference.imbue_slots==null)unknownCapacity++;else capacity+=row.reference.imbue_slots;
  }
 }
 return {validEquipment:{...equipment,sets:validSets},issues,rows:activeRows,disabled,capacity,unknownCapacity,imbuements,tiered};
}
