import {useEffect,useState} from 'react';
export type RashidReference={day:string;city:string;location:string;game_date:string;next_city:string;next_reset_at:string;requirement:string;source_url:string};
type Load=()=>Promise<RashidReference>;
// The itinerary is shared public game information; this cache contains no account data.
const cache=new WeakMap<Load,RashidReference>();
export default function useDailyRashid(load:Load){
 const[data,setData]=useState<RashidReference|null>(()=>cache.get(load)??null),[error,setError]=useState(false),[revision,setRevision]=useState(0),[now,setNow]=useState(Date.now());
 useEffect(()=>{
  let active=true,sequence=0,boundaryTimer=0;
  const schedule=(value:RashidReference)=>{window.clearTimeout(boundaryTimer);const wait=new Date(value.next_reset_at).getTime()-Date.now();if(Number.isFinite(wait)&&wait>0)boundaryTimer=window.setTimeout(refresh,Math.min(wait+50,2147483647))};
  const refresh=()=>{setNow(Date.now());const request=++sequence;void load().then(value=>{if(!active||request!==sequence)return;cache.set(load,value);setData(value);setError(false);setNow(Date.now());schedule(value)}).catch(()=>{if(active&&request===sequence){setError(true);setNow(Date.now())}})};
  const previous=cache.get(load);if(previous)schedule(previous);
  refresh();const timer=window.setInterval(refresh,60000);
  const visible=()=>{if(!document.hidden)refresh()};
  window.addEventListener('focus',refresh);document.addEventListener('visibilitychange',visible);
  return()=>{active=false;clearInterval(timer);clearTimeout(boundaryTimer);window.removeEventListener('focus',refresh);document.removeEventListener('visibilitychange',visible)};
 },[load,revision]);
 return{data,error,current:!!data&&new Date(data.next_reset_at).getTime()>now,refresh:()=>setRevision(value=>value+1)};
}
