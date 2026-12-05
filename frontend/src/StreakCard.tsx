import CreatureLoading from "./CreatureLoading";
import { useEffect, useState } from 'react';
import { Check, Flame, ShieldCheck, Target, Trophy } from 'lucide-react';
type Streak = { current:number; best:number; timezone:string; today:string; today_valid_kills:number; today_target:number; today_met:boolean; remaining:number; tracking_start:string|null; next_milestone:number|null; next_goal:{effective_day:string;target:number}|null; days:{date:string;valid_kills:number;target:number;met:boolean}[] };
type Request=<T>(path:string, options?:RequestInit)=>Promise<T>;
const count=(value:number)=>value.toLocaleString('pt-BR');
export default function StreakCard({characterId,revision,onGoals,request}:{characterId:number;revision:unknown;onGoals:()=>void;request:Request}){
  const[data,setData]=useState<Streak|null>(null);const[error,setError]=useState('');const[version,setVersion]=useState(0);
  useEffect(()=>{const refresh=()=>setVersion(value=>value+1);window.addEventListener('tracker:goals-changed',refresh);return()=>window.removeEventListener('tracker:goals-changed',refresh)},[]);
  useEffect(()=>{
    const day=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
    let previous=day();
    const check=()=>{const current=day();if(current!==previous){previous=current;setVersion(value=>value+1)}};
    const visible=()=>{if(document.visibilityState==='visible'){check();setVersion(value=>value+1)}};
    const timer=window.setInterval(check,60000);document.addEventListener('visibilitychange',visible);
    return()=>{clearInterval(timer);document.removeEventListener('visibilitychange',visible)};
  },[]);

  useEffect(()=>{let stopped=false;setError('');void request<Streak>(`/characters/${characterId}/streak`).then(value=>{if(!stopped)setData(value)}).catch(()=>{if(!stopped)setError('Não foi possível carregar sua sequência.')});return()=>{stopped=true}},[characterId,revision,version,request]);
  const date=(value:string)=>new Date(value+'T12:00:00-03:00').toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit',timeZone:'America/Sao_Paulo'});
  return <section className={`home-card streak-card ${data?.today_met?'achieved':''}`} aria-label="Sequência de metas diárias"><header className="home-card-heading"><div><p className="eyebrow">UM DIA DE CADA VEZ</p><h3><Flame size={21}/> Sua chama diária</h3></div><button className="home-text-button" onClick={onGoals}><Target size={15}/> Ajustar meta</button></header>
    {error?<p role="alert" className="home-support">{error} <button className="small-button" onClick={()=>setVersion(value=>value+1)}>Tentar novamente</button></p>:!data?<CreatureLoading label="Carregando sequência…" />:<>
      <div className="streak-score"><span className="streak-flame"><Flame size={36}/></span><div><strong>{data.current}<small> {data.current===1?'dia':'dias'}</small></strong><span>{data.today_met?'Meta de hoje conquistada!':data.current?'Sua sequência continua viva hoje':'Vamos acender essa chama?'}</span></div><div className="streak-record"><Trophy size={18}/><strong>{data.best} {data.best===1?'dia':'dias'}</strong><span>melhor sequência</span></div></div>
      <div className="streak-calendar" aria-label="Metas nos últimos sete dias">{data.days.map(day=><div key={day.date} className={`${day.met?'met':''} ${day.date===data.today?'today':''}`} title={`${date(day.date)} · ${count(day.valid_kills)} kills válidas${day.target?` / meta de ${count(day.target)}`:' · sem meta registrada'}`}><span>{new Date(day.date+'T12:00:00-03:00').toLocaleDateString('pt-BR',{weekday:'short',timeZone:'America/Sao_Paulo'}).replace('.','')}</span><i>{day.met?<Check size={16}/>:day.date===data.today?<Flame size={15}/>:<span>·</span>}</i><small>{date(day.date)}</small></div>)}</div>
      {data.today_target>0?<div className="streak-today"><div><strong>{count(data.today_valid_kills)} / {count(data.today_target)} kills válidas</strong><span>{data.today_met?<><ShieldCheck size={14}/> Dia garantido</>:<>{count(data.remaining)} para {data.current?'manter a sequência':'atingir a meta de hoje'}</>}</span></div><progress value={Math.min(data.today_valid_kills,data.today_target)} max={data.today_target} aria-label="Meta da sequência hoje"/></div>:<div className="streak-start"><p>Defina uma meta diária de kills válidas para começar sua sequência.</p><button className="small-button" onClick={onGoals}>Definir meta diária</button></div>}
      <div className="streak-milestone"><Flame size={16}/><span>{data.next_milestone?`Próxima badge: ${data.next_milestone} dias consecutivos no mesmo personagem`:'Todas as badges de sequência conquistadas!'}</span></div>
      {data.next_goal&&<p className="streak-rule-note">A nova meta de {count(data.next_goal.target)} kills {data.next_goal.target===0?'desativa a sequência':'entra em vigor'} em {date(data.next_goal.effective_day)}. A meta de hoje permanece registrada.</p>}
      <details className="evolution-method"><summary>Como a sequência funciona</summary><p className="home-support">Contam as kills válidas das hunts importadas em cada dia, no horário de São Paulo. Hoje pode estar pendente: sua sequência só quebra ao terminar um dia sem meta atingida. Metas alteradas valem no dia seguinte; não reescrevem o passado. As badges usam sua melhor sequência por personagem.</p><p className="home-support">{data.tracking_start?`Registro das metas iniciado em ${date(data.tracking_start)}. Dias anteriores sem uma meta registrada não contam.`:'O registro começa ao definir uma meta ou na primeira nova hunt válida com a meta já configurada. Não presumimos metas de dias antigos.'} Correções e exclusões de hunts podem recalcular as conquistas.</p></details>
    </>}
  </section>;
}
