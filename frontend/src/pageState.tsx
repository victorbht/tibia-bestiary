import {createContext,useContext,useRef,useState,type ReactNode,type Dispatch,type SetStateAction} from 'react';
type Store={scope:string;values:Map<string,unknown>};
const Context=createContext<Store|null>(null);
/** In-memory, per app session and character. No form text or tokens are persisted. */
export function PageStateProvider({scope,children}:{scope:string;children:ReactNode}){const values=useRef(new Map<string,unknown>());return <Context.Provider value={{scope,values:values.current}}>{children}</Context.Provider>}
export function usePageState<T>(name:string,initial:T):[T,Dispatch<SetStateAction<T>>]{
 const context=useContext(Context),key=`${context?.scope??'local'}:${name}`;
 const read=()=>context?.values.has(key)?context.values.get(key) as T:initial;
 const[record,setRecord]=useState(()=>({key,value:read()}));
 const value=record.key===key?record.value:read();
 const set:Dispatch<SetStateAction<T>>=update=>setRecord(previous=>{const before=previous.key===key?previous.value:read();const next=typeof update==='function'?(update as (v:T)=>T)(before):update;context?.values.set(key,next);return{key,value:next}});
 return[value,set];
}
