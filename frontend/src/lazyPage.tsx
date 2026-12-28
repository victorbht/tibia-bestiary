import {useEffect,useState,type ComponentType} from 'react';
import {RefreshCw} from 'lucide-react';
import CreatureLoading from './CreatureLoading';
import RecoveryBoundary from './RecoveryBoundary';
/** Cache successful modules, share concurrent loads, and discard failed promises. */
export default function lazyPage<P extends object>(load:()=>Promise<{default:ComponentType<P>}>,label:string){
 let loaded:ComponentType<P>|undefined,pending:Promise<ComponentType<P>>|undefined;
 const request=()=>{if(loaded)return Promise.resolve(loaded);if(!pending)pending=Promise.resolve().then(load).then(module=>{loaded=module.default;return loaded}).catch(error=>{pending=undefined;throw error});return pending};
 return function DeferredPage(props:P){
  const[attempt,setAttempt]=useState(0),[state,setState]=useState<{component?:ComponentType<P>;failed?:boolean}>(()=>({component:loaded}));
  useEffect(()=>{if(loaded){setState({component:loaded});return}let active=true;setState({});void request().then(component=>{if(active)setState({component})}).catch(()=>{if(active)setState({failed:true})});return()=>{active=false}},[attempt]);
  if(state.failed)return <section className="recovery-boundary" role="alert"><div><h3>Não foi possível carregar esta área</h3><p>{label} Você pode tentar novamente ou continuar usando os outros menus.</p><button type="button" onClick={()=>setAttempt(v=>v+1)}><RefreshCw size={16}/>Tentar carregar novamente</button><button type="button" className="secondary" onClick={()=>window.location.reload()}>Recarregar página</button></div></section>;
  const Page=state.component;
  return Page?<RecoveryBoundary resetKey={String(attempt)}><Page {...props}/></RecoveryBoundary>:<CreatureLoading label={label} compact/>;
 };
}
