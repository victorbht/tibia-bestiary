import { useEffect, useState } from 'react';
import { ExternalLink, Heart, MapPin, Swords, Trophy } from 'lucide-react';
export type BossReference = {name:string;hitpoints:number|null;experience:number|null;location:string|null;strategy:string|null;notes:string|null;spawn_type:string|null;resistances:Record<string,number>;source:string;source_url:string;updated_at:string|null};
const elements:Record<string,string>={physicalPercent:'Físico',earthPercent:'Terra',firePercent:'Fogo',deathPercent:'Morte',energyPercent:'Energia',holyPercent:'Sagrado',icePercent:'Gelo'};
export default function BossDetails({bossId,load}:{bossId:number;load:(id:number)=>Promise<BossReference>}){
 const [data,setData]=useState<BossReference|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0);
 useEffect(()=>{let active=true;setData(null);setError('');load(bossId).then(value=>{if(active)setData(value)}).catch(()=>{if(active)setError('Não foi possível carregar a referência deste boss agora.')});return()=>{active=false}},[bossId,load,attempt]);
 if(error)return <div className="boss-reference"><p role="alert">{error}</p><button className="secondary" onClick={()=>setAttempt(value=>value+1)}>Tentar novamente</button></div>;
 if(!data)return <p role="status">Carregando informações do boss…</p>;
 return <div className="boss-reference"><div className="boss-reference-stats"><span><Heart size={17}/><strong>{data.hitpoints==null?'Não informado':data.hitpoints.toLocaleString('pt-BR')}</strong> Vida</span><span><Trophy size={17}/><strong>{data.experience==null?'Não informada':data.experience.toLocaleString('pt-BR')}</strong> Experiência</span></div>
 <section><h4><MapPin size={17}/> Localização e acesso</h4><p>{data.location||'Localização ainda não informada na fonte.'}</p><p>{data.notes||'Requisitos de acesso não detalhados nesta referência. Consulte a página do boss antes de viajar.'}</p>{data.spawn_type&&<small>Tipo de aparição (fonte): {data.spawn_type}</small>}</section>
 <section><h4><Swords size={17}/> Como enfrentar</h4><p>{data.strategy||'Estratégia ainda não informada na fonte.'}</p></section>
 <section><h4>Dano recebido por elemento</h4><p className="muted">100% = dano normal · abaixo de 100% = resistência · acima de 100% = vulnerabilidade.</p><div className="boss-resistances">{Object.entries(data.resistances).map(([key,value])=><span key={key} className={value>100?'vulnerable':value<100?'resistant':''}>{elements[key]} <strong>{value}%</strong></span>)}</div>{!Object.keys(data.resistances).length&&<p>Resistências não informadas.</p>}</section>
 <footer><small>Texto da fonte em inglês. {data.updated_at&&`Atualização da fonte: ${new Date(data.updated_at).toLocaleDateString('pt-BR')}.`}</small><a href={data.source_url} target="_blank" rel="noreferrer">{data.source} <ExternalLink size={13}/></a></footer></div>
}
