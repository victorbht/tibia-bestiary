import type {QuestEncountersData} from './QuestEncounters';
import QuestJourney from './QuestJourney';
import{createContext,useContext,useEffect,useRef,useState}from'react';
import type{ReactNode}from'react';
import{BookOpen,ChevronRight,HelpCircle,LockKeyhole,UnlockKeyhole}from'lucide-react';
import CreatureLoading from'./CreatureLoading';
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
type Status='unknown'|'not_started'|'in_progress'|'completed';
export type QuestLog={name:string;source_url:string;reviewed_at:string;text_kind:string};
export type Milestone={slug:string;title:string;requirement:string;spots:string[];map_spots?:{id:string;name:string;spot_slug:string}[];bosses:string[];quest_log?:{missions:string[];hint:string}|null;unlocks?:{hunts:{slug:string;name:string;status:string}[];bosses:{name:string;status:string}[]}};
export type Quest={slug:string;name:string;categories:string[];required_level:number|null;recommended_level:number|null;source_url:string;reviewed_at:string;milestones:Milestone[];notes:string;dependencies:string[];exclusive_group:string|null;level_note:string;status:Status;unlocked:string[];quest_log?:QuestLog|null;encounters?:QuestEncountersData|null;dependency_steps?:{key:string;quest_slug:string;quest_name:string;title:string;unlocked:boolean}[]};
type Access={status:'unlocked'|'conditional'|'pending'|'unknown'|'unmapped';conditions?:string[];requirements:{key:string;quest_slug:string;quest_name:string;title:string;unlocked:boolean}[]};
export type QuestData={character:{id:number;name:string;level:number};quests:Quest[];summary:{quests:number;completed:number;unlocked:number;milestones:number};spot_access:Record<string,Access>;boss_access:Record<string,Access>;community_source:string};
type Context={characterId:number|null;data:QuestData|null;loading:boolean;error:string;busy:boolean;refresh:()=>void;save:(quest:Quest,status:Status,unlocked:string[])=>Promise<void>};
const QuestContext=createContext<Context>({characterId:null,data:null,loading:false,error:'',busy:false,refresh:()=>{},save:async()=>{}});
export const useQuestAccess=()=>useContext(QuestContext);
export function openQuestChecklist(questSlug?:string,category?:string){window.dispatchEvent(new CustomEvent('tracker:open-quests',{detail:{questSlug,category}}))}
export function QuestAccessProvider({characterId,request,children}:{characterId:number|null;request:Request;children:ReactNode}){
 const[record,setRecord]=useState<QuestData|null>(null),[loading,setLoading]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false),[version,setVersion]=useState(0);
 const currentId=useRef(characterId),sequence=useRef(0),saving=useRef(false);currentId.current=characterId;
 useEffect(()=>{const number=++sequence.current;if(!characterId){setRecord(null);setLoading(false);setError('');return}setLoading(true);setError('');void request<QuestData>(`/characters/${characterId}/quests`).then(value=>{if(sequence.current===number)setRecord(value)}).catch(err=>{if(sequence.current===number)setError(err instanceof Error?err.message:'Não foi possível carregar o checklist.')}).finally(()=>{if(sequence.current===number)setLoading(false)});return()=>{sequence.current++}},[characterId,request,version]);
 async function save(quest:Quest,status:Status,unlocked:string[]){if(!characterId||saving.current)throw Error('Aguarde o salvamento atual.');const id=characterId;saving.current=true;setBusy(true);sequence.current++;try{const value=await request<QuestData>(`/characters/${id}/quests/${quest.slug}`,{method:'PUT',body:JSON.stringify({status,unlocked})});if(currentId.current===id){setRecord(value);setLoading(false);setError('')}}finally{saving.current=false;setBusy(false)}}
 return <QuestContext.Provider value={{characterId,data:record?.character.id===characterId?record:null,loading,error,busy,refresh:()=>setVersion(value=>value+1),save}}>{children}</QuestContext.Provider>;
}
const labels={conditional:'Conferir condição de entrada',unlocked:'Acesso liberado',pending:'Acesso pendente',unknown:'Acesso não informado',unmapped:'Acesso não mapeado'};
export function QuestAccessBadge({spotSlug,bossName,milestone}:{spotSlug?:string;bossName?:string;milestone?:string}){
 const{characterId,data,loading,error}=useQuestAccess();if(!characterId)return null;
 let access:Access=spotSlug?data?.spot_access[spotSlug]??{status:'unmapped',requirements:[]}:bossName?data?.boss_access[bossName.toLocaleLowerCase('en')]??{status:'unmapped',requirements:[]}:{status:'unmapped',requirements:[]};
 if(milestone&&data){const[slug,key]=milestone.split(':');const quest=data.quests.find(q=>q.slug===slug),entry=quest?.milestones.find(m=>m.slug===key);if(quest&&entry)access={status:quest.unlocked.includes(key)?'unlocked':quest.status==='unknown'?'unknown':'pending',requirements:[{key:milestone,quest_slug:slug,quest_name:quest.name,title:entry.title,unlocked:quest.unlocked.includes(key)}]}}
 const Icon=access.status==='unlocked'?UnlockKeyhole:access.status==='pending'?LockKeyhole:HelpCircle;
 const focus=access.requirements.find(row=>!row.unlocked)??access.requirements[0];
 const label=loading?'Carregando acesso…':error?'Checklist indisponível':labels[access.status];
 if(access.status==='conditional'&&!access.requirements.length&&!loading&&!error)return <span className="quest-access-indicator"><span className="quest-access-badge conditional"><HelpCircle size={14}/>Conferir disponibilidade</span>{access.conditions?.map(condition=><small className="quest-access-condition" key={condition}>{condition}</small>)}</span>;
 return <span className="quest-access-indicator"><button type="button" className={`quest-access-badge ${error?'unknown':access.status}`} disabled={loading} title="Ver como desbloquear este acesso: pré-requisitos, etapas e referência do Quest Log. Custos e condições locais continuam valendo." onClick={()=>openQuestChecklist(focus?.quest_slug,bossName?'bosses':milestone?'qol':'hunts')}><Icon size={14}/>{label}<ChevronRight size={13}/></button>{access.conditions?.map(condition=><small className="quest-access-condition" key={condition}>{condition}</small>)}</span>;
}
export function QuestOverview(){const{data,characterId,loading,error}=useQuestAccess();if(!characterId)return null;const next=data?.quests.filter(q=>q.status!=='completed'&&q.milestones.some(m=>m.spots.length||q.slug==='travelling-trader')).sort((a,b)=>Number(b.status==='in_progress')-Number(a.status==='in_progress')||(a.recommended_level??999)-(b.recommended_level??999)).slice(0,3)??[];return <section className="home-card quest-overview"><div className="section-heading"><h3><BookOpen size={19}/> Quests e acessos</h3><button className="small-button" onClick={()=>openQuestChecklist()}>Ver checklist <ChevronRight size={14}/></button></div>{loading?<CreatureLoading compact label="Carregando acessos…"/>:error?<p className="home-support">Checklist indisponível no momento.</p>:data&&<><p className="home-support"><strong>{data.summary.unlocked}/{data.summary.milestones}</strong> acessos confirmados · <strong>{data.summary.completed}</strong> quests concluídas</p><div className="quest-next-list">{next.map(q=><button key={q.slug} className="secondary-button" onClick={()=>openQuestChecklist(q.slug)}><span>{q.name}<small>{q.unlocked.length}/{q.milestones.length} acessos confirmados</small></span><ChevronRight size={16}/></button>)}</div></>}</section>}
export default function QuestChecklist({focusQuest,initialCategory='hunts'}:{focusQuest?:string;initialCategory?:string}){
 return <QuestJourney focusQuest={focusQuest} initialCategory={initialCategory}/>;
}
