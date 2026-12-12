import {serverReachable} from './reconnect.mjs';
import {useState} from 'react';
import {RefreshCw} from 'lucide-react';
export default function ReconnectButton(){
 const[busy,setBusy]=useState(false),[error,setError]=useState('');
 async function reload(){
  setBusy(true);setError('');const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),15000);
  try{if(!await serverReachable(controller.signal))throw new Error();if(window.location.pathname==='/offline.html')window.location.assign('/');else window.location.reload()}
  catch{setError('O servidor ainda não respondeu. Tente novamente; suas ferramentas locais continuam disponíveis.');setBusy(false)}finally{clearTimeout(timer)}
 }
 return <span className="reconnect-control"><button type="button" disabled={busy} onClick={()=>void reload()}><RefreshCw size={16} className={busy?'reconnect-spinning':''}/>{busy?'Conectando…':'Recarregar sistema'}</button>{error&&<small role="status">{error}</small>}</span>
}
