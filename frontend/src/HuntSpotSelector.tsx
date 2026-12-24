import {useEffect,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {Check,MapPin,X} from 'lucide-react';
import CreatureLoading from './CreatureLoading';
export type SpotOption={slug:string;name:string;location:string;hunt_count?:number};
export type SpotSuggestion=SpotOption&{source:string;access_notes:string;seasonal:boolean;matches:{name:string;kills:number;density:string}[]};
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
export default function HuntSpotSelector({characterId,request,value,onChange,suggestions=[],disabled=false,autoOpen=false}:{characterId:number;request:Request;value:string|null;onChange:(value:string|null)=>void;suggestions?:SpotSuggestion[];disabled?:boolean;autoOpen?:boolean}){
 const[options,setOptions]=useState<SpotOption[]>([]),[query,setQuery]=useState(''),[error,setError]=useState(''),[ready,setReady]=useState(false),[retry,setRetry]=useState(0);
 const[open,setOpen]=useState(autoOpen),[manual,setManual]=useState(false);
 const dialog=useRef<HTMLDialogElement>(null),trigger=useRef<HTMLButtonElement>(null);
 useEffect(()=>{let stopped=false;setReady(false);setError('');void request<SpotOption[]>(`/characters/${characterId}/hunt-analyser/spots`).then(rows=>{if(!stopped)setOptions(rows)}).catch(err=>{if(!stopped)setError(err instanceof Error?err.message:'Não foi possível carregar os locais.')}).finally(()=>{if(!stopped)setReady(true)});return()=>{stopped=true}},[characterId,request,retry]);
 useEffect(()=>{const node=dialog.current;if(open&&!node?.open)node?.showModal();else if(!open&&node?.open)node.close();return()=>{if(node?.open)node.close()}},[open]);
 const chosen=suggestions.find(spot=>spot.slug===value)??options.find(spot=>spot.slug===value);
 const filtered=options.filter(spot=>`${spot.name} ${spot.location}`.toLocaleLowerCase('pt-BR').includes(query.toLocaleLowerCase('pt-BR')));
 function close(){setOpen(false);requestAnimationFrame(()=>trigger.current?.focus())}
 function choose(slug:string|null){onChange(slug);close()}
 return <>
  <div className="hunt-spot-summary"><span><MapPin size={16}/><strong>{chosen?.name??(value?'Local associado':suggestions.length?`${suggestions.length} locais sugeridos`:'Local da hunt · opcional')}</strong></span><button ref={trigger} type="button" className="small-button" disabled={disabled} onClick={()=>{setManual(!suggestions.length);setOpen(true)}}>{value?'Alterar local':suggestions.length?'Ver sugestões':'Escolher local'}</button></div>
  {open&&createPortal(<dialog ref={dialog} role="dialog" className="spot-choice-dialog" aria-labelledby="spot-choice-title" onCancel={event=>{event.preventDefault();event.stopPropagation();close()}}>
   <header><h3 id="spot-choice-title">Onde foi esta hunt?</h3><button type="button" className="icon-button" aria-label="Fechar escolha de hunt" onClick={close}><X size={18}/></button></header>
   {!manual&&suggestions.length>0?<div className="spot-choice-list">{suggestions.map(spot=><button key={spot.slug} type="button" className={value===spot.slug?'selected':''} onClick={()=>choose(spot.slug)}><span>{spot.name}</span>{value===spot.slug&&<Check size={16}/>}</button>)}</div>:<div className="spot-choice-manual">
    <input type="search" aria-label="Buscar hunt" placeholder="Buscar hunt" value={query} onChange={event=>setQuery(event.target.value)}/>
    {!ready&&<CreatureLoading compact label="Carregando hunts…"/>}
    {error&&<p className="form-error" role="alert">{error}<button className="small-button" onClick={()=>setRetry(v=>v+1)}>Tentar novamente</button></p>}
    {ready&&!error&&<select aria-label="Escolher outra hunt" size={6} value="" onChange={event=>{if(event.target.value)choose(event.target.value)}}><option value="" disabled>Selecione uma hunt</option>{filtered.map(spot=><option key={spot.slug} value={spot.slug}>{spot.name}</option>)}</select>}
   </div>}
   <footer>{!manual&&suggestions.length>0&&<button type="button" className="small-button" onClick={()=>setManual(true)}>Outra hunt</button>}<button type="button" className="small-button secondary" onClick={()=>choose(null)}>Sem associação</button></footer>
  </dialog>,document.body)}
 </>;
}
