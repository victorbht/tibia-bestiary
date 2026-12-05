import HuntPerformance, {type PersonalPerformance} from "./HuntPerformance";
import {QuestAccessBadge,useQuestAccess} from './QuestAccess';
import CreatureLoading from "./CreatureLoading";
import { useEffect, useState, type ReactNode } from 'react';
import { MapPin, PawPrint, RefreshCw, Sparkles, Star, Target, Users, ChartNoAxesCombined, Coins } from 'lucide-react';

type Creature = { creature_id:number; name:string; image_url?:string|null; bestiary_class?:string|null; difficulty?:string|null; kills:number; kills_required:number; remaining_kills:number; progress_percent:number; charm_points:number; completed:boolean; density:string; is_objective:boolean; is_weekly_target:boolean; paw_tasks:string[] };
type Spot = { performance:PersonalPerformance|null;history_ranking_ready:boolean;ranking_metric:string;slug:string; name:string; location:string; recommended_level:string; access_notes:string; source:string; confidence:string; reason:string; above_level:boolean; estimated_min_level:number|null; vocation_fit:string; team_recommended:boolean; seasonal:boolean; useful_creatures_count:number; useful_charm_points:number; weekly_targets_count:number; favorite_count:number; paw_tasks:{slug:string;name:string;remaining_kills:number}[]; creatures:Creature[]; missing_from_catalog:string[] };
type Plan = { character:{name:string;level:number;vocation?:string|null}; spots:Spot[]; notice:string; performance_notice:string; summary:{available_spots:number;filtered_spots:number;shown_spots:number;weekly_targets:number;active_paw_tasks:number;seasonal_spots:number;weekly_without_spots:number;tested_spots:number;untested_spots:number} };
type Request = <T>(path:string, options?:RequestInit)=>Promise<T>;
const count=(value:number)=>value.toLocaleString('pt-BR');

export default function PersonalizedHunts({characterId,request,onPlan,avatar}:{characterId:number;request:Request;onPlan:(item:Creature)=>void;avatar:(item:Creature)=>ReactNode}) {
 const access=useQuestAccess();const[accessFilter,setAccessFilter]=useState('all');
 const [data,setData]=useState<Plan|null>(null);
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState('');
 const [withinLevel,setWithinLevel]=useState(false);
 const [vocationOnly,setVocationOnly]=useState(false);
 const [seasonal,setSeasonal]=useState(false);
 const [revision,setRevision]=useState(0);
 const [shown,setShown]=useState(10);
 const [goal,setGoal]=useState<"bestiary"|"xp"|"profit">("bestiary");
 const [historyFilter,setHistoryFilter]=useState("all");
 useEffect(()=>{
  let stopped=false;setLoading(true);setError('');setShown(10);
  void request<Plan>(`/characters/${characterId}/hunt-planner/recommendations?within_level=${withinLevel}&vocation_only=${vocationOnly}&include_seasonal=${seasonal}&goal=${goal}&history_filter=${historyFilter}`)
   .then(value=>{if(!stopped)setData(value)})
   .catch(err=>{if(!stopped)setError(err instanceof Error?err.message:'Não foi possível carregar as sugestões.')})
   .finally(()=>{if(!stopped)setLoading(false)});
  return()=>{stopped=true};
 },[characterId,request,withinLevel,vocationOnly,seasonal,revision,goal,historyFilter]);
 const spots=(data?.spots??[]).filter(spot=>accessFilter==='all'||(access.data?.spot_access[spot.slug]?.status??'unmapped')===accessFilter);
 return <section className="personalized-hunts" aria-label="Hunts para você">
  <div className="objective-dialog-intro"><span className="home-symbol"><Sparkles size={27}/></span><div><h4>Sua próxima hunt, com propósito</h4><p>Combine bestiários pendentes, favoritos, weekly e Paw and Fur em locais da base de referências.</p></div></div>
  {data&&<div className="weekly-profile"><strong>{data.character.name}</strong><span>Nível {data.character.level||'não informado'} · {data.character.vocation||'Vocação não informada'}</span></div>}
  <div className="performance-goals" role="group" aria-label="Objetivo da hunt">{([{key:'bestiary',label:'Bestiário',Icon:Target},{key:'xp',label:'Experiência',Icon:ChartNoAxesCombined},{key:'profit',label:'Profit',Icon:Coins}] as const).map(({key,label,Icon})=><button type="button" key={key} aria-pressed={goal===key} className={goal===key?'selected':''} disabled={loading} onClick={()=>setGoal(key)}><Icon size={17}/>{label}</button>)}</div>
  <label className="performance-history-filter">Acesso do personagem<select aria-label="Filtrar hunts por acesso" disabled={access.loading||!access.data} value={accessFilter} onChange={event=>{setAccessFilter(event.target.value);setShown(10)}}><option value="all">Todos os acessos</option><option value="unlocked">Liberados no checklist</option><option value="conditional">Com condição de entrada</option><option value="pending">Pendentes no checklist</option><option value="unknown">Ainda não informados</option><option value="unmapped">Ainda não mapeados</option></select></label>
  <label className="performance-history-filter">Histórico pessoal<select aria-label="Filtrar sugestões por histórico" disabled={loading} value={historyFilter} onChange={event=>setHistoryFilter(event.target.value)}><option value="all">Todos os locais</option><option value="tested">Com sessões associadas</option><option value="untested">Ainda não testados</option></select></label>
  <div className="weekly-filters"><label><input type="checkbox" checked={withinLevel} disabled={loading||!data?.character.level} onChange={e=>setWithinLevel(e.target.checked)}/> Ocultar acima do meu nível</label><label><input type="checkbox" checked={vocationOnly} disabled={loading||!data?.character.vocation} onChange={e=>setVocationOnly(e.target.checked)}/> Evitar outra especialização</label><label><input type="checkbox" checked={seasonal} disabled={loading} onChange={e=>setSeasonal(e.target.checked)}/> Incluir eventos sazonais</label><button type="button" className="small-button" disabled={loading} onClick={()=>setRevision(v=>v+1)}><RefreshCw size={14}/> Atualizar</button></div>
  {loading&&<CreatureLoading label="Cruzando seus objetivos com os respawns…" />}
  {error&&<div className="online-alert error" role="alert">{error}<button className="small-button" onClick={()=>setRevision(v=>v+1)}>Tentar novamente</button></div>}
  {!loading&&!error&&data&&<>
   <details className="evolution-method"><summary>Como seu histórico influencia a ordem?</summary><p className="home-support">{data.performance_notice}</p></details>
   <div className="objective-summary"><div><strong>{spots.length}</strong><span>Locais sugeridos</span></div><div><strong>{data.summary.weekly_targets}</strong><span>Alvos da weekly</span></div><div><strong>{data.summary.active_paw_tasks}</strong><span>Tasks Paw and Fur pendentes</span></div></div>
   {(!data.character.level||!data.character.vocation)&&<p className="objective-no-spots">Informe level e vocação em Gerenciar personagens para refinar as sugestões.</p>}
   {data.summary.weekly_without_spots>0&&<p className="home-support">{data.summary.weekly_without_spots} alvos da weekly ainda não têm local com referência na base.</p>}
   {spots.length===0&&<div className="change-empty"><MapPin size={28}/><p>Nenhum local corresponde aos objetivos e filtros atuais. Ajuste os filtros ou revise suas tasks e criaturas pendentes.</p></div>}
   <div className="planner-list">{spots.slice(0,shown).map((spot,index)=><article key={spot.slug} className="planner-card personalized-spot">
    <div className="planner-card-head"><div><p className="eyebrow">Opção {index+1} · Planejador beta</p><h3>{spot.name}</h3></div><span className={`confidence-pill ${spot.confidence}`}>Confiança {spot.confidence}</span></div>
    <p className="weekly-reason"><Sparkles size={17}/>{spot.reason}</p>
    <div className="recommendation-chips"><span><Target size={14}/>{spot.useful_creatures_count} {spot.useful_creatures_count===1?'bestiário':'bestiários'}</span>{spot.weekly_targets_count>0&&<span><Target size={14}/>{spot.weekly_targets_count} weekly</span>}{spot.paw_tasks.length>0&&<span><PawPrint size={14}/>{spot.paw_tasks.length} Paw and Fur</span>}{spot.favorite_count>0&&<span><Star size={14}/>{spot.favorite_count} {spot.favorite_count===1?'favorito':'favoritos'}</span>}</div>
    <div className="planner-meta"><span><MapPin size={14}/>{spot.location}</span><span>Nível {spot.recommended_level}</span>{spot.team_recommended&&<span><Users size={14}/>Duo/equipe</span>}<span>Até {count(spot.useful_charm_points)} CP ao completar</span></div>
    {spot.above_level&&<p className="objective-no-spots">Acima da referência de nível do personagem.</p>}
    {!spot.estimated_min_level&&<p className="home-support">Sem referência numérica de nível para comparar.</p>}
    <p className="home-support">{spot.vocation_fit==='different'?'Local indicado para magos; a vocação do personagem é diferente.':spot.vocation_fit==='compatible'?'Indicação para magos compatível com sua vocação.':'Sem indicação específica de vocação na base.'}</p>
    {spot.seasonal&&<p className="objective-no-spots">Evento sazonal: não é um respawn permanente. Confira o período e as condições abaixo.</p>}
    <HuntPerformance data={spot.performance} ready={spot.history_ranking_ready} metric={spot.ranking_metric}/>
    <QuestAccessBadge spotSlug={spot.slug}/><p className="planner-notes">{spot.access_notes}</p>
    {spot.paw_tasks.length>0&&<div className="recommendation-tasks">{spot.paw_tasks.map(task=><span key={task.slug}><PawPrint size={14}/>{task.name} · faltam {count(task.remaining_kills)} na task</span>)}</div>}
    <div className="objective-spot-creatures">{spot.creatures.map(creature=><button type="button" key={creature.creature_id} className={creature.is_weekly_target||creature.is_objective||creature.paw_tasks.length?'is-objective':''} onClick={()=>onPlan(creature)}>{avatar(creature)}<span><strong>{creature.name}{creature.is_objective&&<Star size={12}/ >}{creature.is_weekly_target&&<Target size={12}/ >}{creature.paw_tasks.length>0&&<PawPrint size={12}/ >}</strong><small>{creature.completed?'Bestiário completo':`Faltam ${count(creature.remaining_kills)} no bestiário`} · respawn {creature.density}</small>{(creature.is_weekly_target||creature.paw_tasks.length>0)&&<small>{[creature.is_weekly_target?'Weekly':'',...creature.paw_tasks].filter(Boolean).join(' · ')}</small>}</span></button>)}</div>
    <details className="evolution-method"><summary>Fonte e critérios</summary><p className="home-support">{spot.source}</p>{spot.missing_from_catalog.length>0&&<p className="home-support">Fora do catálogo: {spot.missing_from_catalog.join(', ')}.</p>}<p className="home-support">{data.notice}</p></details>
   </article>)}</div>
   {shown<spots.length&&<button type="button" className="small-button" onClick={()=>setShown(v=>v+10)}>Mostrar mais sugestões</button>}
   <p className="home-support">Exibindo {Math.min(shown,spots.length)} de {spots.length} locais{data.summary.filtered_spots>40?' (limite de 40 opções por consulta)':''}. {accessFilter!=='all'&&'O filtro de acesso considera as opções desta consulta. '} {data.notice}</p>
  </>}
 </section>;
}
