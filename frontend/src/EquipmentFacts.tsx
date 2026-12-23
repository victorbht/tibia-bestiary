import WeaponFacts from './WeaponFacts';
import {equipmentBonuses} from './weaponProfile.mjs';
import {Shield,Swords,Sparkles,Gem,Clock,Battery,Target,Hand,GraduationCap,Users,Flame,Snowflake,Skull,Zap,Leaf,Sun,Layers} from 'lucide-react';
import type {CatalogEquipment} from './equipmentSuggestions.mjs';
import {protectionElements} from './equipment.mjs';
import './equipmentFacts.css';
const elements:Record<string,typeof Shield>={physical:Swords,earth:Leaf,fire:Flame,death:Skull,energy:Zap,holy:Sun,ice:Snowflake};
const label=(key:string)=>protectionElements.find(([k])=>k===key)?.[1]??key;
const num=(n:number)=>n.toLocaleString('pt-BR',{maximumFractionDigits:2});
function duration(value:string){return value.replace(/\bminutes?\b/gi,'min').replace(/\bhours?\b/gi,'h').replace(/\bseconds?\b/gi,'s').replace(/\bdays?\b/gi,'dias')}
export default function EquipmentFacts({item}:{item:CatalogEquipment}){
 const protections=Object.entries(item.protections).filter((entry):entry is [string,number]=>typeof entry[1]==='number');
 const attacks=[...(item.attack!=null?[['physical',item.attack] as const]:[]),...Object.entries(item.elemental_attack??{})];
 return <div className="equipment-facts">
 <div className="equipment-requirements"><span><GraduationCap size={17}/>{item.level?`Level ${item.level}+`:'Sem level mínimo'}</span><span><Users size={17}/>{item.vocations.length?item.vocations.map(v=>v.charAt(0).toUpperCase()+v.slice(1)).join(' · '):'Todas as vocações'}</span>{item.hands&&item.slot!=='weapon'&&<span><Hand size={17}/>{item.hands===2?'Duas mãos':'Uma mão'}</span>}</div>
 {item.slot==='weapon'&&<WeaponFacts item={item}/>}
 {[item.armor,item.defense,item.defense_modifier,item.classification,item.imbue_slots].some(v=>v!=null)&&<section className="equipment-attributes" aria-label="Atributos do equipamento">
 {item.armor!=null&&<article><Shield/><small>Armor</small><strong>{item.armor}</strong></article>}
 {(item.defense!=null||item.defense_modifier!=null)&&<article><Shield/><small>Defense (Def)</small><strong>{item.defense??'—'}</strong>{item.defense_modifier!=null?<small>Modificador <b>{item.defense_modifier>=0?'+':''}{item.defense_modifier}</b></small>:<small>Valor do item</small>}</article>}
 {item.classification!=null&&<article><Layers/><small>Classificação</small><strong>{item.classification}</strong></article>}
 {item.imbue_slots!=null&&<article><Gem/><small>Slots de imbuement</small><strong>{item.imbue_slots}</strong><div className="equipment-sockets" aria-label={`${item.imbue_slots} slots disponíveis no item`}>{item.imbue_slots===0?<small>Sem slots</small>:Array.from({length:Math.min(10,item.imbue_slots)},(_,i)=><span key={i}><Gem size={16}/></span>)}</div></article>}
 </section>}
 {item.slot!=='weapon'&&!!attacks.length&&<section><h4><Swords size={18}/> Ataque</h4><div className="equipment-elements">{attacks.map(([key,value])=>{const Icon=elements[key]??Swords;return <article key={key} className={`equipment-element ${key}`}><Icon size={19}/><span>{label(key)}</span><strong>{num(value)}</strong></article>})}</div></section>}
 {item.slot!=='weapon'&&(item.damage_type||item.damage_range||item.range!=null)&&<div className="equipment-requirements"><span><Target size={17}/>{item.damage_type?label(item.damage_type):'Dano'}{item.damage_range?` · ${item.damage_range}`:''}</span>{item.range!=null&&<span>Alcance: {item.range} sqm</span>}</div>}
 {!!protections.length&&<section><h4><Shield size={18}/> Proteções</h4><div className="equipment-elements">{protections.map(([key,value])=>{const Icon=elements[key]??Shield;return <article key={key} className={`equipment-element ${key} ${value<0?'penalty':''}`}><Icon size={19}/><span>{label(key)}</span><strong>{value>0?'+':''}{num(value)}%</strong><div className="equipment-protection-track" aria-hidden="true"><i style={{width:`${Math.min(100,Math.abs(value))}%`}}/></div>{value<0&&<small>Aumenta o dano recebido</small>}</article>})}</div></section>}
 {item.bonuses&&<section><h4><Sparkles size={18}/> Bônus e skills</h4><div className="equipment-bonuses">{equipmentBonuses(item.bonuses).map((bonus,i)=>{const Icon=/distance/i.test(bonus.label)?Target:/sword|axe|club|fist/i.test(bonus.label)?Swords:/shield/i.test(bonus.label)?Shield:Sparkles;return <span key={i}><Icon size={14}/><span>{bonus.label}</span>{bonus.value&&<b>{bonus.value}</b>}</span>})}</div></section>}
 {(item.charges!=null||item.duration||item.temporary)&&<section className="equipment-lifetime"><h4><Clock size={18}/> Cargas e duração</h4><div>{item.charges!=null&&<article><Battery size={22}/><span><strong>{item.charges}</strong><small>Cargas da referência</small></span></article>}{item.duration&&<article><Clock size={22}/><span><strong>{duration(String(item.duration))}</strong><small>Duração da referência</small></span></article>}</div><small>{item.charges==null&&!item.duration?'Item temporário ou em forma ativada; a fonte não informa cargas ou duração.':'Dados do tipo de item, não as cargas ou o tempo restante do seu equipamento.'}</small></section>}
 <small className="equipment-data-note">Somente atributos cadastrados são exibidos; dados ausentes não significam zero. Armor, Defense e proteções são distintos e não representam a defesa total do personagem.</small>
 </div>
}
