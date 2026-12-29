import {CheckCircle2,HelpCircle,LockKeyhole,ChevronRight,Target,BookOpen} from 'lucide-react';
import {useQuestAccess,openQuestChecklist,QuestAccessBadge} from './QuestAccess';
import {bossReadiness,readinessLabels,type BossForReadiness,type BossReadiness} from './bossEligibility';
import './bossReadiness.css';
export function BossReadinessBadge({assessment}:{assessment:BossReadiness}){
 const Icon=assessment.status==='ready'?CheckCircle2:assessment.status==='level_blocked'||assessment.status==='access_pending'?LockKeyhole:HelpCircle;
 return <span className={`boss-readiness-badge ${assessment.status}`}><Icon size={13}/>{readinessLabels[assessment.status]}{assessment.belowRecommended&&<small>· Abaixo do recomendado</small>}</span>;
}
export function BossPersonalFilters({name,selected,counts,disabled,onChange,onNextReward}:{name:string;selected:string;counts:Record<string,number>;disabled:boolean;onChange:(value:string)=>void;onNextReward:()=>void}){
 return <section className="boss-personal-filters" aria-label="Bosses para meu personagem"><header><div><Target size={19}/><strong>Bosses para {name}</strong></div><button type="button" className="small-button" onClick={onNextReward}>Próxima recompensa de BP</button></header><div className="boss-personal-options" role="group" aria-label="Filtrar requisitos do personagem">{[['all','Todos'],...Object.entries(readinessLabels)].map(([value,label])=><button type="button" key={value} aria-pressed={selected===value} disabled={disabled&&value!=='all'} onClick={()=>onChange(value)}>{label}<b>{counts[value]??0}</b></button>)}</div><small>Conforme o nível e o checklist deste personagem. Não confirma respawn, cooldown ou preparo para solo.</small></section>;
}
export function BossPersonalAccess({boss,onNavigate}:{boss:BossForReadiness;onNavigate:()=>void}){
 const {data,characterId,loading,error,refresh}=useQuestAccess();
 const valid=!loading&&!error&&data?.character.id===characterId?data:null;
 const assessment=bossReadiness(boss,valid?.character??null,valid);
 const routes=[...new Map((valid?.boss_access[boss.name.toLocaleLowerCase('en')]?.requirements??[]).map(step=>[step.quest_slug,step])).values()];
 return <section className="boss-personal-access"><BossReadinessBadge assessment={assessment}/><QuestAccessBadge bossName={boss.name}/>{routes.length>0&&<nav className="boss-access-routes" aria-label="Guias de acesso ao boss">{routes.map(step=><button key={step.quest_slug} type="button" className="small-button" onClick={()=>{onNavigate();openQuestChecklist(step.quest_slug,'bosses')}}><BookOpen size={14}/>{step.quest_name}<ChevronRight size={13}/></button>)}</nav>}{error&&<button className="small-button" onClick={refresh}>Recarregar checklist</button>}{assessment.missing.length>0&&<details><summary>{assessment.missing.length} {assessment.missing.length===1?'etapa a revisar':'etapas a revisar'}</summary><ul>{assessment.missing.map(step=>{const quest=valid?.quests.find(q=>q.slug===step.quest_slug),mission=quest?.milestones.find(m=>`${quest.slug}:${m.slug}`===step.key);return <li key={step.key}><div><strong>{step.title}</strong><small>{step.quest_name} · {step.confirmed?'Falta concluir':'Não confirmado no checklist'}</small>{mission?.quest_log?.missions.length?<small>Quest Log: {mission.quest_log.missions.join(' · ')}</small>:null}</div><button type="button" className="small-button" onClick={()=>{onNavigate();openQuestChecklist(step.quest_slug,'bosses')}}>Ver missão<ChevronRight size={13}/></button></li>})}</ul></details>}</section>;
}
