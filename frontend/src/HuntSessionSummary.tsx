import {Clock,Coins,Swords,TrendingUp,type LucideIcon} from 'lucide-react';

const number=(value:number)=>value.toLocaleString('pt-BR');
const visual=(value:number)=>Math.abs(value)>=1000000?value.toLocaleString('pt-BR',{notation:'compact',maximumFractionDigits:1}):number(value);
/** Keep the report's own clock: analyser timestamps do not carry a timezone. */
export function huntPeriodLabel(period?:string|null){
 if(!period)return 'Período não informado';
 const times=[...period.matchAll(/(\d{4})-(\d{2})-(\d{2})[, T]+(\d{2}:\d{2})(?::\d{2})?/g)];
 if(times.length!==2)return period;
 const date=(t:RegExpMatchArray)=>`${t[3]}/${t[2]}/${t[1]}`;
 return date(times[0])===date(times[1])?`${date(times[0])} · ${times[0][4]}–${times[1][4]}`:`${date(times[0])} ${times[0][4]} → ${date(times[1])} ${times[1][4]}`;
}
export function HuntSessionPeriod({period,duration}:{period?:string|null;duration:string}){
 return <div className="hunt-session-period"><Clock size={14} aria-hidden="true"/><span title={period??undefined}>{huntPeriodLabel(period)}</span><small>{duration}</small></div>;
}
export default function HuntSessionSummary({validKills,xp,profit}:{validKills:number|null;xp?:number|null;profit?:number|null}){
 const metrics=[{label:'Kills válidas',value:validKills,Icon:Swords},{label:'XP total',value:xp,Icon:TrendingUp},{label:'Profit · gp',value:profit,Icon:Coins}];
 return <dl className="hunt-session-metrics" aria-label="Resultados da hunt">{metrics.map(({label,value,Icon})=><div key={label} className={label==='Profit · gp'&&value!=null&&value<0?'negative':''}><dt><Icon size={16} aria-hidden="true"/>{label}</dt><dd aria-label={value==null?'Não informado':number(value)} title={value==null?'Não informado':number(value)}>{value==null?'—':visual(value)}</dd></div>)}</dl>;
}

export function HuntSessionTabs({prefix,panel,tabs,value,onChange,disabled=false,label}:{prefix:string;panel:string;tabs:readonly {id:string;label:string;Icon:LucideIcon;count?:number}[];value:string;onChange:(id:string)=>void;disabled?:boolean;label:string}){
 return <div className="hunt-preview-tabs" role="tablist" aria-label={label}>{tabs.map(({id,label,Icon,count},position)=><button key={id} id={`${prefix}-tab-${id}`} type="button" role="tab" disabled={disabled} tabIndex={value===id?0:-1} aria-selected={value===id} aria-controls={panel} onClick={()=>onChange(id)} onKeyDown={event=>{const next=event.key==='ArrowRight'?tabs[(position+1)%tabs.length]:event.key==='ArrowLeft'?tabs[(position+tabs.length-1)%tabs.length]:event.key==='Home'?tabs[0]:event.key==='End'?tabs[tabs.length-1]:null;if(next){event.preventDefault();onChange(next.id);document.getElementById(`${prefix}-tab-${next.id}`)?.focus()}}}><Icon size={16} aria-hidden="true"/>{label}{count!=null&&<small>{count}</small>}</button>)}</div>;
}
