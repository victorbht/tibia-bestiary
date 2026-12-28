import {useLayoutEffect,useRef,type RefObject} from 'react';
import './dashboardRing.css';

/** SVG units keep the same safe interior at every displayed ring size. */
export function RingNumber({value,label}:{value:string;label:string}){
 const number=useRef<SVGTextElement>(null),caption=useRef<SVGTextElement>(null);
 useLayoutEffect(()=>{
  let active=true;
  const fit=()=>{
   if(!active)return;
   for(const[node,size,width]of[[number.current,22,62],[caption.current,9,54]]as const){
    if(!node)continue;
    node.removeAttribute('textLength');node.removeAttribute('lengthAdjust');node.style.fontSize=`${size}px`;
    const length=()=>Math.max(node.getComputedTextLength(),node.getBBox().width);
    for(let pass=0;pass<3&&length()>width;pass++)node.style.fontSize=`${parseFloat(node.style.fontSize)*width/length()}px`;
    // Browser minimum font sizes and glyph hinting can resist further shrinking.
    if(length()>width){node.setAttribute('textLength',String(width));node.setAttribute('lengthAdjust','spacingAndGlyphs')}
   }
  };
  fit();const observer=new ResizeObserver(fit);if(number.current?.ownerSVGElement)observer.observe(number.current.ownerSVGElement);void document.fonts?.ready.then(fit);document.fonts?.addEventListener('loadingdone',fit);
  return()=>{active=false;observer.disconnect();document.fonts?.removeEventListener('loadingdone',fit)};
 },[value,label]);
 return <svg className="dashboard-ring-number" viewBox="0 0 100 100" aria-hidden="true"><text ref={number} className="dashboard-ring-amount" x="50" y="44" textAnchor="middle" dominantBaseline="central">{value}</text><text ref={caption} className="dashboard-ring-caption" x="50" y="63" textAnchor="middle" dominantBaseline="central">{label}</text></svg>;
}

// One entrance per character and chart while this page remains open. No storage,
// counter changes or repeated animation when the Dashboard is revisited.
const seen=new Set<string>();
export function useRingEntrance(ref:RefObject<HTMLElement|null>,key:string,ready:boolean,signature:string){
 useLayoutEffect(()=>{
  const root=ref.current;if(!root||!ready||seen.has(key))return;
  const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
  if(motion.matches){seen.add(key);return}
  const animations:Animation[]=[];
  const circles=[...root.querySelectorAll<SVGCircleElement>('[data-ring-arc]')];
  const total=circles.reduce((sum,circle)=>sum+Math.max(0,Number(circle.dataset.ringArc)||0),0)||100;
  for(const circle of circles){
   const amount=Number(circle.dataset.ringArc),start=Number(circle.dataset.ringStart||0);
   if(amount<=0||!Number.isFinite(amount)||!circle.animate)continue;
   const animation=circle.animate([{strokeDasharray:'0 100'},{strokeDasharray:`${amount} ${100-amount}`}],{duration:Math.max(16,900*amount/total),delay:900*start/total,easing:'linear',fill:'backwards'});
   animation.pause();animations.push(animation);
  }
  if(!animations.length)return;
  let observer:IntersectionObserver|undefined;
  const play=()=>{if(seen.has(key))return;seen.add(key);observer?.disconnect();animations.forEach(animation=>animation.play())};
  const reduce=()=>{if(motion.matches){seen.add(key);observer?.disconnect();animations.forEach(animation=>animation.cancel())}};
  motion.addEventListener('change',reduce);
  if('IntersectionObserver'in window){observer=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting))play()},{threshold:.2});observer.observe(root)}else play();
  return()=>{observer?.disconnect();motion.removeEventListener('change',reduce);animations.forEach(animation=>animation.cancel())};
 },[ref,key,ready,signature]);
}
