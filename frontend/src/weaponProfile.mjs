const finite=value=>typeof value==='number'&&Number.isFinite(value);
const elements=['earth','fire','death','energy','holy','ice'];
const categories={'Sword Weapons':'Espada','Axe Weapons':'Machado','Club Weapons':'Clava','Distance Weapons':'Distância','Throwing Weapons':'Arremesso','Fist Fighting Weapons':'Fist Fighting',Bows:'Arco',Crossbows:'Besta',Wands:'Wand',Rods:'Rod'};
const types={sword:'Espada',axe:'Machado',club:'Clava',distance:'Distância',fist:'Fist Fighting','fist fighting':'Fist Fighting'};
export function weaponProfile(item){
 const isWeapon=item.slot==='weapon';
 const usesAmmo=['Bows','Crossbows'].includes(item.category);
 const magic=['Wands','Rods'].includes(item.category);
 const physical=finite(item.attack)&&item.attack>=0?item.attack:null;
 const raw=Object.entries(item.elemental_attack??{});
 const elemental=raw.filter(([element,value])=>elements.includes(element)&&finite(value)&&value>0).map(([element,value])=>({element,value}));
 const invalid=raw.some(([element,value])=>!elements.includes(element)||!finite(value)||value<0);
 const parts=[...(physical!==null?[{element:'physical',value:physical}]:[]),...elemental];
 const sum=parts.reduce((total,part)=>total+part.value,0);
 return {isWeapon,usesAmmo,magic,kind:categories[item.category]??types[String(item.weapon_type??'').toLowerCase()]??'Arma',
  hands:item.hands===1||item.hands===2?item.hands:null,
  range:finite(item.range)&&item.range>0?item.range:null,
  parts:usesAmmo||magic?[]:parts,
  attack:!usesAmmo&&!magic&&parts.length?sum:null,
  complete:!usesAmmo&&!magic&&physical!==null&&!invalid,
  attackModifier:usesAmmo&&finite(item.attack)?item.attack:null,
  damageType:typeof item.damage_type==='string'&&item.damage_type.trim()?item.damage_type.trim():null,
  damageRange:typeof item.damage_range==='string'&&item.damage_range.trim()?item.damage_range.trim().replace(/(\d)\s*-\s*(\d)/g,'$1–$2'):null};
}
export function equipmentBonuses(value){
 return String(value??'').split(/,\s*|\n/).map(s=>s.trim()).filter(Boolean).map(text=>{
  const match=text.match(/^(.*?)\s+([+-]\d+(?:\.\d+)?%?)$/);
  return {label:match?match[1]:text,value:match?match[2]:null};
 });
}
