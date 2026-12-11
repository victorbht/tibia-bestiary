import {Gem,Ghost} from 'lucide-react';
export default function BestiaryIndicators({item}:{item:{name:string;echo_warden_completed?:boolean;animus_mastery?:boolean}}){
 return <span className="bestiary-indicators">{[{key:'echo',label:'Echo Warden',done:!!item.echo_warden_completed,Icon:Ghost},{key:'animus',label:'Animus Mastery',done:!!item.animus_mastery,Icon:Gem}].map(({key,label,done,Icon})=><span key={key} role="img" className={`bestiary-indicator ${key} ${done?'done':'pending'}`} aria-label={`${label} de ${item.name}: ${done?'conquistado':'pendente'}`} title={`${label}: ${done?'conquistado':'pendente'}`}><Icon size={17} fill={done?'currentColor':'none'} fillOpacity={.25}/></span>)}</span>;
}
