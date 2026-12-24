import CreatureLoading from './CreatureLoading';
import{useEffect,useRef,useState}from'react';
import{ArrowRight,Check,Flag,RefreshCw,Route,ShieldCheck,Swords,X}from'lucide-react';
import'./gettingStarted.css';
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
type State={mode:'available'|'active'|'dismissed'|'completed';revision:number;finished:boolean;completed_at:string|null;steps:{id:'character'|'progress'|'goal';done:boolean}[]};
const path='/online/onboarding';
function useGuide(request:Request){
 const[data,setData]=useState<State|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true),[version,setVersion]=useState(0);
 const writing=useRef(false),live=useRef(true),sequence=useRef(0);
 useEffect(()=>{live.current=true;return()=>{live.current=false;sequence.current++}},[]);
 async function save(action:'start'|'dismiss'|'complete',current:State){
  if(writing.current)return null;writing.current=true;setBusy(true);setError('');
  try{const result=await request<State>(path,{method:'PATCH',body:JSON.stringify({action,revision:current.revision})});if(live.current)setData(result);return result}
  catch(e){if(live.current){setError(e instanceof Error?e.message:'Não foi possível salvar as orientações.');if((e as {status?:number}).status===409)setVersion(v=>v+1)}return null}
  finally{writing.current=false;if(live.current)setBusy(false)}
 }
 useEffect(()=>{
  const seq=++sequence.current;let active=true;setLoading(true);setError('');
  request<State>(path).then(async result=>{if(!active||seq!==sequence.current)return;setData(result);if(result.mode==='active'&&result.finished)await save('complete',result)}).catch(e=>{if(active&&seq===sequence.current)setError(e instanceof Error?e.message:'Não foi possível carregar as orientações.')}).finally(()=>{if(active&&seq===sequence.current)setLoading(false)});
  return()=>{active=false};
 },[request,version]);
 useEffect(()=>{let timer:number|undefined;const reload=()=>{if(writing.current)return;window.clearTimeout(timer);timer=window.setTimeout(()=>setVersion(v=>v+1),120)};window.addEventListener('tracker:progress-saved',reload);window.addEventListener('focus',reload);return()=>{window.clearTimeout(timer);window.removeEventListener('tracker:progress-saved',reload);window.removeEventListener('focus',reload)}},[]);
 return{data,error,busy,loading,save,refresh:()=>setVersion(v=>v+1)};
}
const steps=[{id:'character',label:'Personagem',Icon:ShieldCheck},{id:'progress',label:'Progresso',Icon:Swords},{id:'goal',label:'Objetivo',Icon:Flag}]as const;
export default function GettingStarted({request,onHunt,onCatalog,onHuntEntryChange,onManage,preview=false,onPreviewClose}:{request:Request;onHunt:()=>void;onCatalog:()=>void;onHuntEntryChange?:(visible:boolean)=>void;onManage:()=>void;preview?:boolean;onPreviewClose?:()=>void}){
 const{data,error,busy,save,refresh}=useGuide(request);
 const suppliesHunt=!!data&&(preview||data.mode==='active'&&!data.finished&&!data.steps.find(step=>step.id==='progress')?.done);
 useEffect(()=>{onHuntEntryChange?.(suppliesHunt);return()=>onHuntEntryChange?.(false)},[suppliesHunt,onHuntEntryChange]);
 if(!data){if(!preview)return null;return <section className="getting-started" aria-label="Primeiros passos">{error?<><p role="alert">{error}</p><button type="button" className="secondary" onClick={refresh}>Tentar novamente</button></>:<CreatureLoading compact label="Carregando orientações…"/>}<button type="button" className="secondary" onClick={onPreviewClose}>Fechar consulta</button></section>}
 if(!preview&&(data.mode!=='active'||data.finished))return null;
 const count=data.steps.filter(step=>step.done).length,next=data.steps.find(step=>!step.done)?.id;
 return <section className="getting-started" aria-label="Primeiros passos"><header><span><Route size={18}/><strong>Primeiros passos</strong><small>{preview?'Guia de consulta':`${count} de 3`}</small></span><button type="button" className="icon-button" aria-label={preview?"Fechar consulta das orientações":"Dispensar orientações iniciais"} title={preview?"Fechar guia":"Já conheço o tracker"} disabled={busy} onClick={()=>{if(preview)onPreviewClose?.();else void save('dismiss',data)}}><X size={17}/></button></header><ol aria-label="Passos da sua conta">{steps.map(({id,label,Icon})=>{const done=data.steps.some(step=>step.id===id&&step.done);return <li key={id} className={done?'done':next===id?'current':''} aria-current={next===id?'step':undefined}><span>{done?<Check size={15}/>:<Icon size={15}/>}</span>{label}</li>})}</ol>{preview?<div className="getting-started-review"><p>Cadastre seus personagens, registre o progresso e escolha a próxima conquista.</p><div><button type="button" className="secondary" onClick={onManage}><ShieldCheck size={16}/>Personagens</button><button type="button" onClick={onHunt}><Swords size={16}/>Registrar hunt</button><button type="button" className="secondary" onClick={()=>window.dispatchEvent(new Event('tracker:choose-first-goal'))}><Flag size={16}/>Escolher objetivo</button></div></div>:<div className="getting-started-action"><div><strong>{next==='goal'?'Escolha sua próxima conquista':'Registre seu primeiro progresso'}</strong><p>{next==='goal'?'Use a estrela de uma criatura para acompanhá-la na sua jornada.':'Importe uma hunt ou preencha as kills que você já tem.'}</p></div><button type="button" disabled={busy} onClick={()=>next==='goal'?window.dispatchEvent(new Event('tracker:choose-first-goal')):onHunt()}>{next==='goal'?'Escolher objetivo':'Registrar hunt'}<ArrowRight size={16}/></button></div>}{!preview&&next==='progress'&&<button type="button" className="getting-started-manual" disabled={busy} onClick={onCatalog}>Prefiro preencher manualmente</button>}{error&&<p role="alert" className="form-error">{error}<button type="button" className="secondary" disabled={busy} onClick={refresh}>Atualizar orientações</button></p>}<small className="getting-started-note">{preview?'Consulta temporária · o guia continua concluído ou oculto.':'Opcional · você pode reabrir em Configurações.'}</small></section>;
}
export function GettingStartedPreference({request}:{request:Request}){
 const{data,error,busy,loading,save,refresh}=useGuide(request);
 const complete=data?.mode==='completed'||data?.finished;
 return <section className="home-card preference-card getting-started-preference"><h4><Route size={19}/>Orientações iniciais</h4><p className="home-support">Um guia curto no Dashboard para cadastrar, registrar progresso e escolher um objetivo. Preferência salva na sua conta.</p>{loading&&!data?<p role="status">Consultando orientações…</p>:data&&<><span>{complete?'Você já concluiu os passos iniciais.':data.mode==='active'?'Guia ativado.':'Guia oculto.'}</span>{complete?<button type="button" className="secondary" disabled={busy} onClick={()=>window.dispatchEvent(new Event('tracker:preview-onboarding'))}>Rever guia<ArrowRight size={16}/></button>:<div className="getting-started-controls"><button type="button" disabled={busy} onClick={()=>{if(data.mode==='active')window.dispatchEvent(new Event('tracker:open-onboarding-dashboard'));else void save('start',data).then(result=>{if(result?.mode==='active')window.dispatchEvent(new Event('tracker:open-onboarding-dashboard'))})}}>{data.mode==='active'?'Voltar ao guia':'Mostrar guia no Dashboard'}<ArrowRight size={16}/></button>{data.mode==='active'&&<button type="button" className="secondary" disabled={busy} onClick={()=>void save('dismiss',data)}>Ocultar guia</button>}</div>}</>}{error&&<p role="alert" className="form-error">{error}<button type="button" className="secondary" disabled={busy} onClick={refresh}><RefreshCw size={15}/>Tentar novamente</button></p>}</section>;
}
