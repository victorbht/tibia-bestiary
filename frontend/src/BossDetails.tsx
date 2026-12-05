import CreatureLoading from "./CreatureLoading";
import { useEffect, useRef, useState } from 'react';
import { ExternalLink, Heart, MapPin, Swords, Trophy, Languages } from 'lucide-react';
import ElementalDamage from './ElementalDamage';
type TextField='location'|'strategy'|'notes'|'spawn_type';
export type BossReference = {name:string;hitpoints:number|null;experience:number|null;location:string|null;strategy:string|null;notes:string|null;spawn_type:string|null;resistances:Record<string,number>;resistance_uncertain?:string[];source:string;source_url:string;updated_at:string|null;original_texts?:Partial<Record<TextField,string|null>>;translated_fields?:TextField[];untranslated_fields?:TextField[];text_language?:string;translation_provider?:string};

export default function BossDetails({bossId,load,translate}:{bossId:number;load:(id:number)=>Promise<BossReference>;translate?:(id:number)=>Promise<BossReference>}){
 const [data,setData]=useState<BossReference|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0),[original,setOriginal]=useState(false);
 const cached=useRef<{id:number;loader:typeof load;value:BossReference}|null>(null);
 const[translating,setTranslating]=useState(false),[translationFailed,setTranslationFailed]=useState(false);
 useEffect(()=>{let active=true;setError('');setTranslationFailed(false);
  const known=cached.current?.id===bossId&&cached.current.loader===load?cached.current.value:null;
  if(!known){setData(null);setOriginal(false)}
  void (async()=>{
   try{
    const reference=known??await load(bossId);
    if(!active)return;
    if(!known){cached.current={id:bossId,loader:load,value:reference};setData(reference)}
    if(translate){setTranslating(true);try{const translated=await translate(bossId);if(active)setData(translated)}catch{if(active)setTranslationFailed(true)}finally{if(active)setTranslating(false)}}
   }catch{if(active)setError('Não foi possível carregar a referência deste boss agora.')}
  })();return()=>{active=false};
 },[bossId,load,translate,attempt]);

 if(error)return <div className="boss-reference"><p role="alert">{error}</p><button className="secondary" onClick={()=>setAttempt(value=>value+1)}>Tentar novamente</button></div>;
 if(!data)return <CreatureLoading label="Carregando informações do boss…" />;
 const text=(key:TextField)=>original?(data.original_texts?.[key]??data[key]):data[key];
 const unavailable=(key:TextField)=>!!data[key]&&!original&&!translating&&(data.untranslated_fields?.includes(key)||translationFailed&&!data.translated_fields?.includes(key))?<small className="boss-translation-unavailable">Texto original: tradução indisponível neste trecho.</small>:null;
 return <div className="boss-reference">
 {data.original_texts&&<div className="boss-language-controls"><span><Languages size={16}/> Idioma dos detalhes</span><div className="bestiary-layout-toggle" role="group" aria-label="Idioma das informações do boss"><button type="button" aria-pressed={!original} onClick={()=>setOriginal(false)}>Português</button><button type="button" aria-pressed={original} onClick={()=>setOriginal(true)}>Original (inglês)</button></div>{(!!data.untranslated_fields?.length||translationFailed)&&<button type="button" className="small-button secondary" disabled={translating} onClick={()=>setAttempt(value=>value+1)}>Tentar traduzir novamente</button>}</div>}
 {translating&&<div className="boss-translation-status" role="status"><CreatureLoading compact label="Preparando tradução…"/><small>A referência original continua disponível.</small></div>}
 {translationFailed&&<p role="status" className="boss-translation-unavailable">Não foi possível atualizar a tradução agora. Os dados já carregados foram mantidos.</p>}
 <div className="boss-reference-stats"><span><Heart size={17}/><strong>{data.hitpoints==null?'Não informado':data.hitpoints.toLocaleString('pt-BR')}</strong> Vida</span><span><Trophy size={17}/><strong>{data.experience==null?'Não informada':data.experience.toLocaleString('pt-BR')}</strong> Experiência</span></div>
 <section><h4><MapPin size={17}/> Localização e acesso</h4>{unavailable('location')}<p>{text('location')||'Localização ainda não informada na fonte.'}</p><h5>Notas da referência</h5>{unavailable('notes')}<p>{text('notes')||'Requisitos de acesso não detalhados nesta referência. Consulte a página do boss antes de viajar.'}</p>{text('spawn_type')&&<><small>Tipo de aparição: {text('spawn_type')}</small>{unavailable('spawn_type')}</>}</section>
 <section><h4><Swords size={17}/> Como enfrentar</h4>{unavailable('strategy')}<p>{text('strategy')||'Estratégia ainda não informada na fonte.'}</p></section>
 <ElementalDamage highlightBest values={data.resistances} uncertain={data.resistance_uncertain}/>
 <footer><small>{data.original_texts?(original?'Texto original em inglês.':translating?'Tradução em andamento; exibindo a referência original.':translationFailed?'Tradução temporariamente indisponível para alguns trechos.':data.text_language==='en'?'Tradução temporariamente indisponível; exibindo a referência original.':`Tradução automática${data.translation_provider?` · ${data.translation_provider}`:''}.`):'Texto da fonte em inglês.'} {data.updated_at&&`Atualização da fonte: ${new Date(data.updated_at).toLocaleDateString('pt-BR')}.`}</small><a href={data.source_url} target="_blank" rel="noreferrer">{data.source} <ExternalLink size={13}/></a></footer></div>
}
