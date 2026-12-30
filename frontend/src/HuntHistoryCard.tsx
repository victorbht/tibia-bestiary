import {useState} from 'react';
import {CalendarDays,ChevronRight,Clock,MapPin,Swords,Trophy} from 'lucide-react';
import HuntSessionSummary,{huntPeriodLabel} from './HuntSessionSummary';

export type HuntHistoryCreature={name:string;kills:number;image_url?:string|null;catalog?:string|null};
type HistoryCardItem={id:number;created_at:string;spot?:{name:string}|null;top_creatures?:HuntHistoryCreature[];additional_creatures?:number;summary:{session_data?:string|null;significant_kills:number;significant_kills_known?:boolean;xp_gain?:number|null;balance?:number|null}};
function CreaturePortrait({creature}:{creature:HuntHistoryCreature}){
 const [failed,setFailed]=useState(false),Icon=creature.catalog==='bosstiary'?Trophy:Swords;
 const label=`${creature.name}: ${creature.kills.toLocaleString('pt-BR')} kills`;
 return <span className="history-creature-portrait" role="img" aria-label={label} title={label}>{creature.image_url&&!failed?<img src={creature.image_url} alt="" loading="lazy" onError={()=>setFailed(true)}/>:<Icon size={16} aria-hidden="true"/>}</span>;
}
export default function HuntHistoryCard({item,duration,createdLabel,selected,busy,onOpen}:{item:HistoryCardItem;duration:string;createdLabel:string;selected:boolean;busy:boolean;onOpen:()=>void}){
 const title=item.spot?.name??'Sem local definido';
 const period=item.summary.session_data?huntPeriodLabel(item.summary.session_data):`Registrada em ${createdLabel}`;
 return <article className={`hunt-history-item hunt-history-card${selected?' selected':''}${item.summary.balance!=null&&item.summary.balance>0?' history-profit-positive':''}`} aria-labelledby={`history-hunt-${item.id}`}>
  <header className="history-card-heading"><div><MapPin size={17} aria-hidden="true"/><h4 id={`history-hunt-${item.id}`}>{title}</h4></div><button type="button" className="history-card-open" data-hunt-detail={item.id} disabled={busy} onClick={onOpen} aria-label="Ver detalhes" title={`Ver detalhes · ${title}`}><span>Ver detalhes</span><ChevronRight size={18} aria-hidden="true"/></button></header>
  <div className="history-card-period"><CalendarDays size={13} aria-hidden="true"/><span title={item.summary.session_data??period}>{period}</span><span className="history-card-duration" aria-label={`Duração: ${duration}`} title={`Duração: ${duration}`}><Clock size={13} aria-hidden="true"/>{duration}</span></div>
  <div className="history-card-body"><HuntSessionSummary validKills={item.summary.significant_kills_known===false?null:item.summary.significant_kills} xp={item.summary.xp_gain} profit={item.summary.balance}/>
   {!!item.top_creatures?.length&&<ul className="history-creature-highlights" aria-label="Criaturas mais abatidas">{item.top_creatures.slice(0,3).map(creature=><li key={creature.name.toLocaleLowerCase()}><CreaturePortrait key={`${creature.name}:${creature.image_url}`} creature={creature}/></li>)}{(item.additional_creatures??0)>0&&<li><span className="history-creatures-more" aria-label={`Mais ${item.additional_creatures} espécies de criaturas`} title={`Mais ${item.additional_creatures} espécies · veja nos detalhes`}>+{item.additional_creatures}</span></li>}</ul>}
  </div>
 </article>;
}
