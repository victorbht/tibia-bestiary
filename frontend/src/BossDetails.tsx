import CreatureLoading from "./CreatureLoading";
import { useEffect, useState } from 'react';
import { ExternalLink, Heart, MapPin, Swords, Trophy, Languages } from 'lucide-react';
import ElementalDamage from './ElementalDamage';
type TextField='location'|'strategy'|'notes'|'spawn_type';
export type BossReference = {name:string;hitpoints:number|null;experience:number|null;location:string|null;strategy:string|null;notes:string|null;spawn_type:string|null;resistances:Record<string,number>;resistance_uncertain?:string[];source:string;source_url:string;updated_at:string|null;original_texts?:Partial<Record<TextField,string|null>>;translated_fields?:TextField[];untranslated_fields?:TextField[];text_language?:string;translation_provider?:string};

export default function BossDetails({bossId,load}:{bossId:number;load:(id:number)=>Promise<BossReference>}){
 const [data,setData]=useState<BossReference|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0),[original,setOriginal]=useState(false);
 useEffect(()=>{let active=true;setData(null);setError('');setOriginal(false);load(bossId).then(value=>{if(active)setData(value)}).catch(()=>{if(active)setError('Não foi possível carregar a referência deste boss agora.')});return()=>{active=false}},[bossId,load,attempt]);
 if(error)return <div className="boss-reference"><p role="alert">{error}</p><button className="secondary" onClick={()=>setAttempt(value=>value+1)}>Tentar novamente</button></div>;
 if(!data)return <CreatureLoading label="Carregando informações do boss em português…" />;
 const text=(key:TextField)=>original?(data.original_texts?.[key]??data[key]):data[key];
 const unavailable=(key:TextField)=>!original&&data.untranslated_fields?.includes(key)?<small className="boss-translation-unavailable">Texto original: tradução indisponível neste trecho.</small>:null;
 return <div className="boss-reference">
 {data.original_texts&&<div className="boss-language-controls"><span><Languages size={16}/> Idioma dos detalhes</span><div className="bestiary-layout-toggle" role="group" aria-label="Idioma das informações do boss"><button type="button" aria-pressed={!original} onClick={()=>setOriginal(false)}>Português</button><button type="button" aria-pressed={original} onClick={()=>setOriginal(true)}>Original (inglês)</button></div>{!!data.untranslated_fields?.length&&<button type="button" className="small-button secondary" onClick={()=>setAttempt(value=>value+1)}>Tentar traduzir novamente</button>}</div>}
 <div className="boss-reference-stats"><span><Heart size={17}/><strong>{data.hitpoints==null?'Não informado':data.hitpoints.toLocaleString('pt-BR')}</strong> Vida</span><span><Trophy size={17}/><strong>{data.experience==null?'Não informada':data.experience.toLocaleString('pt-BR')}</strong> Experiência</span></div>
 <section><h4><MapPin size={17}/> Localização e acesso</h4>{unavailable('location')}<p>{text('location')||'Localização ainda não informada na fonte.'}</p><h5>Notas da referência</h5>{unavailable('notes')}<p>{text('notes')||'Requisitos de acesso não detalhados nesta referência. Consulte a página do boss antes de viajar.'}</p>{text('spawn_type')&&<><small>Tipo de aparição: {text('spawn_type')}</small>{unavailable('spawn_type')}</>}</section>
 <section><h4><Swords size={17}/> Como enfrentar</h4>{unavailable('strategy')}<p>{text('strategy')||'Estratégia ainda não informada na fonte.'}</p></section>
 <ElementalDamage highlightBest values={data.resistances} uncertain={data.resistance_uncertain}/>
 <footer><small>{data.original_texts?(original?'Texto original em inglês.':data.text_language==='en'?'Tradução temporariamente indisponível; exibindo a referência original.':`Tradução automática${data.translation_provider?` · ${data.translation_provider}`:''}.`):'Texto da fonte em inglês.'} {data.updated_at&&`Atualização da fonte: ${new Date(data.updated_at).toLocaleDateString('pt-BR')}.`}</small><a href={data.source_url} target="_blank" rel="noreferrer">{data.source} <ExternalLink size={13}/></a></footer></div>
}
