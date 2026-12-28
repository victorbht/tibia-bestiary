import {useId,useRef,type ReactNode} from 'react';
import './detailSections.css';
export default function DetailSections({label,tabs,value,onChange,children}:{label:string;tabs:{id:string;label:string;icon?:ReactNode}[];value:string;onChange:(value:string)=>void;children:ReactNode}){
 const container=useRef<HTMLDivElement>(null);
 const select=(next:string)=>{onChange(next);requestAnimationFrame(()=>{const pane=container.current?.closest<HTMLElement>('.dialog-content');if(pane)pane.scrollTo({top:0,behavior:'instant'})})};
 const id=useId(),active=tabs.find(tab=>tab.id===value)??tabs[0];
 return <div className="detail-sections" ref={container}><div className="detail-tabs-bar" role="tablist" aria-label={label}>{tabs.map((tab,index)=><button type="button" role="tab" key={tab.id} id={`${id}-${tab.id}`} aria-selected={active.id===tab.id} aria-controls={`${id}-panel`} tabIndex={active.id===tab.id?0:-1} onClick={()=>select(tab.id)} onKeyDown={event=>{
  const next=event.key==='Home'?0:event.key==='End'?tabs.length-1:event.key==='ArrowRight'?(index+1)%tabs.length:event.key==='ArrowLeft'?(index+tabs.length-1)%tabs.length:null;
  if(next!==null){event.preventDefault();select(tabs[next].id);document.getElementById(`${id}-${tabs[next].id}`)?.focus({preventScroll:true})}
 }}>{tab.icon}<span>{tab.label}</span></button>)}</div><section id={`${id}-panel`} role="tabpanel" aria-labelledby={`${id}-${active.id}`} tabIndex={0} className="detail-section-panel">{children}</section></div>;
}
