export const equipmentSlots=[['head','Cabeça'],['body','Armadura'],['legs','Pernas'],['feet','Botas'],['weapon','Arma'],['offhand','Escudo / spellbook / aljava'],['neck','Amuleto'],['ring','Anel'],['extra','Acessório']];
export const protectionElements=[['physical','Físico'],['earth','Terra'],['fire','Fogo'],['death','Morte'],['energy','Energia'],['holy','Sagrado'],['ice','Gelo']];
export const protectionImbuements={earth:'Snake Skin',fire:'Dragon Hide',death:'Lich Shroud',energy:'Cloud Fabric',holy:'Demon Presence',ice:'Quara Scale'};
// Basic / Intricate / Powerful. Death differs from the other elements.
// Source: https://tibia.gg/pt-br/wiki/imbuements (checked 2026-12-12).
export const protectionImbuementRates={
 'Snake Skin':{element:'earth',rates:[3,8,15]},'Dragon Hide':{element:'fire',rates:[3,8,15]},
 'Lich Shroud':{element:'death',rates:[2,5,10]},'Cloud Fabric':{element:'energy',rates:[3,8,15]},
 'Demon Presence':{element:'holy',rates:[3,8,15]},'Quara Scale':{element:'ice',rates:[3,8,15]}
};
export function equipmentTotals(set){
 const entries=Object.entries(set?.slots??{}).filter(([,v])=>v.enabled!==false);
 const confirmed=entries.filter(([,v])=>v.protections_confirmed===true);
 const protections=Object.fromEntries(protectionElements.map(([key])=>[key,(1-confirmed.reduce((remaining,[,v])=>remaining*(1-(v.protections?.[key]??0)/100),1))*100]));
 const activeImbuements=[];
 for(const [slot,item]of entries){
  if(!['body','offhand'].includes(slot)||item.offhand_kind==='quiver')continue;
  const seen=new Set();
  for(const imbue of item.imbuements??[]){
   const rule=protectionImbuementRates[imbue.name];
   if(!rule||!Number.isInteger(imbue.rank)||imbue.rank<1||imbue.rank>3||seen.has(imbue.name))continue;
   seen.add(imbue.name);
   activeImbuements.push({slot,item:item.name,name:imbue.name,rank:imbue.rank,element:rule.element,value:rule.rates[imbue.rank-1]});
  }
 }
 const imbuementProtections=Object.fromEntries(protectionElements.map(([key])=>[key,(1-activeImbuements.filter(i=>i.element===key).reduce((remaining,i)=>remaining*(1-i.value/100),1))*100]));
 const totalProtections=Object.fromEntries(protectionElements.map(([key])=>[key,(1-(1-protections[key]/100)*(1-imbuementProtections[key]/100))*100]));
 return {totalProtections,imbuementProtections,activeImbuements,armor:entries.reduce((n,[,v])=>n+(v.armor??0),0),unknownArmor:entries.filter(([,v])=>v.armor==null).length,unknownProtections:entries.length-confirmed.length,protections,count:entries.length,defenses:entries.filter(([key,v])=>['weapon','offhand'].includes(key)&&v.defense!=null).map(([slot,item])=>({slot,name:item.name,defense:item.defense,modifier:item.defense_modifier}))};
}
export function parseEquipmentLook(text){
 const number=(label)=>{const m=text.match(new RegExp('(?:\\b'+label+')\\s*:\\s*(\\d+)','i'));return m?Number(m[1]):null};
 const def=text.match(/\bDef\s*:\s*(\d+)\s*([+-]\s*\d+)?/i);
 const name=text.match(/(?:You see\s+(?:an?\s+)?)([^\n(.]+?)(?:\s*\(|\.)/i)?.[1]?.trim()??'';
 const protections={};const block=text.match(/\bprotection\s+([^)]*)/i)?.[1]??'';
 for(const [key]of protectionElements){const m=block.match(new RegExp('\\b'+key+'\\s*([+-]?\\d+(?:\\.\\d+)?)\\s*%','i'));if(m)protections[key]=Number(m[1])}
 return {name,enabled:true,armor:number('Arm'),defense:def?Number(def[1]):null,defense_modifier:def?.[2]?Number(def[2].replace(/\s/g,'')):null,hands:/\btwo-handed\b/i.test(text)?2:1,offhand_kind:'shield',protections,protections_confirmed:false};
}
