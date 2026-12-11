import {useEffect,useState} from 'react';
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
type Worlds={names:string[]};
const cache=new WeakMap<Request,Promise<Worlds>>();
function load(request:Request){let p=cache.get(request);if(!p){p=request<Worlds>('/worlds');cache.set(request,p);p.catch(()=>cache.delete(request))}return p}
export default function WorldSelect({request,value,defaultValue='',onChange,name,required=false,emptyLabel='Selecione um mundo',extra=[],allowLegacy=true}:{request:Request;value?:string;defaultValue?:string;onChange?:(value:string)=>void;name?:string;required?:boolean;emptyLabel?:string;extra?:string[];allowLegacy?:boolean}){
 const[names,setNames]=useState<string[]>([]),[local,setLocal]=useState(defaultValue),[failed,setFailed]=useState(false);
 useEffect(()=>setLocal(defaultValue),[defaultValue]);
 useEffect(()=>{let active=true;load(request).then(v=>{if(active)setNames(v.names)}).catch(()=>{if(active)setFailed(true)});return()=>{active=false}},[request]);
 const selected=value??local;
 const canonical=names.find(n=>n.toLowerCase()===selected.toLowerCase())??(allowLegacy?selected:'');
 const legacy=[...new Set([selected,...extra].filter(Boolean))].filter(n=>!names.some(w=>w.toLowerCase()===n.toLowerCase()));
 return <select name={name} required={required} value={canonical} onChange={e=>{setLocal(e.target.value);onChange?.(e.target.value)}}><option value="">{!names.length&&!failed?'Carregando mundos…':emptyLabel}</option>{names.map(n=><option key={n} value={n}>{n}</option>)}{allowLegacy&&!!legacy.length&&<optgroup label="Registros anteriores">{legacy.map(n=><option key={n} value={n}>{n} (cadastrado anteriormente)</option>)}</optgroup>}</select>
}
