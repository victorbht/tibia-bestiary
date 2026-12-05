import {useEffect,useMemo,useRef,useState, type Ref} from 'react';
import {BookOpenCheck,Check,Crown,Download,Gem,Ghost,Share2,ShieldCheck,Skull,Sparkles,Trophy} from 'lucide-react';
import {vocationIdentity} from './VocationIcon';
import {cardFileName,cardText,type CharacterSummary} from './characterSummary.mjs';
import {characterCardPng} from './characterCardExport';
const number=(n:number)=>n.toLocaleString('pt-BR');
export function CharacterCardArtwork({data,date,showWorld=true,showLevel=true,showQuests=true,svgRef}:{data:CharacterSummary;date:string;showWorld?:boolean;showLevel?:boolean;showQuests?:boolean;svgRef?:Ref<SVGSVGElement>}){
 const vocation=vocationIdentity(data.vocation),Icon=vocation.icon;
 const percent=data.bestiaryPercent.toLocaleString('pt-BR',{maximumFractionDigits:1}),radius=126,circumference=2*Math.PI*radius;
 const facts=[showWorld?data.world:null,showLevel&&data.level>0?`Nível ${number(data.level)}`:null,vocation.label].filter(Boolean).join(' · ');
 const tiles=[{label:'Charm Points',value:data.charmPoints,icon:Sparkles,color:'#ecd38b',note:'Bestiary + Echo'},
 {label:'Boss Points',value:data.bossPoints,icon:Trophy,color:'#ecd38b',note:'Bosstiary'},
 {label:'Echo Wardens',value:data.echoWardens,icon:Ghost,color:'#d0b4eb',note:'Primeiras vitórias'},
 {label:'Animus Mastery',value:data.animusMasteries,icon:Gem,color:'#a6d9ed',note:`+${data.animusBonus.toLocaleString('pt-BR')}% XP nas dominadas`},
 {label:'Bosses completos',value:data.bossesCompleted,icon:Skull,color:'#bce4c7',note:`de ${number(data.bossesTotal)} no catálogo`},
 showQuests&&data.questsCompleted!==null?{label:'Quests concluídas',value:data.questsCompleted,icon:BookOpenCheck,color:'#bce4c7',note:`${number(data.accessUnlocked??0)} marcos de acesso`}:{label:'Bestiários em andamento',value:data.inProgress,icon:ShieldCheck,color:'#bce4c7',note:'Novas conquistas a caminho'}];
 return <svg ref={svgRef} xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800" role="img" aria-label={`Card de progresso de ${data.name}`} style={{fontFamily:'Arial, Helvetica, sans-serif'}}>
  <title>{`Card de progresso de ${data.name}`}</title><rect width="1200" height="800" fill="#14231c"/><rect x="24" y="24" width="1152" height="752" rx="28" fill="none" stroke="#3b5545"/>
  <ShieldCheck x={48} y={48} width={24} height={24} stroke="#bce4c7"/><text x="82" y="68" fill="#bce4c7" fontSize="22" fontWeight="700">Tibia Tracker</text><text x="48" y="139" fill="#f4f5ed" fontSize={data.name.length>28?34:52} fontWeight="700">{cardText(data.name,44)}</text><text x="50" y="178" fill="#b4c7b9" fontSize="20">{cardText(facts,88)}</text>
  <rect x="1028" y="66" width="96" height="96" rx="25" fill="#243e30" stroke="#49684f"/><Icon x={1050} y={88} width={52} height={52} stroke="#d1e7b6"/>{vocation.promoted&&<Crown x={1102} y={60} width={28} height={28} stroke="#ecd38b"/>}
  <rect x="48" y="218" width="448" height="426" rx="22" fill="#1d3126"/>
  <circle cx="272" cy="387" r={radius} stroke="#354c3c" strokeWidth="19" fill="none"/><circle cx="272" cy="387" r={radius} stroke="#b5d994" strokeWidth="19" fill="none" strokeDasharray={circumference} strokeDashoffset={circumference*(1-data.bestiaryPercent/100)} strokeLinecap={data.bestiaryPercent?'round':'butt'} transform="rotate(-90 272 387)"/>
  <text x="272" y="389" textAnchor="middle" fill="#f4f5ed" fontSize="58" fontWeight="700">{percent}%</text><text x="272" y="424" textAnchor="middle" fill="#b4c7b9" fontSize="20">por kills válidas</text>
  <text x="272" y="555" textAnchor="middle" fill="#e8efe3" fontSize="25" fontWeight="700">Bestiary</text><text x="272" y="592" textAnchor="middle" fill="#b4c7b9" fontSize="20">{number(data.completed)} / {number(data.totalCreatures)} criaturas completas</text>
  {tiles.map((tile,i)=>{const x=520+i%2*314,y=218+Math.floor(i/2)*144;const Glyph=tile.icon;return <g key={tile.label}><rect x={x} y={y} width="290" height="136" rx="18" fill="#1d3126"/><Glyph x={x+20} y={y+20} width={24} height={24} stroke={tile.color}/><text x={x+56} y={y+38} fill="#b4c7b9" fontSize="16">{tile.label}</text><text x={x+20} y={y+87} fill="#f4f5ed" fontSize={tile.value>=1000000?32:38} fontWeight="700">{number(tile.value)}</text><text x={x+20} y={y+114} fill="#a9c1af" fontSize="14">{tile.note}</text></g>})}
  <text x="50" y="689" fill="#bce4c7" fontSize="20">{number(data.validKills)} kills válidas / {number(data.requiredKills)} necessárias</text><path d="M50 714H1150" stroke="#3b5545"/>
  <text x="50" y="749" fill="#a6b9ac" fontSize="16">Progresso registrado · {new Date(date).toLocaleDateString('pt-BR')}</text><text x="1150" y="749" textAnchor="end" fill="#bce4c7" fontSize="17">tibiatracker.onrender.com</text>
 </svg>;
}
export default function CharacterShareCard({data,onClose}:{data:CharacterSummary;onClose:()=>void}){
 const [date]=useState(()=>new Date().toISOString());const [world,setWorld]=useState(true),[level,setLevel]=useState(true),[quests,setQuests]=useState(data.questsCompleted!==null);
 const svg=useRef<SVGSVGElement>(null);const [ready,setReady]=useState<{key:string;blob:Blob}|null>(null),[error,setError]=useState(''),[sharing,setSharing]=useState(false),[downloaded,setDownloaded]=useState(false);
 const key=JSON.stringify([data,world,level,quests]);const current=ready?.key===key?ready.blob:null;
 useEffect(()=>{let stopped=false;setError('');setDownloaded(false);if(svg.current)void characterCardPng(svg.current).then(blob=>{if(!stopped)setReady({key,blob})}).catch(err=>{if(!stopped)setError(err instanceof Error?err.message:'Não foi possível gerar a imagem.')});return()=>{stopped=true}},[key]);
 const file=useMemo(()=>current?new File([current],cardFileName(data.name,date),{type:'image/png'}):null,[current,data.name,date]);
 let nativeShare=false;try{nativeShare=!!file&&!!navigator.canShare?.({files:[file]})}catch{/* Download remains available. */}
 function download(){if(!file)return;const url=URL.createObjectURL(file);const link=document.createElement('a');link.href=url;link.download=file.name;document.body.append(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),10000);setDownloaded(true)}
 async function share(){if(!file)return;setSharing(true);setError('');try{await navigator.share({files:[file],title:`${data.name} · Tibia Tracker`})}catch(err){if(!(err instanceof DOMException&&err.name==='AbortError'))setError('O compartilhamento não ficou disponível. Baixe a imagem para enviar pelo aplicativo que preferir.')}finally{setSharing(false)}}
 return <div className="character-share-content"><p className="home-support">Revise o conteúdo antes de compartilhar. A imagem não altera a privacidade do personagem.</p><div className="character-share-options" aria-label="Conteúdo do card"><label><input type="checkbox" checked={world} onChange={e=>setWorld(e.target.checked)}/> Mostrar mundo</label><label><input type="checkbox" checked={level} onChange={e=>setLevel(e.target.checked)}/> Mostrar nível</label><label><input type="checkbox" checked={quests} disabled={data.questsCompleted===null} onChange={e=>setQuests(e.target.checked)}/> Mostrar quests</label></div>
 <div className="character-share-preview"><CharacterCardArtwork data={data} date={date} showWorld={world} showLevel={level} showQuests={quests} svgRef={svg}/></div>
 {error&&<p role="alert" className="form-error">{error}</p>}{downloaded&&<p className="form-success" role="status"><Check size={15}/> Imagem pronta para enviar.</p>}
 <div className="dialog-actions"><button type="button" onClick={download} disabled={!file||sharing}><Download size={17}/>{file?'Baixar PNG':'Preparando imagem…'}</button>{nativeShare&&<button type="button" className="secondary" onClick={()=>void share()} disabled={sharing}><Share2 size={17}/>{sharing?'Abrindo…':'Compartilhar imagem'}</button>}<button className="small-button" type="button" onClick={onClose} disabled={sharing}>Fechar</button></div><small className="home-support">1200 × 800 px · PNG. Você pode enviar a imagem no WhatsApp, Discord ou outra plataforma.</small></div>;
}
