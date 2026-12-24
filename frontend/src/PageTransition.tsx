import{useLayoutEffect,useRef}from'react';
import type{ReactNode}from'react';
// Animate the existing DOM instead of remounting the page: form values, filters,
// pagination and pending requests retain their state when motion runs.
export default function PageTransition({route,children}:{route:string;children:ReactNode}){
 const ref=useRef<HTMLDivElement>(null),previous=useRef(route);
 useLayoutEffect(()=>{
  if(previous.current===route)return;
  const from=previous.current;previous.current=route;
  const node=ref.current;
  const modalPages=new Set(['live-hunt','bounties','blessings','charms','letters']);
  if(!modalPages.has(route)&&!modalPages.has(from)){requestAnimationFrame(()=>{if(document.querySelector('dialog[open],[role=dialog]'))return;window.scrollTo({top:0,behavior:'instant'});document.querySelector<HTMLElement>('.workspace-title')?.focus({preventScroll:true})})}
  const media=window.matchMedia('(prefers-reduced-motion: reduce)');
  if(!node?.animate||media.matches)return;
  const animation=node.animate([{opacity:.3,transform:'translateY(6px)'},{opacity:1,transform:'translateY(0)'}],{duration:220,easing:'cubic-bezier(.2,.7,.2,1)'});
  const stop=()=>{if(media.matches)animation.cancel()};
  media.addEventListener('change',stop);
  return()=>{animation.cancel();media.removeEventListener('change',stop)};
 },[route]);
 return <div className="workspace-page" ref={ref}>{children}</div>;
}
