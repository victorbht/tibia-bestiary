import{useState}from'react';
import{Coins,ExternalLink,MapPin,RefreshCw}from'lucide-react';
import CreatureLoading from'./CreatureLoading';
import {rashidSprite} from './rashidSprite';
import {QuestAccessBadge} from './QuestAccess';
import useDailyRashid,{type RashidReference} from './useDailyRashid';
export type {RashidReference} from './useDailyRashid';
export default function RashidDaily({load,compact=false,onDetails}:{load:()=>Promise<RashidReference>;compact?:boolean;onDetails?:()=>void}){
 const{data,error,current,refresh}=useDailyRashid(load);
 const [spriteFailed,setSpriteFailed]=useState(false);

 if(compact)return <button className="home-card rashid-compact" onClick={onDetails}><img src={rashidSprite} alt="Rashid" width={56} height={56}/><span><small>Rashid do dia</small><strong>{current&&data?data.city:error?"Indisponível":"Consultando…"}</strong></span><MapPin size={17}/></button>;
 return <section className="home-card rashid-card" aria-label="Rashid do dia"><div className="rashid-heading"><span className="rashid-icon">{spriteFailed?<Coins size={25}/>:<img src={rashidSprite} alt="Rashid" width={64} height={64} onError={()=>setSpriteFailed(true)}/>}</span><div><p className="eyebrow">VENDA DE LOOT</p><h3>Rashid do dia</h3></div><button className="icon-button" aria-label="Atualizar localização de Rashid" onClick={refresh}><RefreshCw size={16}/></button></div>{!data&&!error?<CreatureLoading compact label="Consultando Rashid…"/>:!current||!data?<p role="status">Não foi possível confirmar a localização atual. Tente atualizar.</p>:<><div className="rashid-location"><MapPin size={20}/><strong>{data.city}</strong><span>{data.day}</span></div><p>{data.location}</p><small>{data.requirement}</small><QuestAccessBadge milestone="travelling-trader:rashid"/><footer><span>Próxima cidade: <b>{data.next_city}</b><br/>Troca no server save: {new Date(data.next_reset_at).toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})} (seu horário)</span><a href={data.source_url} target="_blank" rel="noreferrer" aria-label="Consultar Rashid na TibiaWiki">TibiaWiki <ExternalLink size={12}/></a></footer>{error&&<small role="status">Não foi possível atualizar agora. Referência válida até o próximo server save.</small>}</>}</section>;
}
