import CreatureLoading from './CreatureLoading';
import {useEffect,useState} from 'react';
import {ExternalLink,Heart,MapPin,Swords,Trophy,Languages} from 'lucide-react';
import ElementalDamage from './ElementalDamage';
import BossDebate,{type DebateGuide} from './BossDebate';
type TextField='location'|'strategy'|'notes'|'spawn_type';
export type BossReference={name:string;hitpoints:number|null;experience:number|null;location:string|null;strategy:string|null;notes:string|null;spawn_type:string|null;resistances:Record<string,number>;resistance_uncertain?:string[];source:string;source_url:string;updated_at:string|null;original_texts?:Partial<Record<TextField,string|null>>;translated_fields?:TextField[];untranslated_fields?:TextField[];text_language?:string;description_mode?:string;description_updated_at?:string|null;debate?:DebateGuide};

export default function BossDetails({bossId,load}:{bossId:number;load:(id:number)=>Promise<BossReference>}){
 const[data,setData]=useState<BossReference|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0),[original,setOriginal]=useState(false);
 useEffect(()=>{let active=true;setData(null);setError('');setOriginal(false);load(bossId).then(value=>{if(active)setData(value)}).catch(()=>{if(active)setError('Não foi possível carregar a referência deste boss agora.')});return()=>{active=false}},[bossId,load,attempt]);
 if(error)return <div className="boss-reference"><p role="alert">{error}</p><button className="secondary" onClick={()=>setAttempt(v=>v+1)}>Tentar novamente</button></div>;
 if(!data)return <CreatureLoading label="Carregando informações do boss…"/>;
 const text=(key:TextField)=>original?(data.original_texts?.[key]??data[key]):data.untranslated_fields?.includes(key)?null:data[key];
 const unavailable=(key:TextField)=>!original&&data.untranslated_fields?.includes(key)?<small className="boss-translation-unavailable">Versão em português ainda não cadastrada neste trecho. Consulte o texto original.</small>:null;
 return <div className="boss-reference">
 {data.original_texts&&<div className="boss-language-controls"><span><Languages size={16}/> Descrição salva</span><div className="bestiary-layout-toggle" role="group" aria-label="Idioma das informações do boss"><button type="button" aria-pressed={!original} onClick={()=>setOriginal(false)}>Português</button><button type="button" aria-pressed={original} onClick={()=>setOriginal(true)}>Original (inglês)</button></div></div>}
 <div className="boss-reference-stats"><span><Heart size={17}/><strong>{data.hitpoints==null?'Não informado':data.hitpoints.toLocaleString('pt-BR')}</strong> Vida</span><span><Trophy size={17}/><strong>{data.experience==null?'Não informada':data.experience.toLocaleString('pt-BR')}</strong> Experiência</span></div>
 {data.debate&&<BossDebate key={data.name} guide={data.debate}/>}
 <section><h4><MapPin size={17}/> Localização e acesso</h4>{unavailable('location')}<p>{text('location')||'Localização ainda não informada em português.'}</p><h5>Condições e observações</h5>{unavailable('notes')}<p>{text('notes')||'Condições de acesso não detalhadas nesta versão. Consulte a fonte antes de viajar.'}</p>{(text('spawn_type')||data.untranslated_fields?.includes('spawn_type'))&&<><small>Tipo de aparição: {text('spawn_type')||'Não informado em português'}</small>{unavailable('spawn_type')}</>}</section>
 <section><h4><Swords size={17}/> Como enfrentar</h4>{unavailable('strategy')}<p style={{whiteSpace:'pre-line'}}>{text('strategy')||'Estratégia ainda não cadastrada em português.'}</p></section>
 <ElementalDamage highlightBest values={data.resistances} uncertain={data.resistance_uncertain}/>
 <footer><small>{original?'Texto original da referência.':'Versão em português preparada e salva previamente; sem tradução durante a consulta.'} {data.description_updated_at&&`Descrição preparada em ${new Date(data.description_updated_at).toLocaleDateString('pt-BR')}. `}{data.updated_at&&`Fonte atualizada em ${new Date(data.updated_at).toLocaleDateString('pt-BR')}.`}</small><a href={data.source_url} target="_blank" rel="noreferrer">{data.source} <ExternalLink size={13}/></a></footer></div>;
}
