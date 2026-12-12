import {StaminaAlarmProvider} from './StaminaAlarm';
import ReconnectButton from './ReconnectButton';
import {createContext,useContext,useEffect,useRef,useState} from 'react';
import type {ReactNode} from 'react';
import {CheckCircle2,Download,RefreshCw,Smartphone,WifiOff} from 'lucide-react';
type InstallPrompt=Event&{prompt:()=>Promise<void>;userChoice:Promise<{outcome:'accepted'|'dismissed'}>};
type PwaState={installed:boolean;canInstall:boolean;offlineReady:boolean;failed:boolean;install:()=>Promise<void>};
const PwaContext=createContext<PwaState>({installed:false,canInstall:false,offlineReady:false,failed:false,install:async()=>{}});
export function PwaProvider({children}:{children:ReactNode}){
 const[installed,setInstalled]=useState(()=>window.matchMedia('(display-mode: standalone)').matches||!!(navigator as Navigator&{standalone?:boolean}).standalone);
 const[prompt,setPrompt]=useState<InstallPrompt|null>(null),[waiting,setWaiting]=useState<ServiceWorker|null>(null),[offlineReady,setOfflineReady]=useState(false),[failed,setFailed]=useState(false),[connected,setConnected]=useState(navigator.onLine);
 const reloadRequested=useRef(false);
 useEffect(()=>{
  const display=window.matchMedia('(display-mode: standalone)');
  const syncInstalled=()=>setInstalled(display.matches||!!(navigator as Navigator&{standalone?:boolean}).standalone);
  const onInstalled=()=>{setInstalled(true);setPrompt(null)};
  const onPrompt=(event:Event)=>{event.preventDefault();setPrompt(event as InstallPrompt)};
  const syncNetwork=()=>setConnected(navigator.onLine);
  display.addEventListener('change',syncInstalled);window.addEventListener('appinstalled',onInstalled);window.addEventListener('beforeinstallprompt',onPrompt);window.addEventListener('online',syncNetwork);window.addEventListener('offline',syncNetwork);
  return()=>{display.removeEventListener('change',syncInstalled);window.removeEventListener('appinstalled',onInstalled);window.removeEventListener('beforeinstallprompt',onPrompt);window.removeEventListener('online',syncNetwork);window.removeEventListener('offline',syncNetwork)};
 },[]);
 useEffect(()=>{
  if(!import.meta.env.PROD||!window.isSecureContext||!('serviceWorker' in navigator))return;
  let stopped=false,registration:ServiceWorkerRegistration|undefined,lastCheck=Date.now();
  const workers=new Set<ServiceWorker>();
  const onWorkerState=()=>{if(stopped||!registration)return;if(registration.active)setOfflineReady(true);if(registration.waiting&&navigator.serviceWorker.controller)setWaiting(registration.waiting)};
  const watch=()=>{const worker=registration?.installing;if(worker&&!workers.has(worker)){workers.add(worker);worker.addEventListener('statechange',onWorkerState)}};
  const start=()=>{void navigator.serviceWorker.register('/sw.js',{scope:'/',updateViaCache:'none'}).then(value=>{if(stopped)return;registration=value;onWorkerState();watch();value.addEventListener('updatefound',watch)}).catch(()=>{if(!stopped)setFailed(true)})};
  const changed=()=>{if(reloadRequested.current)window.location.reload();else onWorkerState()};
  const check=()=>{if(document.visibilityState==='visible'&&navigator.onLine&&Date.now()-lastCheck>60_000){lastCheck=Date.now();void registration?.update().catch(()=>{})}};
  navigator.serviceWorker.addEventListener('controllerchange',changed);document.addEventListener('visibilitychange',check);
  if(document.readyState==='complete')start();else window.addEventListener('load',start,{once:true});
  return()=>{stopped=true;window.removeEventListener('load',start);document.removeEventListener('visibilitychange',check);navigator.serviceWorker.removeEventListener('controllerchange',changed);registration?.removeEventListener('updatefound',watch);for(const worker of workers)worker.removeEventListener('statechange',onWorkerState)};
 },[]);
 async function install(){if(!prompt)return;const pending=prompt;setPrompt(null);try{await pending.prompt();const choice=await pending.userChoice;if(choice.outcome==='accepted')setInstalled(true)}catch{/* The browser can revoke or dismiss a prompt. */}}
 return <StaminaAlarmProvider><PwaContext.Provider value={{installed,canInstall:!!prompt,offlineReady,failed,install}}>{children}{(!connected||waiting)&&<aside className="pwa-status" aria-label="Estado do aplicativo" role="status">{waiting?<><RefreshCw size={19}/><div><strong>Uma nova versão está pronta</strong><small>Conclua seus preenchimentos antes de atualizar.</small></div><button type="button" onClick={()=>{reloadRequested.current=true;waiting.postMessage({type:'ACTIVATE_UPDATE'})}}>Atualizar e recarregar</button></>:<><WifiOff size={19}/><div><strong>Sem conexão com a internet</strong><small>{offlineReady?'Exp share e stamina continuam disponíveis.':'Reconecte-se para acessar seus dados.'}</small></div><ReconnectButton/>{offlineReady&&<a href="/offline.html">Abrir ferramentas</a>}</>}</aside>}</PwaContext.Provider></StaminaAlarmProvider>;
}
export function InstallAppCard(){
 const{installed,canInstall,offlineReady,failed,install}=useContext(PwaContext);
 return <section className="home-card preference-card pwa-install"><h4><Smartphone size={19}/> Aplicativo</h4><p className="home-support">Abra o Tibia Tracker pela tela inicial do celular ou como aplicativo no computador.</p>{installed?<p className="pwa-installed"><CheckCircle2 size={18}/> Aplicativo instalado</p>:canInstall?<button type="button" onClick={()=>void install()}><Download size={17}/> Instalar Tibia Tracker</button>:<details><summary>Como instalar neste dispositivo</summary><p>Procure “Instalar aplicativo” ou “Adicionar à tela inicial” no menu do navegador. No iPhone ou iPad, abra no Safari e use Compartilhar → Adicionar à Tela de Início. No Safari do Mac, use Arquivo → Adicionar ao Dock.</p></details>}<div className="pwa-offline-info"><WifiOff size={18}/><div><strong>Disponível sem internet</strong><p>Exp share e calculadora de stamina. Personagens, hunts e comunidade precisam de conexão.</p><a href="/offline.html">Abrir ferramentas offline</a><small>{offlineReady?'Ferramentas prontas neste dispositivo.':failed?'Não foi possível preparar as ferramentas. Reabra o tracker com conexão para tentar novamente.':'As ferramentas serão preparadas ao abrir o aplicativo com conexão.'}</small></div></div></section>;
}
