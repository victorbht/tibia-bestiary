import{useEffect,useRef,useState}from'react';
import{Activity,Check,Clock,Coins,Flag,Maximize2,Monitor,Pause,Play,ScanLine,Settings,Swords,Target,TrendingUp,X}from'lucide-react';
import{createLocalReader}from'./liveHuntOCR';
import{demoSession,emptySession,experienceProgress,layouts,mergeSession,observedProgress,parseCharacterOCR,parseHuntOCR,reviewText,xpAtLevel,type Baseline,type Session,type XP}from'./liveHuntModel.mjs';
import './liveHuntMonitor.css';
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
type Character={id:number;name:string;level?:number;owner_id?:string|null};
type Rect={x:number;y:number;w:number;h:number};
type Phase='idle'|'setup'|'loading'|'live'|'paused'|'ended'|'demo';
type Reader=Awaited<ReturnType<typeof createLocalReader>>;
const n=(v:number)=>v.toLocaleString('pt-BR');
const compact=(v:number|undefined)=>v===undefined?'—':Math.abs(v)>=1000000?`${(v/1000000).toLocaleString('pt-BR',{maximumFractionDigits:1})} M`:Math.abs(v)>=1000?`${(v/1000).toLocaleString('pt-BR',{maximumFractionDigits:1})} k`:n(v);
const clock=(v:number|undefined)=>v===undefined?'—':`${String(Math.floor(v/3600)).padStart(2,'0')}:${String(Math.floor(v%3600/60)).padStart(2,'0')}:${String(Math.floor(v%60)).padStart(2,'0')}`;
const demoBase:Baseline[]=[{name:'Wereboar',kills:225,kills_required:500},{name:'Werebear',kills:210,kills_required:500},{name:'Werebadger',kills:130,kills_required:500},{name:'Werefox',kills:75,kills_required:500}];

function MonsterSprite({src}:{src?:string|null}){
 const[failed,setFailed]=useState(false);
 useEffect(()=>setFailed(false),[src]);
 return src&&!failed?<img src={src} alt="" loading="lazy" onError={()=>setFailed(true)}/>:<Swords size={38}/>;
}

export default function LiveHuntMonitor({character,baseline,request,online,onReview,onClose}:{character:Character;baseline:Baseline[];request:Request;online:boolean;onReview:(text:string)=>void;onClose:()=>void}){
 const[pref,setPref]=useState('compact'),[phase,setPhase]=useState<Phase>('idle'),[data,setData]=useState<Session>(emptySession),[xp,setXp]=useState<XP|null>(null),[xpAt,setXpAt]=useState<number|null>(null),[message,setMessage]=useState(''),[error,setError]=useState(''),[prefError,setPrefError]=useState(''),[profileError,setProfileError]=useState('');
 const[rois,setRois]=useState<{hunt?:Rect;profile?:Rect}>({}),[area,setArea]=useState<'hunt'|'profile'>('hunt'),[withXP,setWithXP]=useState(true),[review,setReview]=useState(false),[start,setStart]=useState(''),[end,setEnd]=useState(''),[ack,setAck]=useState(false),[goal,setGoal]=useState<number|null>(null),[daily,setDaily]=useState<number|null>(null),[now,setNow]=useState(Date.now());
 const video=useRef<HTMLVideoElement>(null),preview=useRef<HTMLCanvasElement>(null),shot=useRef<HTMLCanvasElement|null>(null),stream=useRef<MediaStream|null>(null),worker=useRef<Reader|null>(null),timer=useRef<number|undefined>(undefined),gen=useRef(0),alive=useRef(true),phaseRef=useRef<Phase>('idle'),state=useRef(data),base=useRef(baseline),kind=useRef<'none'|'capture'|'demo'>('none'),drag=useRef<{x:number;y:number}|null>(null),dirty=useRef(false),saves=useRef(Promise.resolve());
 const storage=`tracker:live-monitor-layout:${character.owner_id??'local'}`;
 function changePhase(next:Phase){phaseRef.current=next;setPhase(next)}
 function stopResources(){gen.current++;clearTimeout(timer.current);stream.current?.getTracks().forEach(t=>{t.onended=null;t.stop()});stream.current=null;if(video.current)video.current.srcObject=null;const old=worker.current;worker.current=null;if(old)void old.terminate().catch(()=>{});}
 useEffect(()=>{alive.current=true;const tick=window.setInterval(()=>setNow(Date.now()),1000);return()=>{alive.current=false;clearInterval(tick);stopResources()}},[]);
 useEffect(()=>{let active=true;dirty.current=false;try{const value=localStorage.getItem(storage);if(value&&layouts.includes(value))setPref(value)}catch{}
  if(online)request<{layout:string}>('/online/live-monitor/preferences').then(v=>{if(active&&!dirty.current&&layouts.includes(v.layout))setPref(v.layout)}).catch(()=>{if(active)setPrefError('Preferência disponível somente neste navegador por enquanto.')});
  const day=new Date();const date=`${day.getFullYear()}-${String(day.getMonth()+1).padStart(2,'0')}-${String(day.getDate()).padStart(2,'0')}`;
  request<{daily_valid_kills:number}>(`/characters/${character.id}/goals`).then(v=>{if(active)setGoal(v.daily_valid_kills)}).catch(()=>{});
  request<{significant_kills:number}>(`/characters/${character.id}/hunt-analyser/daily-kills?day=${date}&tz=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)}`).then(v=>{if(active)setDaily(v.significant_kills)}).catch(()=>{});
  return()=>{active=false};
 },[character.id,online,request,storage]);
 function layout(value:string){setPref(value);dirty.current=true;try{localStorage.setItem(storage,value)}catch{};if(online)saves.current=saves.current.catch(()=>{}).then(async()=>{if(!alive.current)return;try{await request('/online/live-monitor/preferences',{method:'PATCH',body:JSON.stringify({layout:value})});if(alive.current)setPrefError('')}catch{if(alive.current)setPrefError('Layout salvo neste navegador. Falha ao sincronizar a preferência.')}})}
 function reset(){state.current=emptySession();setData(state.current);base.current=baseline.map(r=>({...r}));setError('');setReview(false);setStart('');setEnd('');setAck(false)}
 async function share(){
  stopResources();reset();kind.current='capture';setXp(null);setXpAt(null);setProfileError('');setRois({});setError('');changePhase('loading');const id=gen.current;
  try{
   if(!navigator.mediaDevices?.getDisplayMedia)throw Error('Captura de tela indisponível. Use Chrome ou Edge no computador.');
   const media=await navigator.mediaDevices.getDisplayMedia({video:{frameRate:5},audio:false});
   if(!alive.current||id!==gen.current){media.getTracks().forEach(t=>t.stop());return}
   stream.current=media;const v=video.current!;v.srcObject=media;await v.play();
   if(!v.videoWidth){await new Promise<void>((resolve,reject)=>{const t=setTimeout(()=>reject(Error('A captura não forneceu uma imagem.')),8000);v.addEventListener('loadeddata',()=>{clearTimeout(t);resolve()},{once:true})})}
   if(!alive.current||id!==gen.current)return;
   const canvas=document.createElement('canvas');canvas.width=v.videoWidth;canvas.height=v.videoHeight;canvas.getContext('2d')!.drawImage(v,0,0);shot.current=canvas;
   media.getVideoTracks()[0].onended=()=>{if(stream.current===media&&alive.current){stopResources();changePhase('ended');setMessage('Compartilhamento encerrado pelo navegador.')}};
   changePhase('setup');
  }catch(e){if(alive.current&&id===gen.current){stopResources();changePhase('idle');setError(e instanceof Error?e.message:'Não foi possível iniciar a captura.')}}
 }
 useEffect(()=>{
  const canvas=preview.current,source=shot.current;if(!canvas||!source||phase!=='setup')return;
  canvas.width=source.width;canvas.height=source.height;const ctx=canvas.getContext('2d')!;ctx.drawImage(source,0,0);
  for(const [name,r]of Object.entries(rois)){if(!r)continue;ctx.strokeStyle=name==='hunt'?'#32d98c':'#59a8ff';ctx.lineWidth=Math.max(2,source.width/500);ctx.strokeRect(r.x*source.width,r.y*source.height,r.w*source.width,r.h*source.height)}
 },[rois,phase]);
 function point(event:React.PointerEvent<HTMLCanvasElement>){const r=event.currentTarget.getBoundingClientRect();return {x:Math.max(0,Math.min(1,(event.clientX-r.left)/r.width)),y:Math.max(0,Math.min(1,(event.clientY-r.top)/r.height))}}
 function select(event:React.PointerEvent<HTMLCanvasElement>){if(!drag.current)return;const a=drag.current,b=point(event);setRois(old=>({...old,[area]:{x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),w:Math.abs(a.x-b.x),h:Math.abs(a.y-b.y)}}))}
 function crop(source:HTMLCanvasElement,r:Rect){const c=document.createElement('canvas');const scale=2;c.width=Math.max(1,Math.round(r.w*source.width*scale));c.height=Math.max(1,Math.round(r.h*source.height*scale));if(c.width*c.height>10000000)throw Error('Área muito grande. Selecione apenas o painel.');const ctx=c.getContext('2d')!;ctx.filter='grayscale(1) invert(1) contrast(1.4)';ctx.drawImage(source,r.x*source.width,r.y*source.height,r.w*source.width,r.h*source.height,0,0,c.width,c.height);return c.toDataURL('image/png')}
 async function startReading(){
  if(!rois.hunt||rois.hunt.w<.01||rois.hunt.h<.01||withXP&&(!rois.profile||rois.profile.w<.01||rois.profile.h<.01)){setError('Selecione as áreas do analyser e da experiência total.');return}
  if(!state.current.frames)base.current=baseline.map(row=>({...row}));
  setError('');changePhase('loading');setMessage('Preparando leitor local…');const id=gen.current;
  try{
   const local=worker.current??await createLocalReader(msg=>{if(alive.current&&id===gen.current)setMessage(msg)});
   if(!alive.current||id!==gen.current){void local.terminate();return}worker.current=local;changePhase('live');void loop(id,rois.hunt,withXP?rois.profile:undefined);
  }catch(e){if(alive.current&&id===gen.current){setError(e instanceof Error?e.message:'Falha no leitor local.');changePhase('setup')}}
 }
 async function loop(id:number,hunt:Rect,profile?:Rect){
  if(!alive.current||id!==gen.current||phaseRef.current!=='live')return;
  try{
   const v=video.current,local=worker.current;if(!v||!local||!v.videoWidth)throw Error('A captura está sem imagem.');
   if(shot.current&&(v.videoWidth!==shot.current.width||v.videoHeight!==shot.current.height)){changePhase('paused');setError('A janela mudou de tamanho. Ajuste as áreas antes de retomar.');return}
   const frame=document.createElement('canvas');frame.width=v.videoWidth;frame.height=v.videoHeight;frame.getContext('2d')!.drawImage(v,0,0);
   const h=await local.recognize(crop(frame,hunt));const p=profile?await local.recognize(crop(frame,profile)):null;
   if(!alive.current||id!==gen.current||phaseRef.current!=='live')return;
   const merged=mergeSession(state.current,parseHuntOCR(h.data.text,h.data.confidence));
   if(merged.ok){state.current=merged.session;setData(merged.session);setError('');setMessage('Leitura local ativa')}else{setError(merged.error??'Leitura inválida.');if(merged.reset){changePhase('paused');return}}
   if(p){const progress=parseCharacterOCR(p.data.text,p.data.confidence);if(progress){setXp(progress);setXpAt(Date.now());setProfileError('')}else setProfileError('Experience total não reconhecida nesta leitura. Confira a área selecionada.')}
  }catch(e){if(alive.current&&id===gen.current)setError(e instanceof Error?e.message:'Não foi possível ler esta captura.')}
  if(alive.current&&id===gen.current&&phaseRef.current==='live')timer.current=window.setTimeout(()=>void loop(id,hunt,profile),5000);
 }
 function pause(){gen.current++;clearTimeout(timer.current);changePhase('paused');setMessage('OCR pausado; compartilhamento ainda ativo.')}
 function adjust(){pause();const v=video.current;if(v?.videoWidth){const c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d')!.drawImage(v,0,0);shot.current=c;changePhase('setup')}}
 function demo(){stopResources();reset();kind.current='demo';changePhase('demo');setXp(experienceProgress(xpAtLevel(91)+Math.round((xpAtLevel(92)-xpAtLevel(91))*.6)));setXpAt(Date.now());let count=0;const step=()=>{if(phaseRef.current!=='demo'||!alive.current)return;const next=demoSession(count++);state.current=next;setData(next);timer.current=window.setTimeout(step,5000)};step()}
 function finish(){stopResources();changePhase('ended');if(kind.current==='capture'&&state.current.frames)setReview(true);else setMessage(kind.current==='demo'?'Demonstração encerrada.':'Captura encerrada sem leituras válidas.')}
 function sendReview(){try{if(!ack)throw Error('Confira a lista parcial e os horários antes de continuar.');const text=reviewText(state.current,start,end);onReview(text)}catch(e){setError(e instanceof Error?e.message:'Confira os dados.')}}
 const observed=observedProgress(data,kind.current==='demo'?demoBase.map(r=>({...r,image_url:baseline.find(b=>b.name.toLowerCase()===r.name.toLowerCase())?.image_url})):base.current),values=data.values;
 const demoMode=kind.current==='demo',target=demoMode?600:goal,total=(demoMode?0:daily??0)+observed.valid,goalReady=demoMode||goal!==null&&daily!==null,percent=target&&goalReady?Math.min(100,total/target*100):0;
 const raw=values.raw_xp_hour??(values.raw_xp_gain!==undefined&&values.duration?Math.round(values.raw_xp_gain*3600/values.duration):undefined);
 const xpStale=!xpAt||now-xpAt>20000,stale=!data.lastRead||now-data.lastRead>20000;
 const metricTiles=[{label:'XP raw/h',value:compact(raw),Icon:TrendingUp},{label:'Profit',value:compact(values.balance),Icon:Coins},{label:'Válidas · est.',value:n(observed.valid),Icon:Swords},{label:'Sessão',value:clock(values.duration),Icon:Clock}];
 const metrics=<div className="live-metrics">{metricTiles.map(({label,value,Icon})=><div className="live-key" key={label}><Icon size={27}/><strong>{value}</strong><span>{label}</span></div>)}</div>;
 const mobs=<div className="live-monsters">{observed.rows.length?observed.rows.map(mob=><div className="live-mob" key={mob.name}>{<MonsterSprite src={mob.image_url}/>}<strong>{mob.name}</strong><span className="live-progress"><i style={{width:`${mob.percent??0}%`}}/></span><small>{mob.known?`${n(mob.valid)} válidas novas · est.`:'Sem Bestiary associado'}</small></div>):<div className="live-empty"><Swords size={42}/><span>Aguardando criaturas visíveis</span></div>}</div>;
 const ring=<div className="live-ring" role="img" aria-label={`Meta diária: ${percent.toFixed(1)}%`} style={{background:`conic-gradient(var(--live-accent) ${percent}%, var(--live-track) 0)`}}><div><Target size={22}/><strong>{goalReady&&target?`${Math.round(percent)}%`:'—'}</strong><small>{!goalReady?'Meta indisponível':target?`${n(total)} / ${n(target)}`:'Sem meta diária'}</small></div></div>;
 return <div className={`live-monitor live-${pref}`}>
 <header className="live-header"><div><Activity size={22}/><strong>{character.name}</strong><span className="online-badge">Experimental</span>{demoMode&&<b className="live-demo-label">Dados fictícios</b>}</div><div><span className={`live-status ${phase==='live'&&!stale&&!error?'active':''}`} aria-label={phase==='live'&&!stale?'Captura ativa':'Captura sem leitura atual'}/><label className="sr-only" htmlFor="live-layout">Layout</label><select id="live-layout" value={pref} onChange={e=>layout(e.target.value)}><option value="compact">Faixa compacta</option><option value="bestiary">Bestiary em foco</option><option value="radial">Painel radial</option></select><button className="secondary" title="Abra antes de iniciar a captura" disabled={phase!=='idle'} onClick={()=>window.open(`/?monitor=1&monitor_character=${character.id}`,'_blank','popup,width=1280,height=900,noopener,noreferrer')}><Monitor size={17}/> Tela auxiliar</button><button className="secondary" aria-label="Tela cheia" onClick={()=>void document.documentElement.requestFullscreen?.().catch(()=>{})}><Maximize2 size={17}/></button></div></header>
 <div className={`live-xp ${xpStale&&!demoMode?'stale':''}`}><div><strong>{xp?`Lv ${xp.level}`:'XP do personagem'}</strong><span>{xp?`${xp.percent.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2})}%`:'Selecione a área Experience'}{xp&&xpStale&&!demoMode?' · desatualizado':''}</span><small>{xp?`${n(xp.remaining)} XP para Lv ${xp.level+1}`:''}</small></div><progress aria-label="Progresso de experiência do personagem" max={100} value={xp?.percent??0}/></div>
 {profileError&&<p className="home-support" role="status">{profileError}</p>}
 {prefError&&<p className="home-support" role="status">{prefError}</p>}{error&&<p className="form-error" role="alert">{error}</p>}
 {phase==='idle'&&<div className="live-welcome"><ScanLine size={42}/><h3>Monitor ao vivo</h3><p>Compartilhe a janela do Tibia e marque duas áreas: Hunt Analyser e a XP total do personagem. A leitura ocorre neste dispositivo.</p><div><button onClick={()=>void share()}><Monitor size={18}/> Selecionar janela</button><button className="secondary" onClick={demo}>Ver demonstração</button></div></div>}
 {phase==='loading'&&<p className="live-reading" role="status">{message||'Aguardando autorização da captura…'}</p>}
 {phase==='setup'&&<section className="live-setup"><div><button aria-pressed={area==='hunt'} onClick={()=>setArea('hunt')}>1 · Hunt Analyser {rois.hunt&&<Check size={15}/>}</button><button aria-pressed={area==='profile'} onClick={()=>setArea('profile')}>2 · Experience total {rois.profile&&<Check size={15}/>}</button><label><input type="checkbox" checked={withXP} onChange={e=>{setWithXP(e.target.checked);if(!e.target.checked){setXp(null);setXpAt(null)}}}/> Ler XP total</label></div><p>Arraste um retângulo em cada área. No segundo bloco inclua “Experience” e o número completo; “Level” é opcional. Não selecione a barra de XP sem o valor numérico.</p><canvas ref={preview} aria-label="Marcar áreas na captura" onPointerDown={e=>{drag.current=point(e);e.currentTarget.setPointerCapture(e.pointerId)}} onPointerMove={select} onPointerUp={e=>{select(e);drag.current=null}} onPointerCancel={()=>{drag.current=null}}/><button onClick={()=>void startReading()}><Play size={17}/> Iniciar leitura</button></section>}
 <div className="live-deck">{pref==='bestiary'?<>{mobs}{metrics}</>:pref==='radial'?<>{metrics}<div className="live-radial-goal">{ring}</div>{mobs}</>:<>{metrics}{mobs}</>}</div>
 <footer className="live-footer">{pref!=='radial'&&ring}<div className="live-finance"><span><Coins size={20}/><strong>{compact(values.loot)}</strong><small>Loot</small></span><span><Coins size={20}/><strong>{compact(values.supplies)}</strong><small>Supplies</small></span></div><div className="live-actions">{phase==='live'?<button className="secondary" onClick={pause}><Pause size={24}/> Pausar</button>:phase==='paused'?<button onClick={()=>void startReading()}><Play size={24}/> Retomar</button>:null}{stream.current&&phase!=='loading'&&<button className="secondary" onClick={adjust}><Settings size={22}/> Áreas</button>}{(phase==='live'||phase==='paused'||phase==='demo')&&<button onClick={finish}><Flag size={24}/> Encerrar</button>}{phase==='ended'&&!review&&<button className="secondary" onClick={()=>void share()}>Nova captura</button>}</div></footer>
 <details className="live-help"><summary>{demoMode?'Demonstração — dados fictícios':phase==='live'?`${stale?'Sem leitura recente':'Leitura local'} · contagens parciais`:message||'Como funciona esta versão'}</summary><p>As imagens e o OCR ficam neste dispositivo. O navegador pode capturar a janela inteira, mas somente os retângulos selecionados são enviados ao leitor local. Nada é publicado ou aplicado ao progresso durante a captura. Pausar interrompe o OCR; Encerrar ou fechar a tela também encerra o compartilhamento.</p><p>As criaturas fora da rolagem não são atualizadas. Kills válidas são estimativas desde a primeira observação de cada criatura, limitadas pelo Bestiary salvo no início. A meta soma essa estimativa ao total já importado hoje. A XP do nível usa o campo Experience total do cliente, e não Raw XP Gain; perdas de XP também podem alterar a barra. Verifique os valores no jogo.</p><p>Se o analyser reiniciar ou uma contagem diminuir, o acompanhamento é pausado para revisão. Recarregar ou fechar esta tela descarta a sessão local; nenhuma imagem ou leitura é salva no navegador. O layout é salvo como preferência. Esta versão requer captura de tela em um navegador de computador, como Chrome ou Edge, e um painel em inglês legível.</p></details>
 {review&&<section className="live-review"><h3>Revisar sessão parcial</h3><p>Foram observadas {Object.keys(data.monsters).length} criaturas. Informe o intervalo real do relatório para preservar a verificação de sobreposições. Confira também criaturas fora da rolagem e os itens no analyser original.</p><label>Início real<input type="datetime-local" step={1} value={start} onChange={e=>setStart(e.target.value)}/></label><label>Fim real<input type="datetime-local" step={1} value={end} onChange={e=>setEnd(e.target.value)}/></label><label><input type="checkbox" checked={ack} onChange={e=>setAck(e.target.checked)}/> Conferi os horários e sei que a lista capturada pode estar parcial.</label><div><button disabled={!ack||!start||!end} onClick={sendReview}><Check size={18}/> Abrir prévia de importação</button><button className="secondary" onClick={()=>setReview(false)}>Fechar revisão</button></div><small>Você poderá editar o texto e colar o relatório completo na próxima tela, antes de aplicar.</small></section>}
 <video ref={video} autoPlay muted playsInline style={{display:'none'}}/>
 <button type="button" className="live-close-text secondary" onClick={onClose}><X size={16}/> Fechar monitor</button>
 </div>;
}
