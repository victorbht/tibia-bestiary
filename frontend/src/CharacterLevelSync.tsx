import {useEffect,useRef,useState} from 'react';
import {RefreshCw} from 'lucide-react';
import {levelSyncEvent,syncCharacterLevel,type LevelApi,type LevelSync} from './levelSyncClient';
import './characterLevelSync.css';

export default function CharacterLevelSync({id,api}:{id:number;api:LevelApi}) {
  const [data,setData]=useState<LevelSync|null>(null),[busy,setBusy]=useState(true),[error,setError]=useState('');
  const [manual,setManual]=useState(false);
  const live=useRef(true),locked=useRef(false);
  useEffect(()=>{
    live.current=true;
    const receive=(event:Event)=>{const value=(event as CustomEvent<LevelSync>).detail;if(value.character_id===id)setData(value)};
    window.addEventListener(levelSyncEvent,receive);
    void refresh(false);
    return()=>{live.current=false;window.removeEventListener(levelSyncEvent,receive)};
  },[id]);
  async function refresh(force:boolean) {
    if(locked.current)return;
    locked.current=true;setBusy(true);setError('');setManual(force);
    try {const value=await syncCharacterLevel(api,id,force);if(live.current)setData(value)}
    catch {if(live.current)setError('Não foi possível consultar agora. O level salvo foi mantido.')}
    finally {locked.current=false;if(live.current)setBusy(false)}
  }
  const checked=data?.checked_at?new Date(data.checked_at):null;
  const time=checked&&!Number.isNaN(checked.valueOf())?checked.toLocaleString('pt-BR',{dateStyle:'short',timeStyle:'short'}):null;
  const message=error||data?.message||(data?.status==='busy'?'Uma consulta já está em andamento. Tente novamente em instantes.':data?.status==='cached'&&manual?'Consulta recente reutilizada. Aguarde um minuto entre atualizações manuais.':'');
  return <section className="character-level-sync" aria-label="Atualização do level">
    <button className="secondary" disabled={busy} onClick={()=>void refresh(true)}><RefreshCw size={16} className={busy?'level-sync-spinning':undefined}/>{busy?'Consultando level…':'Atualizar agora'}</button>
    <small role="status" aria-live="polite">{busy?'Consultando o Tibia em segundo plano.':message||(time?`Level conferido em ${time} · TibiaData`:'O level salvo será mantido até a próxima consulta.')}</small>
    {!busy&&message&&time&&<small>Última confirmação: {time}</small>}
  </section>;
}
