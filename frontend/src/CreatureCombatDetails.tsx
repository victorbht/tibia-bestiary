import CreatureLoading from "./CreatureLoading";
import{useEffect,useState}from'react';
import{ExternalLink}from'lucide-react';
import ElementalDamage from'./ElementalDamage';
export type CreatureCombatReference={name:string;resistances:Record<string,number>;resistance_uncertain?:string[];source:string;source_url:string;updated_at:string|null};
export default function CreatureCombatDetails({creatureId,load}:{creatureId:number;load:(id:number)=>Promise<CreatureCombatReference>}){
 const[data,setData]=useState<CreatureCombatReference|null>(null),[error,setError]=useState(false),[attempt,setAttempt]=useState(0);
 useEffect(()=>{let active=true;setData(null);setError(false);load(creatureId).then(value=>{if(active)setData(value)}).catch(()=>{if(active)setError(true)});return()=>{active=false}},[creatureId,load,attempt]);
 if(error)return <div className="dialog-stack"><p role="alert">Não foi possível carregar os dados de dano desta criatura.</p><button type="button" className="secondary" onClick={()=>setAttempt(value=>value+1)}>Tentar novamente</button></div>;
 if(!data)return <CreatureLoading label="Carregando resistências e vulnerabilidades…" />;
 return <div className="dialog-stack"><ElementalDamage values={data.resistances} uncertain={data.resistance_uncertain}/><footer className="element-damage-source"><a href={data.source_url} target="_blank" rel="noreferrer">{data.source} <ExternalLink size={12}/></a>{data.updated_at&&<small>Atualização da fonte: {new Date(data.updated_at).toLocaleDateString('pt-BR')}</small>}</footer></div>;
}
