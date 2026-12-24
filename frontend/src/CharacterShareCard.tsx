import {cosmeticAvatar} from './cosmeticAvatar';
import {useEffect,useMemo,useRef,useState, type Ref} from 'react';
import {BookOpenCheck,Check,Crown,Download,Gem,Ghost,Share2,ShieldCheck,Skull,Sparkles,Trophy} from 'lucide-react';
import portraits from './assets/characters/vocation-gender-portraits.png?inline';
import {primarySkill} from './characterProfile.mjs';
import {vocationCardTheme,vocationAvatar} from './vocationCardTheme.mjs';
import {vocationIdentity} from './VocationIcon';
import {cardFileName,cardText,type CharacterSummary} from './characterSummary.mjs';
import {characterCardPng} from './characterCardExport';
const number=(n:number)=>n.toLocaleString('pt-BR');
export function CharacterCardArtwork({data,date,showWorld=true,showLevel=true,showQuests=true,showSkills=false,svgRef}:{data:CharacterSummary;date:string;showWorld?:boolean;showLevel?:boolean;showQuests?:boolean;showSkills?:boolean;svgRef?:Ref<SVGSVGElement>}){
 const vocation=vocationIdentity(data.vocation),Icon=vocation.icon,theme=vocationCardTheme(data.vocation),avatar=vocationAvatar(data.vocation,data.gender),skill=primarySkill(data.vocation,data.skills);
 const cosmetic=cosmeticAvatar(data.cosmetics,data.gender);
 const percent=data.bestiaryPercent.toLocaleString('pt-BR',{maximumFractionDigits:1}),radius=91,circumference=2*Math.PI*radius;
 const facts=[showWorld?data.world:null,showLevel&&data.level>0?`Nível ${number(data.level)}`:null,vocation.label,showSkills&&skill?`${skill.label} ${skill.value}`:null].filter(Boolean).join(' · ');
 const tiles=[{label:'Charm Points',value:data.charmPoints,icon:Sparkles,color:'#ecd38b',note:'Bestiary + Echo'},
 {label:'Boss Points',value:data.bossPoints,icon:Trophy,color:'#ecd38b',note:'Bosstiary'},
 {label:'Echo Wardens',value:data.echoWardens,icon:Ghost,color:'#d0b4eb',note:'Primeiras vitórias'},
 {label:'Animus Mastery',value:data.animusMasteries,icon:Gem,color:'#a6d9ed',note:`+${data.animusBonus.toLocaleString('pt-BR')}% XP nas dominadas`},
 {label:'Bosses completos',value:data.bossesCompleted,icon:Skull,color:'#bce4c7',note:`de ${number(data.bossesTotal)} no catálogo`},
 showQuests&&data.questsCompleted!==null?{label:'Quests concluídas',value:data.questsCompleted,icon:BookOpenCheck,color:'#bce4c7',note:`${number(data.accessUnlocked??0)} marcos de acesso`}:{label:'Bestiários em andamento',value:data.inProgress,icon:ShieldCheck,color:'#bce4c7',note:'Novas conquistas a caminho'}];
 return <svg ref={svgRef} xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800" role="img" aria-label={`Card de progresso de ${data.name}`} style={{fontFamily:'Arial, Helvetica, sans-serif'}}>
  <title>{`Card de progresso de ${data.name} · ${vocation.label}`}</title>
  <rect width="1200" height="800" fill={theme.bg}/><path d="M0 0H1200V10H0ZM0 790H1200V800H0Z" fill={theme.accent}/><rect x="24" y="24" width="1152" height="752" rx="20" fill="none" stroke={theme.border}/>
  <ShieldCheck x={48} y={48} width={24} height={24} stroke={theme.accent}/><text x="82" y="68" fill={theme.muted} fontSize="22" fontWeight="700">Tibia Tracker</text>
  <text x="48" y="133" fill={theme.title} fontSize={data.name.length>28?34:50} fontWeight="700">{cardText(data.name,44)}</text><text x="50" y="173" fill={theme.muted} fontSize="19">{cardText(facts,88)}</text>
  <rect x="1048" y="54" width="76" height="76" rx="18" fill={theme.panel} stroke={theme.border}/><Icon x={1066} y={72} width={40} height={40} stroke={theme.accent}/>
  <rect x="48" y="210" width="304" height="438" rx="14" fill={theme.panel}/>
  {cosmetic?<g role="img" aria-label={`Outfit ${cosmetic.name}`}><image href={cosmetic.src} x="72" y="270" width="256" height="256" style={{imageRendering:'pixelated'}}/><text x="200" y="594" textAnchor="middle" fill={theme.muted} fontSize="18">{cosmetic.name}</text></g>:avatar?<svg x="52" y="214" width="296" height="430" viewBox={`${avatar.column*307.2} ${avatar.row*512} 307.2 512`} preserveAspectRatio="xMidYMid slice" overflow="hidden" role="img" aria-label={`Avatar ${avatar?.label} de ${vocation.label}`}><image href={portraits} width="1536" height="1024"/></svg>:<Icon x={120} y={350} width={160} height={160} stroke={theme.accent}/>}
  <rect x="48" y="210" width="304" height="438" rx="14" fill="none" stroke={vocation.promoted?'#e3c780':theme.border} strokeWidth={vocation.promoted?3:1}/>
  {vocation.promoted&&<g><rect x="162" y="197" width="76" height="35" rx="12" fill={theme.bg} stroke="#e3c780"/><Crown x={185} y={201} width={30} height={25} stroke="#e3c780"/></g>}
  <rect x="374" y="210" width="290" height="438" rx="18" fill={theme.panel}/>
  <circle cx="519" cy="360" r={radius} stroke={theme.border} strokeWidth="14" fill="none"/><circle cx="519" cy="360" r={radius} stroke={theme.accent} strokeWidth="14" fill="none" strokeDasharray={circumference} strokeDashoffset={circumference*(1-data.bestiaryPercent/100)} strokeLinecap={data.bestiaryPercent?'round':'butt'} transform="rotate(-90 519 360)"/>
  <text x="519" y="366" textAnchor="middle" fill={theme.title} fontSize="44" fontWeight="700">{percent}%</text><text x="519" y="397" textAnchor="middle" fill={theme.muted} fontSize="16">por kills válidas</text>
  <text x="519" y="510" textAnchor="middle" fill={theme.title} fontSize="26" fontWeight="700">Bestiary</text><text x="519" y="552" textAnchor="middle" fill={theme.accent} fontSize="28" fontWeight="700">{number(data.completed)} / {number(data.totalCreatures)}</text><text x="519" y="581" textAnchor="middle" fill={theme.muted} fontSize="17">criaturas completas</text>
  {tiles.map((tile,i)=>{const x=688+i%2*236,y=210+Math.floor(i/2)*150;const Glyph=tile.icon;return <g key={tile.label}><rect x={x} y={y} width="220" height="138" rx="16" fill={theme.panel}/><Glyph x={x+16} y={y+17} width={21} height={21} stroke={theme.accent}/><text x={x+46} y={y+33} fill={theme.muted} fontSize="13">{tile.label}</text><text x={x+16} y={y+83} fill={theme.title} fontSize={tile.value>=1000000?27:36} fontWeight="700">{number(tile.value)}</text><text x={x+16} y={y+113} fill={theme.muted} fontSize="12">{tile.note}</text></g>})}
  <text x="50" y="691" fill={theme.accent} fontSize="20">{number(data.validKills)} kills válidas / {number(data.requiredKills)} necessárias</text><path d="M50 714H1150" stroke={theme.border}/>
  <text x="50" y="749" fill={theme.muted} fontSize="16">Progresso registrado · {new Date(date).toLocaleDateString('pt-BR')}</text><text x="1150" y="749" textAnchor="end" fill={theme.accent} fontSize="17">tibiatracker.onrender.com</text>
 </svg>;
}
export default function CharacterShareCard({data,onClose}:{data:CharacterSummary;onClose:()=>void}){
 const [date]=useState(()=>new Date().toISOString());const [world,setWorld]=useState(true),[level,setLevel]=useState(true),[quests,setQuests]=useState(data.questsCompleted!==null),[skills,setSkills]=useState(false);
 const primary=primarySkill(data.vocation,data.skills);
 const svg=useRef<SVGSVGElement>(null);const [ready,setReady]=useState<{key:string;blob:Blob}|null>(null),[error,setError]=useState(''),[sharing,setSharing]=useState(false),[downloaded,setDownloaded]=useState(false);
 const key=JSON.stringify([data,world,level,quests,skills]);const current=ready?.key===key?ready.blob:null;
 useEffect(()=>{let stopped=false;setError('');setDownloaded(false);if(svg.current)void characterCardPng(svg.current).then(blob=>{if(!stopped)setReady({key,blob})}).catch(err=>{if(!stopped)setError(err instanceof Error?err.message:'Não foi possível gerar a imagem.')});return()=>{stopped=true}},[key]);
 const file=useMemo(()=>current?new File([current],cardFileName(data.name,date),{type:'image/png'}):null,[current,data.name,date]);
 let nativeShare=false;try{nativeShare=!!file&&!!navigator.canShare?.({files:[file]})}catch{/* Download remains available. */}
 function download(){if(!file)return;const url=URL.createObjectURL(file);const link=document.createElement('a');link.href=url;link.download=file.name;document.body.append(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),10000);setDownloaded(true)}
 async function share(){if(!file)return;setSharing(true);setError('');try{await navigator.share({files:[file],title:`${data.name} · Tibia Tracker`})}catch(err){if(!(err instanceof DOMException&&err.name==='AbortError'))setError('O compartilhamento não ficou disponível. Baixe a imagem para enviar pelo aplicativo que preferir.')}finally{setSharing(false)}}
 return <div className="character-share-content"><p className="home-support">Revise o conteúdo antes de compartilhar. A imagem não altera a privacidade do personagem.</p><div className="character-share-options" aria-label="Conteúdo do card"><label><input type="checkbox" checked={world} onChange={e=>setWorld(e.target.checked)}/> Mostrar mundo</label><label><input type="checkbox" checked={level} onChange={e=>setLevel(e.target.checked)}/> Mostrar nível</label><label><input type="checkbox" checked={quests} disabled={data.questsCompleted===null} onChange={e=>setQuests(e.target.checked)}/> Mostrar quests</label><label><input type="checkbox" checked={skills} disabled={!primary} onChange={e=>setSkills(e.target.checked)}/> Mostrar skill principal</label></div>{!data.gender&&<p className="home-support">Defina o gênero em Gerenciar personagens para usar um avatar ilustrado. Enquanto isso, o card usa o símbolo da vocação.</p>}
 <div className="character-share-preview"><CharacterCardArtwork data={data} date={date} showWorld={world} showLevel={level} showQuests={quests} showSkills={skills} svgRef={svg}/></div>
 {error&&<p role="alert" className="form-error">{error}</p>}{downloaded&&<p className="form-success" role="status"><Check size={15}/> Imagem pronta para enviar.</p>}
 <div className="dialog-actions"><button type="button" onClick={download} disabled={!file||sharing}><Download size={17}/>{file?'Baixar PNG':'Preparando imagem…'}</button>{nativeShare&&<button type="button" className="secondary" onClick={()=>void share()} disabled={sharing}><Share2 size={17}/>{sharing?'Abrindo…':'Compartilhar imagem'}</button>}<button className="small-button" type="button" onClick={onClose} disabled={sharing}>Fechar</button></div><small className="home-support">1200 × 800 px · PNG. Você pode enviar a imagem no WhatsApp, Discord ou outra plataforma.</small></div>;
}
