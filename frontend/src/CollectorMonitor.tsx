import{useEffect,useState}from'react';
import{Activity,CheckCircle2,Clock,RefreshCw,AlertCircle,ChevronDown,Database,Search,Trash2,X}from'lucide-react';
import WorldSelect from'./WorldSelect';import CreatureLoading from'./CreatureLoading';import{quoteTime}from'./marketTime.mjs';import'./collectorMonitor.css';
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
type Coverage={group:string;total:number;fresh:number;stale:number;missing:number};
type Item={name:string;state:string;issue_label?:string|null;can_discard?:boolean;discard_status?:string|null};
type Run={id:number;world:string;group:string;status:string;total:number;updated_at:string;counts:Record<string,number>;items:Item[]};
type Data={world:string;coverage:Coverage[];runs:Run[];items:{key:string;name:string;state:string;last_seen:string|null}[];total:number;limit:number;offset:number;freshness_hours:number};
const groups:Record<string,string>={all:'Todos os itens',anchors:'TC · GT · ST',imbuement:'Imbuements',weekly_task:'Weekly tasks',scrolls:'Scrolls Basic / Powerful'};
const states:Record<string,string>={pending:'Aguardando',captured:'Aguardando envio',sent:'Enviado',duplicate:'Já registrado',needs_review:'Revisar',failed:'Não concluído',fresh:'Atualizado',stale:'Antigo',missing:'Sem cotação',discarded:'Descartado',no_offers:'Sem ofertas visíveis'};
const clock=(value:string)=>quoteTime({observed_at:value,source:'system_capture',timestamp_precision:'10_minutes'});
export default function CollectorMonitor({request}:{request:Request}){
 const[world,setWorld]=useState('Deslumbra'),[group,setGroup]=useState('all'),[state,setState]=useState('all'),[query,setQuery]=useState(''),[offset,setOffset]=useState(0),[revision,setRevision]=useState(0),[data,setData]=useState<Data|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState(''),[notice,setNotice]=useState(''),[action,setAction]=useState<{run:Run;names:string[]}|null>(null),[acting,setActing]=useState(false);
 useEffect(()=>{setData(null);setAction(null);setNotice('')},[world]);
 useEffect(()=>{if(!action)return;const close=(e:KeyboardEvent)=>{if(e.key==='Escape'&&!acting)setAction(null)};window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close)},[action,acting]);
 useEffect(()=>{const timer=setInterval(()=>setRevision(r=>r+1),30000);return()=>clearInterval(timer)},[]);
 useEffect(()=>{let active=true;setError('');setLoading(true);const timer=setTimeout(()=>request<Data>(`/admin/market/collector-monitor?${new URLSearchParams({world,group,state,q:query,offset:String(offset)})}`).then(v=>{if(active)setData(v)}).catch(()=>{if(active)setError('Não foi possível atualizar o monitor. Tente novamente.')}).finally(()=>{if(active)setLoading(false)}),150);return()=>{active=false;clearTimeout(timer)}},[world,group,state,query,offset,revision,request]);
 const total=data?.coverage.find(c=>c.group===group),current=total??{total:0,fresh:0,stale:0,missing:0},percent=current.total?Math.round(current.fresh/current.total*100):0;
 const change=(fn:(v:string)=>void)=>(value:string)=>{fn(value);setOffset(0)};
 async function discard(){
  if(!action||acting)return;setActing(true);setError('');
  try{await request(`/admin/market/collector-monitor/runs/${action.run.id}/discard`,{method:'POST',body:JSON.stringify({names:action.names})});setAction(null);setNotice('Descarte solicitado. O coletor aplicará a ação ao sincronizar. Se estiver fechado, abra a opção 6 ou 11 no computador.');setRevision(r=>r+1)}
  catch(err){setError(err instanceof Error?err.message:'Não foi possível solicitar o descarte.');setAction(null);setRevision(r=>r+1)}finally{setActing(false)}
 }
 return <div className="collector-monitor"><header><div><span className="collector-kicker"><Activity size={16}/> CENTRAL DE COLETA</span><h2>Monitor do Market</h2><p>Cobertura das cotações e atividade dos coletores.</p></div><button className="secondary" onClick={()=>setRevision(r=>r+1)} disabled={loading}><RefreshCw size={16}/> Atualizar</button></header>
 <section className="collector-filters"><label>Mundo<WorldSelect request={request} value={world} required allowLegacy={false} onChange={value=>{if(value)change(setWorld)(value)}}/></label><label>Grupo<select value={group} onChange={e=>change(setGroup)(e.target.value)}>{Object.entries(groups).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label></section>
 {error&&<p role="alert">{error}</p>}{notice&&<p role="status" className="collector-notice">{notice}</p>}{loading&&!data?<CreatureLoading label="Preparando o monitor…"/>:<><section className="collector-metrics"><article><Database/><strong>{current.total}</strong><span>Itens no catálogo</span></article><article className="positive"><CheckCircle2/><strong>{current.fresh}</strong><span>Atualizados em 24h</span></article><article><Clock/><strong>{current.stale}</strong><span>Precisam de atualização</span></article><article><AlertCircle/><strong>{current.missing}</strong><span>Ainda sem cotação</span></article></section>
 <section className="collector-section"><header><h3>Cobertura em {world}</h3><strong>{percent}%</strong></header><progress max={current.total||1} value={current.fresh} aria-label="Cobertura de cotações atualizadas"/><div className="collector-group-grid">{data?.coverage.filter(c=>c.group!=='all').map(c=><button key={c.group} className="secondary" onClick={()=>change(setGroup)(c.group)}><span>{groups[c.group]}</span><strong>{c.fresh} / {c.total}</strong><progress max={c.total||1} value={c.fresh}/></button>)}</div><small>Contagem baseada em cotações confirmadas do sistema. Um material pode pertencer a mais de um grupo.</small></section>
 <section className="collector-section"><header><h3>Rodadas recentes</h3><span>Atualização automática</span></header>
 {data?.runs.length?data.runs.map(run=>{
  const sent=run.counts.sent+run.counts.duplicate,review=run.counts.needs_review+run.counts.failed,eligible=run.items.filter(i=>i.can_discard);
  return <details key={run.id} className="collector-run"><summary>
   <span className={`collector-status ${run.status}`}><Activity size={15}/>{({running:'Em andamento',completed:'Concluída',partial:'Com pendências',interrupted:'Interrompida',resolved:'Pendências resolvidas'}as Record<string,string>)[run.status]}</span>
   <strong>{groups[run.group]}</strong><span>{sent}/{run.total} confirmados{review?` · ${review} para revisar`:''}{run.counts.discarded?` · ${run.counts.discarded} descartados`:''}{run.counts.no_offers?` · ${run.counts.no_offers} sem ofertas`:''}</span><time>{clock(run.updated_at)}</time><ChevronDown size={16}/>
  </summary><div className="collector-run-items">
   {!!eligible.length&&<div className="collector-run-actions"><small>Descarte somente as leituras que não deseja aproveitar.</small><button className="secondary collector-discard-button" disabled={acting} onClick={()=>setAction({run,names:eligible.map(i=>i.name)})}><Trash2 size={15}/> Descartar pendências ({eligible.length})</button></div>}
   {run.items.length?run.items.map(item=><div key={item.name}>
    <strong>{item.name}</strong><span className={item.state==='sent'||item.state==='duplicate'?'positive':''}>{item.discard_status==='requested'?'Descarte aguardando coletor':states[item.state]}</span>
    {item.can_discard&&<button className="secondary collector-discard-button" aria-label={`Descartar leitura de ${item.name}`} disabled={acting} onClick={()=>setAction({run,names:[item.name]})}><Trash2 size={15}/> Descartar</button>}
    {item.issue_label&&<small>{item.issue_label}</small>}
    {item.discard_status==='not_found'&&<small>Sem captura no computador; pendência encerrada no monitor.</small>}
    {item.discard_status==='already_sent'&&<small>O registro já havia sido enviado e foi preservado.</small>}
   </div>):<p>Nenhuma consulta iniciada nesta rodada.</p>}
  </div></details>
 }):<p className="collector-empty">As rodadas aparecerão após usar a nova Central de coleta no computador.</p>}
 <small>Os descartes são aplicados quando o coletor sincroniza. Cotações já enviadas são preservadas. Horários aproximados; detalhes técnicos ficam no computador.</small></section>
 <section className="collector-section"><header><h3>Itens para acompanhar</h3><label className="collector-search"><Search size={16}/><input aria-label="Buscar item na cobertura" placeholder="Buscar item…" value={query} onChange={e=>change(setQuery)(e.target.value)}/></label><select aria-label="Filtrar situação da cotação" value={state} onChange={e=>change(setState)(e.target.value)}><option value="all">Todas as situações</option><option value="missing">Sem cotação</option><option value="stale">Antigos</option><option value="fresh">Atualizados</option></select></header><div className="collector-coverage-items">{data?.items.map(item=><article key={item.key}><strong>{item.name}</strong><span className={item.state==='fresh'?'positive':''}>{states[item.state]}</span><small>{item.last_seen?clock(item.last_seen):'Ainda não coletado'}</small></article>)}</div>{!data?.items.length&&<p>Nenhum item neste filtro.</p>}<footer><span>{data?.total??0} itens</span><button className="secondary" disabled={!offset||loading} onClick={()=>setOffset(v=>Math.max(0,v-25))}>Anterior</button><span>{Math.floor(offset/25)+1}</span><button className="secondary" disabled={!data||offset+25>=data.total||loading} onClick={()=>setOffset(v=>v+25)}>Próxima</button></footer></section></>}
 {action&&<div className="dialog-backdrop" onClick={e=>{if(e.target===e.currentTarget&&!acting)setAction(null)}}><section role="dialog" aria-modal="true" aria-labelledby="collector-discard-title" aria-describedby="collector-discard-description" className="dialog collector-discard-dialog">
 <header><h3 id="collector-discard-title"><Trash2 size={20}/> Descartar leituras?</h3><button className="icon-button" aria-label="Fechar confirmação" disabled={acting} onClick={()=>setAction(null)}><X size={20}/></button></header>
 <p id="collector-discard-description">{action.names.length===1?`A leitura de ${action.names[0]} será descartada`:`${action.names.length} leituras de ${action.run.world} serão descartadas`} no computador coletor após a próxima sincronização. As capturas correspondentes serão removidas. Cotações já enviadas não serão alteradas.</p>
 <p>Com o coletor fechado, o pedido fica aguardando. Você pode continuar usando o tracker.</p>
 <footer><button autoFocus className="secondary" disabled={acting} onClick={()=>setAction(null)}>Cancelar</button><button className="collector-confirm-discard" disabled={acting} onClick={()=>void discard()}><Trash2 size={16}/>{acting?'Solicitando…':'Confirmar descarte'}</button></footer>
 </section></div>}
 </div>
}
