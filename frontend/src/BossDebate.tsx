import {useEffect,useRef,useState} from 'react';
import {Check,Copy,ExternalLink,MessageCircle,Search} from 'lucide-react';
import './bossDebate.css';

export type DebateEntry={id:string;phrase:string;answer:string;aliases?:string[]};
export type DebateGuide={instruction:string;entries:DebateEntry[];sources:{name:string;url:string}[]};

export default function BossDebate({guide}:{guide:DebateGuide}){
 const[query,setQuery]=useState(''),[copied,setCopied]=useState(''),[manual,setManual]=useState(''),[busy,setBusy]=useState(false),[notice,setNotice]=useState('');
 const mounted=useRef(true),timer=useRef<ReturnType<typeof setTimeout>|null>(null);
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;if(timer.current)clearTimeout(timer.current)}},[]);
 const needle=query.trim().toLowerCase().replace(/[’‘]/g,"'");
 const entries=guide.entries.filter(row=>[row.phrase,row.answer,...(row.aliases??[])].some(text=>text.toLowerCase().includes(needle)));
 async function copy(row:DebateEntry){
  setBusy(true);setManual('');setCopied('');setNotice('');if(timer.current)clearTimeout(timer.current);
  try{
   await navigator.clipboard.writeText(row.answer);
   if(!mounted.current)return;
   setCopied(row.id);setNotice('Resposta copiada. Cole no chat local do Tibia.');
   timer.current=setTimeout(()=>{setCopied('');setNotice('')},2500);
  }catch{
   if(!mounted.current)return;
   setManual(row.id);setNotice('Não foi possível copiar. A resposta abaixo está disponível para copiar manualmente.');
  }finally{if(mounted.current)setBusy(false)}
 }
 return <section className="boss-debate" aria-labelledby="boss-debate-heading">
  <div className="boss-debate-heading"><h4 id="boss-debate-heading"><MessageCircle size={18}/> Frases do debate</h4><span>{entries.length} / {guide.entries.length}</span></div>
  <p className="boss-debate-help">{guide.instruction}</p>
  <label className="boss-debate-search"><Search size={17}/><input type="search" aria-label="Buscar fala do Oberon" placeholder="Buscar começo da fala…" value={query} onChange={event=>setQuery(event.target.value)}/></label>
  <div className="boss-debate-notice" role="status" aria-live="polite">{notice}</div>
  <div className="boss-debate-list">
   {entries.map(row=><article className="boss-debate-card" key={row.id}>
    <div className="boss-debate-taunt"><small>Oberon diz</small><blockquote lang="en">{row.phrase}</blockquote></div>
    <div className="boss-debate-reply"><div><small>Responda</small><blockquote lang="en">{row.answer}</blockquote></div><button type="button" disabled={busy} onClick={()=>void copy(row)} aria-label={`Copiar resposta para: ${row.phrase}`}>{copied===row.id?<Check size={17}/>:<Copy size={17}/>}<span>{copied===row.id?'Copiada':'Copiar'}</span></button></div>
    {manual===row.id&&<textarea className="boss-debate-manual" readOnly lang="en" aria-label="Resposta para copiar manualmente" value={row.answer} autoFocus onFocus={event=>event.currentTarget.select()}/>}
   </article>)}
   {!entries.length&&<p className="boss-debate-empty">Nenhuma fala encontrada. Busque uma palavra da frase ou limpe a busca para ver todas.</p>}
  </div>
  <div className="boss-debate-sources">Transcrições conferidas em {guide.sources.map((source,index)=><span key={source.url}>{index>0?' · ':''}<a href={source.url} target="_blank" rel="noreferrer">{source.name} <ExternalLink size={11}/></a></span>)}</div>
 </section>;
}
