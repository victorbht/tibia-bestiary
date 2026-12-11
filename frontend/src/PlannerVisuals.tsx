import {useId,useState,type ReactNode} from 'react';
import {Check,ChevronRight,Ghost,Info} from 'lucide-react';
export function ToolHeading({icon,title,subtitle,badge}:{icon:ReactNode;title:string;subtitle:string;badge?:string}){
 return <header className="tool-heading"><span className="tool-heading-icon">{icon}</span><div><div className="tool-heading-title"><h4>{title}</h4>{badge&&<span className="tool-tag">{badge}</span>}</div><p>{subtitle}</p></div></header>;
}
export function ProgressRing({value,max,label,children,tone='green'}:{value:number;max:number;label:string;children?:ReactNode;tone?:string}){
 const fraction=max>0?Math.min(1,Math.max(0,value/max)):0;
 return <div className={`tool-ring tone-${tone}`}><svg viewBox="0 0 100 100" role="img" aria-label={`${label}: ${Math.round(fraction*100)}%`}><circle className="tool-ring-track" cx="50" cy="50" r="42"/><circle className="tool-ring-fill" cx="50" cy="50" r="42" pathLength="100" strokeDasharray="100" strokeDashoffset={100-fraction*100}/></svg><div className="tool-ring-center">{children}</div></div>;
}
export function StageButtons({name,value,onChange,disabled}:{name:string;value:number;onChange:(n:number)=>void;disabled?:boolean}){
 const id=useId();return <div className="tool-stages" role="group" aria-label={`Estágio planejado de ${name}`}>{[0,1,2,3].map(n=><label key={n} className={value===n?(n===0?'selected none':'selected'):''}><input type="radio" name={id} value={n} checked={value===n} disabled={disabled} onChange={()=>onChange(n)} aria-label={`${name}: ${n===0?'não planejado':`estágio ${n}`}`}/><span>{n===0?'—':n}{value===n&&n>0&&<Check size={11}/>}</span></label>)}</div>;
}
export function Density({value}:{value:string}){
 const n=({principal:4,alta:3,'média':2,baixa:1}as Record<string,number>)[value]??0;
 return <span className="tool-density" aria-label={`Densidade ${value}`} title={`Densidade relativa: ${value}`}><span aria-hidden="true">{[1,2,3,4].map(i=><i key={i} className={i<=n?'filled':''}/>)}</span>{value}</span>;
}
export function PlannerSprite({url}:{url?:string|null}){
 const[failed,setFailed]=useState(false);return <span className="tool-sprite" aria-hidden="true">{url&&!failed?<img src={url} alt="" loading="lazy" onError={()=>setFailed(true)}/>:<Ghost size={27}/>}</span>;
}
export function ToolDetails({title='Como funciona',children}:{title?:string;children:ReactNode}){
 return <details className="tool-details"><summary><Info size={15}/>{title}<ChevronRight size={15}/></summary><div>{children}</div></details>;
}
