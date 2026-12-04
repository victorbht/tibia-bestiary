export type ThemeOrigin={x:number;y:number};
// skipTransition still runs its update callback. Superseded callbacks must therefore
// be guarded, otherwise a quick second choice could restore an older theme.
export function createThemeTransition(doc:Document=document,win:Window=window){
 type Job={cancelled:boolean;applied:boolean;apply:()=>void;view?:ViewTransition;animation?:Animation;removeMotionListener?:()=>void};
 let active:Job|null=null;
 const root=doc.documentElement;
 function clean(job:Job){job.removeMotionListener?.();if(active===job){active=null;root.classList.remove('theme-switching')}}
 function apply(job:Job){if(!job.cancelled&&!job.applied){job.applied=true;job.apply()}}
 function cancel(){if(!active)return;const job=active;job.cancelled=true;try{job.view?.skipTransition();job.animation?.cancel()}catch{/* Already finished. */}clean(job)}
 function change(update:()=>void,origin?:ThemeOrigin){
  const interrupted=!!active;
  cancel();
  const reduced=win.matchMedia('(prefers-reduced-motion: reduce)');
  if(interrupted||reduced.matches||!doc.startViewTransition||!root.animate||doc.visibilityState==='hidden'){update();return}
  const job:Job={cancelled:false,applied:false,apply:update};active=job;
  const x=Math.max(0,Math.min(win.innerWidth,origin?.x??win.innerWidth/2));
  const y=Math.max(0,Math.min(win.innerHeight,origin?.y??win.innerHeight/2));
  const radius=Math.ceil(Math.hypot(Math.max(x,win.innerWidth-x),Math.max(y,win.innerHeight-y)));
  root.classList.add('theme-switching');
  try{
   job.view=doc.startViewTransition(()=>apply(job));
   const stopOnReducedMotion=()=>{if(reduced.matches){apply(job);cancel()}};
   reduced.addEventListener('change',stopOnReducedMotion);
   job.removeMotionListener=()=>reduced.removeEventListener('change',stopOnReducedMotion);
   void job.view.ready.then(()=>{
    if(active!==job||job.cancelled)return;
    try{job.animation=root.animate({clipPath:[`circle(0px at ${x}px ${y}px)`,`circle(${radius}px at ${x}px ${y}px)`]},{duration:420,easing:'cubic-bezier(.2,.7,.2,1)',pseudoElement:'::view-transition-new(root)'})}
    catch{job.view?.skipTransition();clean(job)}
   },()=>{apply(job);clean(job)});
   void job.view.finished.then(()=>{apply(job);clean(job)},()=>{apply(job);clean(job)});
  }catch{apply(job);clean(job)}
 }
 return {change,cancel};
}
