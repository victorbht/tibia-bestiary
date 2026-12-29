import {useEffect,useState,type CSSProperties} from 'react';
import {createPortal} from 'react-dom';
import {Check,ChevronRight,ShieldCheck,Sparkles,Trophy,X} from 'lucide-react';
import {completionBatches,type CompletionBatch} from './completionRewards.mjs';
import './completionCelebration.css';
const n=(value:number)=>value.toLocaleString('pt-BR');
function RollingTotal({from,to,reduced}:{from:number;to:number;reduced:boolean}){
 const[value,setValue]=useState(reduced?to:from);
 useEffect(()=>{
  if(reduced){setValue(to);return}
  setValue(from);let frame=0,start:number|undefined,last=0;
  const tick=(time:number)=>{start??=time;const progress=Math.min(1,(time-start)/1100);if(time-last>35||progress===1){setValue(Math.round(from+(to-from)*(1-(1-progress)**3)));last=time}if(progress<1)frame=requestAnimationFrame(tick)};
  frame=requestAnimationFrame(tick);return()=>cancelAnimationFrame(frame);
 },[from,to,reduced]);
 return <span className={`completion-total ${String(to).length>8?'is-long':''}`} aria-hidden="true">{[...n(value)].map((digit,index)=><span className={/\d/.test(digit)?'completion-digit':'completion-separator'} key={index}><i key={digit}>{digit}</i></span>)}</span>;
}
function RewardSprite({entry}:{entry:CompletionBatch['entries'][number]}){const[failed,setFailed]=useState(false);return <span className="completion-sprite">{entry.image_url&&!failed?<img src={entry.image_url} alt="" onError={()=>setFailed(true)}/>:<ShieldCheck size={26}/>}</span>}
export default function CompletionCelebration(){
 const[queue,setQueue]=useState<CompletionBatch[]>([]),[blocked,setBlocked]=useState(true),[paused,setPaused]=useState(false),[reduced,setReduced]=useState(()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches);
 useEffect(()=>{
  const seen=new Set<string>();const receive=(event:Event)=>{const fresh=completionBatches((event as CustomEvent).detail).filter(row=>!seen.has(row.key));fresh.forEach(row=>seen.add(row.key));if(fresh.length)setQueue(previous=>[...previous,...fresh]);};
  window.addEventListener('tracker:completion-rewards',receive);return()=>window.removeEventListener('tracker:completion-rewards',receive);
 },[]);
 useEffect(()=>{const check=()=>setBlocked(document.hidden||!!document.querySelector('dialog[open],[role="dialog"][aria-modal="true"]'));check();const observer=new MutationObserver(check);observer.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['open','role','aria-modal']});document.addEventListener('visibilitychange',check);return()=>{observer.disconnect();document.removeEventListener('visibilitychange',check)}},[]);
 useEffect(()=>{const media=window.matchMedia('(prefers-reduced-motion: reduce)'),change=()=>setReduced(media.matches);media.addEventListener('change',change);return()=>media.removeEventListener('change',change)},[]);
 const batch=queue[0];const advance=()=>{setPaused(false);setQueue(previous=>previous.slice(1))};
 useEffect(()=>{if(!batch||blocked||paused)return;const timer=setTimeout(()=>setQueue(previous=>previous.slice(1)),7000);return()=>clearTimeout(timer)},[batch,blocked,paused]);
 useEffect(()=>{if(!batch||blocked)return;const escape=(event:KeyboardEvent)=>{if(event.key==='Escape'&&!document.querySelector('dialog[open],[role="dialog"][aria-modal="true"]')){event.stopImmediatePropagation();setPaused(false);setQueue(previous=>previous.slice(1))}};window.addEventListener('keydown',escape,true);return()=>window.removeEventListener('keydown',escape,true)},[batch,blocked]);
 if(!batch||blocked)return null;
 const boss=batch.catalog==='bosstiary',unit=boss?'BP':'CP',Icon=boss?Trophy:Sparkles;
 return createPortal(<aside key={batch.key} data-completion-celebration className={`completion-celebration ${boss?'is-boss':''}`} aria-label={boss?'Bosstiary concluído':'Bestiary concluído'} onMouseEnter={()=>setPaused(true)} onMouseLeave={()=>setPaused(false)} onFocusCapture={()=>setPaused(true)} onBlurCapture={event=>{if(!event.currentTarget.contains(event.relatedTarget as Node))setPaused(false)}}>
 <div className="completion-effects" aria-hidden="true">{Array.from({length:12},(_,index)=><i key={index} style={{'--particle':index} as CSSProperties}/>)}</div>
 <button type="button" className="completion-close" aria-label="Fechar comemoração de conclusão" onClick={advance}><X size={18}/></button>
 <div className="completion-announcement" role="status" aria-live="polite" aria-atomic="true">Parabéns, {batch.character_name}! {batch.entries.map(entry=>entry.name).join(', ')}: {boss?'Bosstiary':'Bestiary'} concluído. +{n(batch.completion_points)} {boss?'Boss Points':'Charm Points'} por conclusão. Total confirmado: {n(batch.total_after)}.</div>
 <header><span><Check size={13}/>{boss?'Bosstiary concluído!':'Bestiary completo!'}</span><small>{batch.character_name}</small></header>
 <div className="completion-entries">{batch.entries.map(entry=><div key={entry.id}><RewardSprite entry={entry}/><strong>{entry.name}</strong><span>+{n(entry.points)} {unit}</span></div>)}</div>
 <footer><Icon size={19}/><div><small>Total de {boss?'Boss Points':'Charm Points'}</small><RollingTotal from={batch.total_before} to={batch.total_after} reduced={reduced}/><small className="completion-equation">{n(batch.total_before)} {batch.total_after>=batch.total_before?'+':'−'} {n(Math.abs(batch.total_after-batch.total_before))} = {n(batch.total_after)}</small></div></footer>
 {batch.other_points!==0&&<p className="completion-other">{batch.other_points>0?'+':'−'}{n(Math.abs(batch.other_points))} {unit} em outros avanços/ajustes desta atualização.</p>}
 {queue.length>1&&<button type="button" className="completion-next" onClick={advance}>Próxima comemoração · {queue.length-1}<ChevronRight size={14}/></button>}
 </aside>,document.body);
}
