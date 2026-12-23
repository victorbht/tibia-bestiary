import WeaponFacts from './WeaponFacts';
import {ShieldCheck,Gem,Layers,Shirt} from 'lucide-react';
import {useState} from 'react';
import {equipmentSlots} from './equipment.mjs';
import type {EquipmentUsage} from './equipmentSelection.mjs';
import ImbuementIcon from './ImbuementIcon';
function ItemSprite({name,base}:{name:string;base:string}){const[failed,setFailed]=useState(false);return failed?<Shirt size={26}/>:<img src={`${base}/creatures/item-sprites/${encodeURIComponent(name)}`} alt="" loading="lazy" onError={()=>setFailed(true)}/>}
export default function EquipmentUsageSummary({usage,base,saved}:{usage:EquipmentUsage;base:string;saved:boolean}){
 const bonuses=usage.rows.filter(row=>row.reference.bonuses);
 return <section className="gear-usage" aria-label="Utilização do conjunto">
  <header><div><h4>Resumo do conjunto</h4><small>{saved?'Conjunto salvo':'Prévia das escolhas · salve para registrar'}</small></div><ShieldCheck size={23}/></header>
  <div className="gear-usage-metrics"><article><Shirt size={19}/><strong>{usage.rows.length}</strong><span>itens ativos compatíveis</span></article><article><Gem size={19}/><strong>{usage.imbuements}<small> / {usage.capacity}{usage.unknownCapacity?'+':''}</small></strong><span>imbuements configurados / slots</span></article><article><Layers size={19}/><strong>{usage.tiered}</strong><span>itens com Tier</span></article></div>
  <div className="gear-usage-items">{equipmentSlots.flatMap(([slot,label])=>{const row=usage.rows.find(row=>row.slot===slot);return row?[<article key={slot}><span className="gear-sprite"><ItemSprite key={row.item.name} name={row.item.name} base={base}/></span><div><small>{label}</small><strong>{row.item.name}</strong><small>{row.item.tier?`Tier ${row.item.tier}`:'Sem Tier'}{row.reference.temporary?' · temporário':''}</small><WeaponFacts item={row.reference} compact/></div><div className="gear-usage-imbues">{row.item.imbuements?.map(imbue=><span key={imbue.name} title={`${imbue.name} · ${['Basic','Intricate','Powerful'][imbue.rank-1]}`}><ImbuementIcon name={imbue.name} tier={imbue.rank-1}/><small>{imbue.name}</small></span>)}</div></article>]:[]})}</div>
  {!usage.rows.length&&<p>Escolha os equipamentos do conjunto para visualizar os efeitos.</p>}
  {usage.disabled>0&&<small>{usage.disabled} item(ns) desativado(s), fora dos cálculos.</small>}
  {usage.unknownCapacity>0&&<small>Slots de {usage.unknownCapacity} item(ns) não estão confirmados no catálogo.</small>}
  {!!bonuses.length&&<details><summary>Bônus e skills dos itens</summary>{bonuses.map(row=><p key={row.slot}><strong>{row.item.name}:</strong> {row.reference.bonuses}</p>)}<small>Valores por item. Efeitos percentuais, Tier e chances especiais não são somados como dano ou proteção.</small></details>}
 </section>
}
