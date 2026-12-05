import { useState } from 'react';
import { Swords } from 'lucide-react';
import { loadingCreatures } from './creatureLoadingSprites';

type Sprite = {name:string;image_url?:string|null};
export default function CreatureLoading({creatures=loadingCreatures,label='Carregando…',compact=false}:{creatures?:Sprite[];label?:string;compact?:boolean}) {
 const [creature]=useState(()=>{const choices=creatures.filter(item=>item.image_url);return choices.length?choices[Math.floor(Math.random()*choices.length)]:null});
 const [failed,setFailed]=useState(false);
 return <span className={`creature-loading ${compact ? 'compact' : ''}`} role="status" aria-live="polite">
  <span className="creature-loading-scene" aria-hidden="true">
   {creature&&!failed&&<img className="creature-loading-sprite" src={creature.image_url!} alt="" onError={()=>setFailed(true)}/>}
   <Swords className={creature&&!failed?'creature-loading-fallback motion-fallback':'creature-loading-fallback'} size={32}/>
   <span className="creature-loading-shadow"/>
  </span>
  <strong>{label}</strong>{creature&&!failed&&!compact&&<small>{creature.name} está acompanhando sua jornada</small>}
  <span className="creature-loading-dots" aria-hidden="true"><i/><i/><i/></span>
 </span>;
}
