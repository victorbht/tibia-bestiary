import{Flame,Snowflake,Skull,Zap,Leaf,Sun,Swords,ShieldCheck,ShieldOff,ArrowUpRight,Minus,HelpCircle,Target}from'lucide-react';
import{damageElements,damageState,damageLabels,bestReceivedDamage}from'./damageModifiers';
const icons={physical:Swords,earth:Leaf,fire:Flame,death:Skull,energy:Zap,holy:Sun,ice:Snowflake};
const stateIcons={immune:ShieldOff,resistant:ShieldCheck,vulnerable:ArrowUpRight,neutral:Minus,unknown:HelpCircle,uncertain:HelpCircle};
const number=(value:number)=>value.toLocaleString('pt-BR',{maximumFractionDigits:2});
export default function ElementalDamage({values,uncertain=[],highlightBest=false}:{values:Record<string,number|null|undefined>;uncertain?:readonly string[];highlightBest?:boolean}){
 const best=bestReceivedDamage(values,uncertain);
 const scale=Math.max(200,...damageElements.map(element=>values[element.key]).filter((value):value is number=>typeof value==='number'&&Number.isFinite(value)&&value>=0));
 return <section className="element-damage" aria-label="Dano recebido por elemento"><header><div><h4><ShieldCheck size={18}/> Dano recebido por elemento</h4><p>100% é dano normal. Abaixo disso há resistência; acima, vulnerabilidade.</p></div></header>
 {highlightBest&&<div className={`element-best-summary ${best.maximum===null||best.maximum===0?'unavailable':''}`}><Target size={21}/><div><strong>{best.maximum===null?'Sem dados confirmados para comparar':best.maximum===0?'Imune aos tipos de dano confirmados':best.allEqual?'Empate entre os tipos de dano confirmados':best.keys.length>1?'Tipos com maior dano recebido':'Tipo com maior dano recebido'}</strong><p>{best.keys.length>0?`${best.names.join(' · ')} — ${number(best.maximum!)}% recebido`:'Nenhum tipo de dano pode ser recomendado com estes dados.'}</p>{best.partial&&<small>Comparação parcial: dados ausentes ou não confirmados ficam de fora.</small>}</div></div>}
 <div className="element-damage-grid">{damageElements.map(element=>{
  const value=values[element.key],state=damageState(value,uncertain.includes(element.key)),Icon=icons[element.kind],StateIcon=stateIcons[state];
  const efficient=highlightBest&&best.keys.some(key=>key===element.key);
  const known=state!=='unknown',label=damageLabels[state];
  const detail=state==='immune'?'Não recebe dano deste tipo':state==='resistant'?`${number(100-value!)}% menos dano`:state==='vulnerable'?`${number(value!-100)}% mais dano`:state==='neutral'?'Recebe o dano normal':state==='uncertain'?'Estimativa da fonte':'Valor não disponível na fonte';
  return <article key={element.key} className={`element-damage-card ${element.kind} ${state} ${efficient?"most-efficient":""}`}>{efficient&&<span className="element-best-label"><Target size={12}/>{best.keys.length>1?"Empatado no maior dano":"Mais eficiente"}</span>}<div className="element-damage-top"><span className="element-symbol"><Icon size={19}/></span><strong>{element.name}</strong><span className="element-damage-value">{known?`${number(value!)}%${state==='uncertain'?'?':''}`:'—'}</span></div>
   <div className="element-damage-meter" role={known?'meter':undefined} aria-label={`Dano recebido de ${element.name}`} aria-valuemin={known?0:undefined} aria-valuemax={known?scale:undefined} aria-valuenow={known?value!:undefined} aria-valuetext={known?`${number(value!)}% recebido · ${label}`:undefined}><span className="element-damage-fill" style={{width:known?`${value!/scale*100}%`:'0%'}}/><i style={{left:`${100/scale*100}%`}} aria-hidden="true"/></div>
   <div className="element-damage-bottom"><span className="element-state"><StateIcon size={12}/>{label}</span><small>{detail}</small></div></article>;
 })}</div><div className="element-damage-legend"><span><i/> Linha tracejada: 100% de dano recebido</span><span>0% = imunidade · ? = valor não confirmado</span></div></section>;
}
