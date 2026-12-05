import {useEffect,useState} from 'react';
import {Check,MapPin} from 'lucide-react';
import CreatureLoading from './CreatureLoading';
export type SpotOption={slug:string;name:string;location:string;hunt_count?:number};
export type SpotSuggestion=SpotOption&{source:string;access_notes:string;seasonal:boolean;matches:{name:string;kills:number;density:string}[]};
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
export default function HuntSpotSelector({characterId,request,value,onChange,suggestions=[],disabled=false}:{characterId:number;request:Request;value:string|null;onChange:(value:string|null)=>void;suggestions?:SpotSuggestion[];disabled?:boolean}){
 const[options,setOptions]=useState<SpotOption[]>([]),[query,setQuery]=useState(''),[error,setError]=useState(''),[ready,setReady]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let stopped=false;setReady(false);setError('');void request<SpotOption[]>(`/characters/${characterId}/hunt-analyser/spots`).then(rows=>{if(!stopped)setOptions(rows)}).catch(err=>{if(!stopped)setError(err instanceof Error?err.message:'Não foi possível carregar os locais.')}).finally(()=>{if(!stopped)setReady(true)});return()=>{stopped=true}},[characterId,request,retry]);
 const filtered=options.filter(spot=>spot.slug===value||`${spot.name} ${spot.location}`.toLocaleLowerCase('pt-BR').includes(query.toLocaleLowerCase('pt-BR')));
 const chosen=suggestions.find(spot=>spot.slug===value);
 return <section className="hunt-spot-selector" aria-label="Local da hunt"><h4><MapPin size={17}/> Onde foi esta hunt?</h4><p className="home-support">Confirme o local ou deixe sem associação. Coincidência de criaturas não comprova o respawn; mobs do caminho também podem aparecer no analyser.</p>
 {!!suggestions.length&&<div className="hunt-spot-suggestions">{suggestions.map(spot=><button key={spot.slug} type="button" className={value===spot.slug?'selected':''} aria-pressed={value===spot.slug} disabled={disabled} onClick={()=>onChange(value===spot.slug?null:spot.slug)}><strong>{value===spot.slug?<Check size={15}/>:<MapPin size={15}/>} Foi em {spot.name}?</strong><small>{spot.matches.map(row=>`${row.name} (${row.kills} · ${row.density})`).join(' · ')}</small>{spot.seasonal&&<small>Evento sazonal · confirme a disponibilidade</small>}</button>)}</div>}
 {!ready&&<CreatureLoading compact label="Carregando locais…"/>}{error&&<p className="form-error" role="alert">{error}<button className="small-button" onClick={()=>setRetry(v=>v+1)}>Tentar novamente</button></p>}
 <label className="field-label">Buscar outro local<input type="search" placeholder="Nome do respawn ou região" value={query} disabled={disabled||!ready} onChange={e=>setQuery(e.target.value)}/></label>
 <label className="field-label">Associação confirmada<select aria-label="Local da hunt" disabled={disabled||!ready} value={value??''} onChange={e=>onChange(e.target.value||null)}><option value="">Sem local definido</option>{value&&!options.some(spot=>spot.slug===value)&&<option value={value}>Local indisponível na base ({value})</option>}{filtered.map(spot=><option key={spot.slug} value={spot.slug}>{spot.name} · {spot.location}</option>)}</select></label>
 {chosen&&<details><summary>Acesso e referência do local</summary><p className="home-support">{chosen.access_notes}</p><p className="home-support">{chosen.source}</p></details>}
 </section>;
}
