import {Gem,Ghost} from 'lucide-react';
export default function BestiaryIndicators({item}:{item:{name:string;echo_warden_completed?:boolean;animus_mastery?:boolean}}){
 const flags=[{key:'echo',label:'Echo Warden',done:!!item.echo_warden_completed,Icon:Ghost},{key:'animus',label:'Animus Mastery',done:!!item.animus_mastery,Icon:Gem}].filter(flag=>flag.done);
 if(!flags.length)return null;
 return <span className="bestiary-indicators">{flags.map(({key,label,Icon})=><span key={key} role="img" className={`bestiary-indicator ${key} done`} aria-label={`${label} de ${item.name}: conquistado`} title={`${label}: conquistado`}><Icon size={17} fill="currentColor" fillOpacity={.25}/></span>)}</span>;
}
