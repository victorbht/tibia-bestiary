import {useEffect,useRef} from 'react';
import {parseWorkspaceRoute,setWorkspaceRoute,type WorkspaceRoute} from './workspaceRoutes.mjs';
/** Bridges existing pages with browser history without selecting another character. */
export default function useWorkspaceHistory({page,ready,onNavigate}:{page:string;ready:boolean;onNavigate:(route:WorkspaceRoute)=>string|void}){
 const navigate=useRef(onNavigate);navigate.current=onNavigate;const currentPage=useRef(page);currentPage.current=page;
 const initialized=useRef(false),pending=useRef<string|null>(null),lastHash=useRef(''),scroll=useRef(0);
 useEffect(()=>{
  if(!ready)return;
  const old=window.history.scrollRestoration;window.history.scrollRestoration='manual';
  let restoreTimer=0;
  const apply=()=>{const hash=window.location.hash;if(hash===lastHash.current&&initialized.current)return;lastHash.current=hash;
   const route=parseWorkspaceRoute(hash)??{page:'dashboard'};const resolved=navigate.current(route);const target=resolved||route.page;pending.current=target===currentPage.current?null:target;if(resolved&&resolved!==route.page){setWorkspaceRoute({page:resolved},{replace:true});lastHash.current=window.location.hash;}
   const y=Number(window.history.state?.trackerScroll)||0;let attempts=0;
   const restore=()=>{window.scrollTo({top:y,behavior:'instant'});if(++attempts<12&&document.documentElement.scrollHeight<y+innerHeight)restoreTimer=window.setTimeout(restore,100)};
   restoreTimer=window.setTimeout(restore,0);
  };
  apply();initialized.current=true;
  const written=()=>{lastHash.current=window.location.hash;scroll.current=0;window.scrollTo({top:0,behavior:'instant'})};
  const save=()=>{scroll.current=window.scrollY;window.history.replaceState({...window.history.state,trackerScroll:scroll.current},'')};
  window.addEventListener('popstate',apply);window.addEventListener('hashchange',apply);window.addEventListener('tracker:route-written',written);window.addEventListener('scroll',save,{passive:true});
  return()=>{window.clearTimeout(restoreTimer);window.history.scrollRestoration=old;window.removeEventListener('popstate',apply);window.removeEventListener('hashchange',apply);window.removeEventListener('tracker:route-written',written);window.removeEventListener('scroll',save)};
 },[ready]);
 useEffect(()=>{
  if(!ready||!initialized.current)return;
  if(pending.current){if(page!==pending.current)return;pending.current=null;}
  const route=parseWorkspaceRoute(window.location.hash);
  if(route?.page===page)return;
  setWorkspaceRoute({page});lastHash.current=window.location.hash;
 },[page,ready]);
}
