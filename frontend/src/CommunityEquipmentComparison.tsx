import {useState} from 'react';
import {LockKeyhole,ShieldCheck,ArrowLeftRight} from 'lucide-react';
import {equipmentTotals,protectionElements,type EquipmentSet} from './equipment.mjs';
import {equipmentSlotDifferences} from './communityEquipmentDiff.mjs';
import type {CatalogEquipment} from './equipmentSuggestions.mjs';
import ProfileEquipmentInventory from './ProfileEquipmentInventory';
import WeaponFacts from './WeaponFacts';
import './communityEquipmentComparison.css';
type Side={set:EquipmentSet|null;weapon:CatalogEquipment|null};
export type EquipmentComparisonData={status:'private'|'shared';mine?:Side;theirs?:Side};
const n=(v:number)=>v.toLocaleString('pt-BR',{maximumFractionDigits:1});
export default function CommunityEquipmentComparison({data,mine,theirs}:{data?:EquipmentComparisonData;mine:string;theirs:string}){
 const [mode,setMode]=useState<'protections'|'totalProtections'>('totalProtections');
 if(!data||data.status!=='shared'||!data.mine||!data.theirs)return <div className="character-profile-empty"><LockKeyhole size={30}/><h4>Equipamentos privados</h4><p>Os dois personagens precisam compartilhar equipamentos em Configurações → Privacidade para usar este comparativo.</p></div>;
 const sides=[data.mine,data.theirs],names=[mine,theirs],totals=sides.map(side=>equipmentTotals(side.set??undefined)),diff=equipmentSlotDifferences(data.mine.set,data.theirs.set);
 return <section className="equipment-community-comparison" aria-label="Comparativo de equipamentos"><header><ArrowLeftRight size={22}/><div><h3>{mine} × {theirs}</h3><p>{diff.filter(d=>d.changed).length} de {diff.length} slots com item, Tier ou imbuements diferentes</p></div></header>
 <div className="equipment-slot-differences" aria-label="Diferenças por slot">{diff.map(d=><span key={d.slot} className={d.changed?'changed':''}>{d.changed?'≠':'='} {d.label}</span>)}</div>
 <section className="equipment-protection-comparison"><h4><ShieldCheck size={19}/> Proteções dos conjuntos</h4><div className="character-profile-tabs"><button aria-pressed={mode==='protections'} onClick={()=>setMode('protections')}>Naturais</button><button aria-pressed={mode==='totalProtections'} onClick={()=>setMode('totalProtections')}>Com imbuements</button></div>
 {totals.some(t=>t.unknownProtections>0)&&<p role="note">Resumo parcial: há itens com proteções ainda não conferidas. As diferenças consideram apenas valores confirmados.</p>}
 {sides.some(s=>!s.set||!Object.keys(s.set.slots).length)&&<p role="note">Um dos personagens não tem equipamentos ativos registrados. Ausência de dados não indica ausência de proteção no jogo.</p>}
 <div className="equipment-protection-rows">{protectionElements.map(([key,label])=>{const values=totals.map((t,i)=>t.count?t[mode][key]:null),delta=values[0]!=null&&values[1]!=null?values[0]-values[1]:null;return <article key={key}><strong>{label}</strong><div>{values.map((v,i)=><div key={i} className={'equipment-protection-line side-'+i}><span>{names[i]}</span><span className="equipment-protection-track" role="meter" aria-valuemin={-100} aria-valuemax={100} aria-valuenow={v??0} aria-label={`${label} · ${names[i]}`}><i className={v!=null&&v<0?'vulnerability':''} style={{width:`${Math.min(100,Math.abs(v??0))}%`}}/></span><b>{v==null?'—':n(v)+'%'}</b></div>)}</div><small>{delta==null?'Sem comparação':(delta>0?'+':'')+n(delta)+' p.p.'}</small></article>})}</div><small>Diferença vista pelo seu personagem. Proteções combinadas multiplicativamente; imbuements considerados conforme o registro.</small></section>
 <div className="equipment-comparison-sides">{sides.map((side,i)=><section key={i}><h4>{names[i]}</h4>{side.set?<><ProfileEquipmentInventory set={side.set} changedSlots={diff.filter(d=>d.changed).map(d=>d.slot)} base={import.meta.env.VITE_API_BASE_URL??'http://127.0.0.1:8000'}/>{side.weapon?<WeaponFacts item={side.weapon}/>:<p className="home-support">Atributos de ataque sem referência no catálogo.</p>}<div className="equipment-comparison-defense"><strong>Armor: {n(totals[i].armor)}{totals[i].unknownArmor>0?' (parcial)':''}</strong>{totals[i].defenses.map(d=><span key={d.slot}>{d.name}: Def {d.defense}{d.modifier!=null?` (${d.modifier>=0?'+':''}${d.modifier})`:''}</span>)}</div></>:<p>Nenhum conjunto ativo registrado.</p>}</section>)}</div>
 <p className="home-support">Defense de cada mão é exibida separadamente. Atk não representa DPS; level, skills e efeitos de combate não entram neste resumo.</p></section>;
}
