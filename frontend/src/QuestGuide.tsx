import {BookOpen,CheckCircle2,ChevronRight,ExternalLink,Flag,HelpCircle,MapPin,ShieldCheck,Trophy,UnlockKeyhole} from 'lucide-react';
import type {Quest} from './QuestAccess';
import {openQuestChecklist} from './QuestAccess';
import {questBenefits,questPrerequisites} from './questList.mjs';
import {MapSpotButton} from './MapLink';

const date=(value:string)=>value.split('-').reverse().join('/');
export function questBenefitPreview(q:Quest){
 if(q.guide)return q.guide.purpose;
 const b=questBenefits(q);
 return b.cosmetics[0]??b.hunts[0]?.name??b.bosses[0]?.name??q.milestones[0]?.title??'Confira os marcos da quest';
}
export default function QuestGuide({quest:q,level,onStep}:{quest:Quest;level:number;onStep:(slug:string)=>void}){
 const prerequisites=questPrerequisites(q),logCount=q.milestones.filter(m=>m.quest_log).length;
 const pending=q.milestones.filter(m=>!q.unlocked.includes(m.slug)),dependency=q.dependency_steps?.find(d=>!d.unlocked);
 const minimum=q.required_level==null?'Por etapa':q.required_level===0?'Sem mínimo geral':`Level ${q.required_level}`;
 const minimumState=q.required_level==null?'Conferir a etapa':!level?'Informe o level do personagem':q.required_level>level?`Faltam ${q.required_level-level} levels`:'Mínimo geral atendido';
 return <section className="quest-guide" aria-label={`Planejamento de ${q.name}`}>
  <div className="quest-guide-purpose"><UnlockKeyhole size={19}/><div><small>O que você ganha</small><p>{questBenefitPreview(q)}</p></div></div>
  <div className="quest-preparation" aria-label="Requisitos do personagem">
   <div className={q.required_level!=null&&level>0&&q.required_level<=level?'confirmed':''}><ShieldCheck size={18}/><span><small>Mínimo obrigatório</small><strong>{minimum}</strong><small>{minimumState}</small></span></div>
   <div><Flag size={18}/><span><small>Level recomendado</small><strong>{q.recommended_level?`${q.recommended_level}+`:'A conferir'}</strong><small>{q.recommended_level&&level>0?(level>=q.recommended_level?'Referência de level atendida':'Combate acima do level atual'):'Varia por etapa e equipe'}</small></span></div>
   <div className={prerequisites==='confirmed'?'confirmed':''}>{prerequisites==='confirmed'?<CheckCircle2 size={18}/>:<HelpCircle size={18}/>}<span><small>Quests anteriores</small><strong>{prerequisites==='none'?'Sem vínculo cadastrado':prerequisites==='confirmed'?'Confirmadas':`${q.dependencies.filter(key=>!q.dependency_steps?.some(d=>d.key===key&&d.unlocked)).length} a conferir`}</strong><small>{prerequisites==='none'?'Itens e condições locais podem ser necessários':'Conforme seu checklist salvo'}</small></span></div>
  </div>
  {q.level_note&&<p className="quest-guide-level-note">{q.level_note}</p>}
  {dependency&&<button type="button" className="quest-guide-next" onClick={()=>openQuestChecklist(dependency.quest_slug)}><ShieldCheck size={18}/><span><small>Pré-requisito a conferir</small><strong>{dependency.quest_name}</strong><small>{dependency.title}</small></span><ChevronRight size={17}/></button>}
  {!!pending.length&&<button type="button" className="quest-guide-next" onClick={()=>onStep(pending[0].slug)}><Flag size={18}/><span><small>{q.status==='unknown'?'Comece conferindo no jogo':'Etapa ainda não confirmada'} · {pending.length} pendente{pending.length===1?'':'s'}</small><strong>{pending[0].title}</strong></span><ChevronRight size={17}/></button>}
  {!!q.guide?.route?.length&&<details className="quest-brief quest-route"><summary><MapPin size={15}/> Caminho de acesso · {q.guide.route.length} passos</summary><ol>{q.guide.route.map(step=><li key={step.title}><strong>{step.title}</strong><p>{step.detail}</p></li>)}</ol><small>Guia de percurso. Confirme os marcos abaixo após verificar no jogo.</small></details>}
  {q.guide&&<details className="quest-brief"><summary><MapPin size={15}/> Como começar e o que preparar</summary><p><strong>{q.guide.start.npc}</strong><br/>{q.guide.start.place}</p><ul>{q.guide.prepare.map(text=><li key={text}>{text}</li>)}</ul><p className="quest-guide-caution">{q.guide.caution}</p><a href={q.guide.source_url} target="_blank" rel="noreferrer">Fonte deste resumo <ExternalLink size={12}/></a><small>Conferido em {date(q.guide.reviewed_at)} · preparação resumida, não lista completa de itens.</small>{!!q.guide.related_quests?.length&&<div className="quest-guide-related">{q.guide.related_quests.map(related=><button type="button" className="small-button" key={related.slug} onClick={()=>openQuestChecklist(related.slug)}>{related.label}<ChevronRight size={14}/></button>)}</div>}</details>}
  <div className="quest-reference-coverage"><BookOpen size={14}/><span>Quest Log: <strong>{logCount}/{q.milestones.length}</strong> etapas com referência{q.quest_log?` · ${date(q.quest_log.reviewed_at)}`:''}</span></div>
 </section>;
}

export function QuestBenefits({quest:q}:{quest:Quest}){
 const b=questBenefits(q);
 if(!b.hunts.length&&!b.bosses.length&&b.cosmetics.length)return null;
 return (<section className="quest-benefits" aria-label="Desbloqueios da quest"><h5><UnlockKeyhole size={16}/> Desbloqueios relacionados</h5><p>Cada local considera todos os requisitos mapeados, além das condições de entrada. As recompensas precisam ser coletadas no jogo.</p>
   {!!b.hunts.length&&<ul aria-label="Hunts relacionadas">{b.hunts.map(h=><li key={h.slug}><MapPin size={16}/><span><strong>{h.name}</strong><small>{h.status==='unlocked'?'Acessos confirmados':h.status==='conditional'?'Conferir condição local':'Acessos a conferir'}</small></span><MapSpotButton slug={h.slug} mapped={q.milestones.some(m=>m.map_spots?.some(p=>p.spot_slug===h.slug))} label="Mapa"/></li>)}</ul>}
   {!!b.bosses.length&&<ul aria-label="Bosses relacionados">{b.bosses.map(boss=><li key={boss.name}><Trophy size={16}/><span><strong>{boss.name}</strong><small>{boss.status==='unlocked'?'Acessos confirmados':boss.status==='conditional'?'Conferir condição local':'Acessos a conferir'}</small></span></li>)}</ul>}
   {!b.hunts.length&&!b.bosses.length&&<p>Não há hunts ou bosses vinculados a estes marcos no catálogo. Consulte as etapas e a fonte para os demais benefícios.</p>}
  </section>);
}
