import { useEffect, useRef, useState, type ReactNode } from 'react';
import { CalendarClock, Check, ChevronRight, Clock, X } from 'lucide-react';
type Status = { cycle_start:string; reset_at:string; due:boolean };
type Api = (path:string, options?:RequestInit)=>Promise<any>;
export default function WeeklyTaskReminder({ api, loginKey, renderDialog }: { api:Api; loginKey:string; renderDialog:(children:ReactNode, close:()=>void, busy:boolean)=>ReactNode }) {
  const [status,setStatus]=useState<Status|null>(null);const [open,setOpen]=useState(false);const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  const acknowledging=useRef(false);
  const storageKey=(cycle:string)=>`tracker:weekly-reminder:${loginKey}:${cycle}`;
  useEffect(()=>{
    let stopped=false;
    void api('/online/weekly-reminder').then((value:Status)=>{
      if(stopped)return;setStatus(value);
      let seen=false;try{seen=sessionStorage.getItem(storageKey(value.cycle_start))==='dismissed';}catch{}
      setOpen(value.due&&!seen);
    }).catch(()=>{ /* Reminder availability must not block sign-in. */ });
    return()=>{stopped=true;};
  },[api,loginKey]);
  function dismiss(){if(busy)return;setOpen(false);if(status)try{sessionStorage.setItem(storageKey(status.cycle_start),'dismissed');}catch{}}
  async function confirm(cycle:string){
    if(acknowledging.current)return;
    acknowledging.current=true;setBusy(true);setError('');
    try{await api('/online/weekly-reminder/acknowledge',{method:'POST',body:JSON.stringify({cycle_start:cycle})});setOpen(false);setStatus(previous=>previous?{...previous,due:false}:previous);}
    catch(err){setError(err instanceof Error?err.message:'Não foi possível confirmar. Tente novamente.');}
    finally{setBusy(false);acknowledging.current=false;}
  }
  useEffect(()=>{
    // A successful weekly save also acknowledges the current cycle. Token refreshes do not remount this component.
    let stopped=false;
    const saved=()=>{void api('/online/weekly-reminder').then((value:Status)=>{if(!stopped&&value.due)void confirm(value.cycle_start);}).catch(()=>{});};
    window.addEventListener('tracker:weekly-updated',saved);
    return()=>{stopped=true;window.removeEventListener('tracker:weekly-updated',saved);};
  },[api,loginKey]);
  if(!open||!status)return null;
  const week=new Date(`${status.cycle_start}T12:00:00-03:00`).toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit',timeZone:'America/Sao_Paulo'});
  return renderDialog(<section className="weekly-reminder"><button type="button" className="online-icon weekly-reminder-close" aria-label="Lembrar das Weekly Tasks no próximo login" disabled={busy} onClick={dismiss}><X size={19}/></button><span className="weekly-reminder-symbol"><CalendarClock size={34}/></span><p className="eyebrow">NOVA SEMANA · {week}</p><h2>Já atualizou suas Weekly Tasks?</h2><p>As tarefas renovam toda segunda-feira após o server save, atualmente às <strong>6h, no horário de São Paulo</strong>. Revise as tarefas no Tibia e atualize os alvos dos seus personagens no tracker.</p><div className="weekly-reminder-note"><Clock size={17}/><span>Se preferir fazer depois, este aviso volta no próximo login. Confirmar encerra o lembrete desta semana para sua conta.</span></div>{error&&<p role="alert" className="form-error">{error}</p>}<div className="weekly-reminder-actions"><button type="button" disabled={busy} onClick={()=>{dismiss();window.dispatchEvent(new Event('tracker:open-weekly-tasks'));}}>Atualizar Weekly Tasks <ChevronRight size={17}/></button><button type="button" className="online-secondary" disabled={busy} onClick={()=>void confirm(status.cycle_start)}><Check size={16}/>{busy?'Confirmando…':'Já atualizei'}</button><button type="button" className="online-link" disabled={busy} onClick={dismiss}>Lembrar depois</button></div></section>,dismiss,busy);
}
