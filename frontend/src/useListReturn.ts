import {useLayoutEffect,useRef} from 'react';
import {usePageState} from './pageState';
type ReturnPoint={id:string;y:number;top:number};
/** Keep the last inspected row in view without writing account data to a URL or disk. */
export default function useListReturn(name:string,active:boolean,ready:boolean){
 const[point,setPoint]=usePageState<ReturnPoint|null>(name+':return',null);
 const pending=useRef(false),previous=useRef(name);
 if(previous.current!==name){previous.current=name;pending.current=false}
 useLayoutEffect(()=>{
  if(!active){pending.current=true;return}
  if(!ready||!pending.current||!point)return;
  pending.current=false;
  let applied=false;
  const frame=requestAnimationFrame(()=>{applied=true;
   const row=document.getElementById(point.id);
   window.scrollTo({top:row?window.scrollY+row.getBoundingClientRect().top-point.top:point.y,behavior:'instant'});
   (row??document.querySelector<HTMLElement>('.workspace-title'))?.focus({preventScroll:true});
  });
  return()=>{cancelAnimationFrame(frame);if(!applied)pending.current=true};
 },[name,active,ready,point]);
 return (id:string)=>{const row=document.getElementById(id);setPoint({id,y:window.scrollY,top:row?.getBoundingClientRect().top??0})};
}
