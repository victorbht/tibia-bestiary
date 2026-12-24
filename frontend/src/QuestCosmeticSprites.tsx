import {useState} from 'react';
import {Shirt,Footprints} from 'lucide-react';
import manifest from './questCosmeticSprites.json';

type Reward={name:string;kind:string;source:string;sprites:Record<string,string>;note?:string};
const rewards=manifest as unknown as Record<string,Reward[]>;
const assets=import.meta.glob<string>('./assets/quest-cosmetics/*.png',{eager:true,query:'?url',import:'default'});
export function Sprite({file,label,mount=false}:{file:string;label:string;mount?:boolean}){
 const[failed,setFailed]=useState(false);
 const src=assets[`./assets/quest-cosmetics/${file}`];
 return src&&!failed?<img src={src} alt={label} width={64} height={64} loading="lazy" onError={()=>setFailed(true)}/>:mount?<Footprints aria-label={label} size={24}/>:<Shirt aria-label={label} size={24}/>;
}
export default function QuestCosmeticSprites({slug,gender,compact=false}:{slug:string;gender?:string|null;compact?:boolean}){
 const entries=rewards[slug];
 if(!entries?.length)return null;
 const variants=(reward:Reward)=>Object.entries(reward.sprites).filter(([variant])=>reward.kind==='mount'||!['male','female'].includes(gender??'')||variant===gender);
 if(compact){const reward=entries[0],files=variants(reward);return <span className="quest-cosmetic-thumb" title={reward.name}>{files.map(([variant,file])=><Sprite key={file} file={file} label={`${reward.name}${variant==='mount'?'':variant==='male'?' · Masculino':' · Feminino'}`} mount={reward.kind==='mount'}/>)}</span>}
 return <div className="quest-cosmetic-gallery">{entries.map(reward=><figure key={reward.name}><div className="quest-cosmetic-variants">{variants(reward).map(([variant,file])=><div key={file}><Sprite file={file} label={`${reward.name}${variant==='mount'?'':variant==='male'?' · Masculino':' · Feminino'}`} mount={reward.kind==='mount'}/>{variant!=='mount'&&<small>{variant==='male'?'Masculino':'Feminino'}</small>}</div>)}</div><figcaption><strong>{reward.name}</strong><small>{reward.kind==='mount'?'Montaria':'Outfit · aparência básica'}</small>{reward.note&&<small>{reward.note}</small>}<a href={reward.source} target="_blank" rel="noreferrer">Fonte do sprite</a></figcaption></figure>)}</div>;
}
export function hasQuestCosmeticSprite(slug:string){return !!rewards[slug]?.length}
