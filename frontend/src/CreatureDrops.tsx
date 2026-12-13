import{openItemCatalog}from'./ItemCatalog';
import{useEffect,useState}from'react';
import{Archive,ExternalLink,Gem,Sparkles}from'lucide-react';
import CreatureLoading from'./CreatureLoading';
import './creatureDrops.css';
type Tag={key:string;label:string;detail:string;source_url:string};
type Drop={name:string;tags:Tag[];rarity:string|null;rarity_key?:string|null;is_rare?:boolean;rarity_conflict?:boolean};
export type DropsReference={name:string;items:Drop[];relevant_count:number;rare_count?:number;highlight_count?:number;reference_available:boolean;source:string;source_url:string;updated_at:string|null};
const rarity:Record<string,string>={common:'Comum',uncommon:'Incomum','semi-rare':'Semirraro',rare:'Raro','very rare':'Muito raro',always:'Sempre'};
function rarityKey(item:Drop){
 const normalized=(item.rarity_key??item.rarity)?.toLowerCase().trim().replace(/[-_]/g,' ').replace(/\s+/g,' ');
 const key=normalized==='semi rare'?'semi-rare':normalized;
 return key&&Object.prototype.hasOwnProperty.call(rarity,key)?key:null;
}
function isRare(item:Drop){return item.rarity_conflict?false:item.is_rare??['rare','very rare'].includes(rarityKey(item)??'')}
function DropSprite({name,base}:{name:string;base:string}){const[failed,setFailed]=useState(false);return <span className="drop-sprite">{failed?<Archive size={22}/>:<img src={`${base}/creatures/item-sprites/${encodeURIComponent(name)}`} alt="" loading="lazy" onError={()=>setFailed(true)}/>}</span>}
export default function CreatureDrops({creatureId,load,base,kind='creature'}:{creatureId:number;load:(id:number)=>Promise<DropsReference>;base:string;kind?:'creature'|'boss'}){
 const[data,setData]=useState<DropsReference|null>(null),[error,setError]=useState(false),[attempt,setAttempt]=useState(0),[filter,setFilter]=useState<'highlights'|'relevant'|'rare'|'all'>(kind==='boss'?'highlights':'relevant');
 useEffect(()=>{let active=true;setData(null);setError(false);setFilter(kind==='boss'?'highlights':'relevant');load(creatureId).then(value=>{if(active)setData(value)}).catch(()=>{if(active)setError(true)});return()=>{active=false}},[creatureId,load,attempt,kind]);
 if(error)return <div className="dialog-stack"><p role="alert">Não foi possível consultar os drops {kind==='boss'?'deste boss':'desta criatura'}.</p><button className="secondary-button" onClick={()=>setAttempt(value=>value+1)}>Tentar novamente</button></div>;
 if(!data)return <CreatureLoading label="Consultando drops e usos dos itens…"/>;
 const rareCount=data.items.filter(isRare).length;
 const highlights=data.items.filter(item=>item.tags.length||isRare(item)).length;
 const items=data.items.filter(item=>filter==='all'||filter==='rare'&&isRare(item)||filter==='relevant'&&item.tags.length||filter==='highlights'&&(item.tags.length||isRare(item)));
 if(kind==='boss')items.sort((a,b)=>Number(isRare(b))-Number(isRare(a))||Number(rarityKey(b)==='very rare')-Number(rarityKey(a)==='very rare')||a.name.localeCompare(b.name));
 const options=kind==='boss'?[{key:'highlights',label:'Destaques',count:highlights},{key:'relevant',label:'Relevantes',count:data.relevant_count},{key:'rare',label:'Raros',count:rareCount},{key:'all',label:'Todos',count:data.items.length}]:[{key:'relevant',label:'Relevantes',count:data.relevant_count},{key:'all',label:'Todos na referência',count:data.items.length}];
 return <section className="creature-drops" aria-label={kind==='boss'?'Drops do boss':'Drops da criatura'}><p className="home-support">Itens da referência pública, cruzados com as tags do tracker. A lista e as classificações podem estar incompletas; não são uma recomendação automática de venda.</p>
 {kind==='boss'&&data.reference_available&&<div className="boss-rare-summary"><Gem size={23} aria-hidden="true"/><div><strong>{rareCount} {rareCount===1?'drop raro informado':'drops raros informados'}</strong><small>Raros e muito raros classificados pela fonte. Preço e tags de uso não definem raridade.</small></div></div>}
 <div className="drop-controls" role="group" aria-label="Filtrar drops">{options.map(option=><button type="button" key={option.key} aria-pressed={filter===option.key} onClick={()=>setFilter(option.key as typeof filter)}>{option.key==='rare'&&<Gem size={14} aria-hidden="true"/>}{option.label} · {option.count}</button>)}</div>
 {!data.reference_available?<p>A fonte não informou uma lista de drops para {kind==='boss'?'este boss':'esta criatura'}.</p>:!items.length?<p>{filter==='all'?'Nenhum drop informado na referência.':filter==='rare'?'Nenhum item foi classificado como raro ou muito raro nesta referência. Isso não confirma ausência de drops raros.':filter==='highlights'?'Nenhum destaque classificado nesta referência. Consulte também a lista completa.':'Nenhum drop com tag de uso cadastrada nesta referência. Consulte também a lista completa.'}</p>:<div className="drop-list">{items.map(item=>{const key=rarityKey(item),rare=kind==='boss'&&isRare(item);return <article className={`drop-item ${rare?`drop-rare ${key==='very rare'?'drop-very-rare':''}`:''}`} key={item.name}><DropSprite name={item.name} base={base}/><div><button className="home-text-button" onClick={()=>openItemCatalog(item.name)}>{item.name}</button>{rare?<span className="boss-rare-badge">{key==='very rare'?<Sparkles size={13}/>:<Gem size={13}/>} {rarity[key??'']??'Raro'} <small>na referência</small></span>:item.rarity_conflict?<small>Raridade divergente na fonte</small>:item.rarity&&<small>{rarity[key??'']||'Raridade não classificada'}</small>}<div className="drop-tags">{item.tags.map(tag=><a className={`drop-tag ${tag.key}`} key={tag.key} href={tag.source_url} target="_blank" rel="noreferrer" title={tag.detail}>{tag.label}<span>{tag.detail}</span></a>)}{!item.tags.length&&<small>Sem tag de uso cadastrada</small>}</div></div></article>})}</div>}
 <footer className="element-damage-source"><a href={data.source_url} target="_blank" rel="noreferrer">{data.source} <ExternalLink size={12}/></a>{data.updated_at&&<small>Referência: {new Date(data.updated_at).toLocaleDateString('pt-BR')}</small>}</footer></section>;
}
