import {useEffect,useRef} from 'react';
import {parseWorkspaceRoute,setWorkspaceRoute,type WorkspaceRoute} from './workspaceRoutes.mjs';
/** Bridges existing pages with browser history without selecting another character. */
export default function useWorkspaceHistory({page,ready,onNavigate}:{page:string;ready:boolean;onNavigate:(route:WorkspaceRoute)=>string|void}){
 const navigate=useRef(onNavigate);navigate.current=onNavigate;const currentPage=useRef(page);currentPage.current=page;
 const initialized=useRef(false),pending=useRef<string|null>(null),lastHash=useRef(''),scroll=useRef(0);
 useEffect(()=>{
  if(!ready)return;
  const old=window.history.scrollRestoration;window.history.scrollRestoration='manual';
  let restoreTimer=0,restoring=false;
  const stopRestore=()=>{window.clearTimeout(restoreTimer);restoring=false};
  const apply=()=>{const hash=window.location.hash;if(hash===lastHash.current&&initialized.current)return;lastHash.current=hash;
   stopRestore();restoring=true;
   const route=parseWorkspaceRoute(hash)??{page:'dashboard'};const resolved=navigate.current(route);const target=resolved||route.page;pending.current=target===currentPage.current?null:target;if(resolved&&resolved!==route.page){setWorkspaceRoute({page:resolved},{replace:true});lastHash.current=window.location.hash;}
   const y=Number(window.history.state?.trackerScroll)||0;let attempts=0;
   // The previous page can be taller than the destination's loading state.
   // Keep the intended position while its asynchronous cards settle, and yield
   // immediately to user input instead of fighting a deliberate scroll.
   const restore=()=>{if(!restoring)return;if(currentPage.current===target)window.scrollTo({top:y,behavior:'instant'});if(++attempts<30)restoreTimer=window.setTimeout(restore,100);else stopRestore()};
   restoreTimer=window.setTimeout(restore,0);
  };
  apply();initialized.current=true;
  const written=()=>{stopRestore();lastHash.current=window.location.hash;scroll.current=0;window.scrollTo({top:0,behavior:'instant'})};
  const save=()=>{if(restoring)return;scroll.current=window.scrollY;window.history.replaceState({...window.history.state,trackerScroll:scroll.current},'')};
  window.addEventListener('popstate',apply);window.addEventListener('hashchange',apply);window.addEventListener('tracker:route-written',written);window.addEventListener('scroll',save,{passive:true});
  window.addEventListener('wheel',stopRestore,{passive:true});window.addEventListener('touchstart',stopRestore,{passive:true});window.addEventListener('pointerdown',stopRestore,{passive:true});window.addEventListener('keydown',stopRestore);
  return()=>{stopRestore();window.history.scrollRestoration=old;window.removeEventListener('popstate',apply);window.removeEventListener('hashchange',apply);window.removeEventListener('tracker:route-written',written);window.removeEventListener('scroll',save);window.removeEventListener('wheel',stopRestore);window.removeEventListener('touchstart',stopRestore);window.removeEventListener('pointerdown',stopRestore);window.removeEventListener('keydown',stopRestore)};
 },[ready]);
 useEffect(()=>{
  if(!ready||!initialized.current)return;
  if(pending.current){if(page!==pending.current)return;pending.current=null;}
  const route=parseWorkspaceRoute(window.location.hash);
  if(route?.page===page)return;
  setWorkspaceRoute({page});lastHash.current=window.location.hash;
 },[page,ready]);
}
