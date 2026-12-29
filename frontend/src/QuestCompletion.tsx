import {CheckCircle2,Flag,RotateCcw} from 'lucide-react';
import type {Quest} from './QuestAccess';
import './questCompletion.css';
export default function QuestCompletion({quest,busy,onStatus}:{quest:Quest;busy:boolean;onStatus:(status:Quest['status'])=>void}){
 const complete=quest.status==='completed',ready=quest.milestones.length>0&&quest.milestones.every(step=>quest.unlocked.includes(step.slug));
 const checklist=!!quest.checklist_only,Icon=complete||ready?CheckCircle2:Flag;
 const title=complete?(checklist?'Checklist conferido':'Quest concluída'):ready?'Etapas confirmadas':checklist?'Conferir checklist':'Concluir a quest';
 const help=complete?'Reabrir mantém as etapas marcadas.':ready?(checklist?'Confirme que todos os marcos foram conferidos.':'Etapas marcadas. Falta confirmar a conclusão da quest.'):(checklist?'Confirmar também marca todos os marcos cadastrados.':'Confirme apenas se terminou no jogo. As etapas cadastradas também serão marcadas.');
 return <section className={`quest-completion-action ${complete?'is-complete':ready?'is-ready':''}`} aria-label={`Conclusão de ${quest.name}`}>
 <Icon size={20}/><div><strong>{title}</strong><p>{help}</p></div>
 <button type="button" className={complete?'secondary':ready?'primary-action':'secondary'} disabled={busy} onClick={()=>onStatus(complete?'in_progress':'completed')} aria-label={`${complete?(checklist?'Reabrir checklist':'Reabrir quest'):(checklist?'Conferir checklist':'Concluir quest')}: ${quest.name}`}>
 {complete?<RotateCcw size={16}/>:<CheckCircle2 size={16}/>}<span>{busy?'Salvando…':complete?(checklist?'Reabrir checklist':'Reabrir quest'):(checklist?'Conferir checklist':'Concluir quest')}</span>
 </button>
 </section>;
}
