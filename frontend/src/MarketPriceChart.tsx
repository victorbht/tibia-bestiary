import{quoteTimeDetail,quoteDateTime}from'./marketTime.mjs';
import {useEffect,useId,useMemo,useState,type PointerEvent} from 'react';

type Side='buy_offer'|'sell_offer'|'reference_price';
type Quote={source?:string;timestamp_precision?:string;id:number;world:string|null;cleared:boolean;observed_at:string;buy_offer:number|null;sell_offer:number|null;reference_price:number|null};
const palette=['#4ba3d9','#d99b39','#a66fda','#49a979','#db798b','#8e9b4b'];
const labels:Record<Side,string>={buy_offer:'Compra',sell_offer:'Venda',reference_price:'Referência'};
const fmt=(v:number)=>v.toLocaleString('pt-BR');
export default function MarketPriceChart({rows}:{rows:Quote[]}){
 const tooltipId=useId();
 const [active,setActive]=useState<number|null>(null);
 const series=useMemo(()=>{
  const worlds=[...new Set(rows.map(r=>r.world??'Sem mundo'))];
  return worlds.flatMap((world,i)=>(['buy_offer','sell_offer','reference_price']as const).map(side=>({
   world,side,label:`${world} · ${labels[side]}`,color:palette[i%palette.length],
   points:rows.filter(r=>(r.world??'Sem mundo')===world&&!r.cleared&&r[side]!=null)
    .map(r=>({id:r.id,t:new Date(quoteDateTime(r)).getTime(),v:r[side]!,quote:r}))
    .filter(p=>Number.isFinite(p.t)&&Number.isFinite(p.v)).sort((a,b)=>a.t-b.t||a.id-b.id)
  })).filter(s=>s.points.length));
 },[rows]);
 const points=useMemo(()=>series.flatMap(s=>s.points.map(p=>({...p,world:s.world,side:s.side,label:s.label,color:s.color}))).sort((a,b)=>a.t-b.t||a.label.localeCompare(b.label)||a.id-b.id),[series]);
 useEffect(()=>setActive(null),[rows]);
 if(!points.length)return <p className="home-support">Sem observações no período para desenhar o gráfico.</p>;
 const minT=Math.min(...points.map(p=>p.t)),maxT=Math.max(...points.map(p=>p.t));
 const minV=Math.min(...points.map(p=>p.v)),maxV=Math.max(...points.map(p=>p.v));
 const x=(t:number)=>65+(maxT===minT?.5:(t-minT)/(maxT-minT))*610;
 const y=(v:number)=>205-(maxV===minV?.5:(v-minV)/(maxV-minV))*170;
 const selected=active==null?null:points[active]??null;
 function inspect(event:PointerEvent<SVGSVGElement>){
  const svg=event.currentTarget,matrix=svg.getScreenCTM();if(!matrix)return;
  // Screen coordinates account for the SVG's responsive size and letterboxing.
  const cursor=svg.createSVGPoint();cursor.x=event.clientX;cursor.y=event.clientY;
  let best=0,distance=Infinity;
  points.forEach((p,i)=>{const dot=svg.createSVGPoint();dot.x=x(p.t);dot.y=y(p.v);const screen=dot.matrixTransform(matrix);const d=(screen.x-cursor.x)**2+(screen.y-cursor.y)**2;if(d<distance){distance=d;best=i}});
  setActive(best);
 }
 return <figure className="market-chart market-interactive-chart">
  <div className="market-chart-stage">
   <svg viewBox="0 0 720 250" role="img" tabIndex={0} aria-label="Histórico de preços. Passe o mouse ou toque para consultar. Use as setas para navegar e Escape para fechar." aria-describedby={selected?tooltipId:undefined}
    onPointerMove={inspect} onPointerDown={inspect} onPointerLeave={e=>{if(e.pointerType==='mouse')setActive(null)}} onBlur={()=>setActive(null)}
    onFocus={()=>setActive(0)} onKeyDown={e=>{if(e.key==='Escape'){setActive(null);return}if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();setActive(i=>e.key==='Home'?0:e.key==='End'?points.length-1:Math.max(0,Math.min(points.length-1,(i??(e.key==='ArrowRight'?-1:points.length))+(e.key==='ArrowRight'?1:-1))))}}}>
    <line x1="65" y1="205" x2="675" y2="205" stroke="currentColor" opacity=".4"/>
    <text x="5" y="25" fill="currentColor" fontSize="12">{fmt(maxV)} gp</text><text x="5" y="205" fill="currentColor" fontSize="12">{fmt(minV)} gp</text>
    <text x="65" y="236" fill="currentColor" fontSize="12">{new Date(minT).toLocaleDateString('pt-BR')}</text><text x="675" y="236" textAnchor="end" fill="currentColor" fontSize="12">{new Date(maxT).toLocaleDateString('pt-BR')}</text>
    {series.map(s=><g key={s.label}><polyline fill="none" stroke={s.color} strokeWidth="2" opacity={selected&&selected.label!==s.label ? .35 : 1} strokeDasharray={s.side==='sell_offer'?'7 4':s.side==='reference_price'?'2 4':undefined} points={s.points.map(p=>`${x(p.t)},${y(p.v)}`).join(' ')}/>{s.points.map(p=><circle key={p.id} cx={x(p.t)} cy={y(p.v)} r="3.5" fill={s.color}/>)}</g>)}
    {selected&&<g pointerEvents="none"><line x1={x(selected.t)} x2={x(selected.t)} y1="35" y2="205" stroke="currentColor" opacity=".45" strokeDasharray="4 4"/><line x1="65" x2="675" y1={y(selected.v)} y2={y(selected.v)} stroke="currentColor" opacity=".25" strokeDasharray="4 4"/><circle cx={x(selected.t)} cy={y(selected.v)} r="7" fill={selected.color} stroke="var(--theme-bg-neutral-surface, white)" strokeWidth="2"/></g>}
   </svg>
   {selected&&<div id={tooltipId} role="tooltip" className="market-chart-tooltip"><span><i style={{background:selected.color}}/>{selected.world} · {labels[selected.side]}</span><strong>{fmt(selected.v)} <small>gp / unidade</small></strong><time dateTime={new Date(selected.t).toISOString()}>{quoteTimeDetail(selected.quote)}</time></div>}
  </div>
  <figcaption>{series.map(s=><span key={s.label}><i style={{background:s.color}}/>{s.label}</span>)}</figcaption>
  <small className="market-chart-hint">Passe o mouse ou toque no gráfico para consultar uma cotação.</small>
 </figure>
}
