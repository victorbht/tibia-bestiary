import {useState} from 'react';
import {ChevronRight,Coins} from 'lucide-react';
import type {CharacterSummary} from './characterSummary.mjs';
import VocationIcon from './VocationIcon';
import {rashidSprite} from './rashidSprite';
import {rashidCityArt} from './rashidCityArt';
import useDailyRashid,{type RashidReference} from './useDailyRashid';
import './dashboardHero.css';
export default function DashboardHero({character,load,onLocation,onProfile}:{character:Pick<CharacterSummary,'name'|'level'|'world'|'vocation'>;load:()=>Promise<RashidReference>;onLocation:()=>void;onProfile?:()=>void}){
 const{data,current,error}=useDailyRashid(load),[failedArt,setFailedArt]=useState(''),[spriteFailed,setSpriteFailed]=useState(false);
 const city=current?data!.city:null,art=rashidCityArt(city);
 return <section className="dashboard-hero" aria-label={`Resumo de ${character.name}`} data-city={city??''}>
 {art&&failedArt!==art&&<img className="dashboard-hero-art" src={art} alt="" aria-hidden="true" width={1280} height={426} fetchPriority="high" decoding="async" onError={()=>setFailedArt(art)}/>}
 <div className="dashboard-hero-shade" aria-hidden="true"/>
 <div className="dashboard-hero-copy"><span className="dashboard-hero-vocation"><VocationIcon vocation={character.vocation} showLabel/></span>
 {onProfile?<button type="button" className="dashboard-hero-name" aria-label={`Abrir perfil de ${character.name}`} onClick={onProfile}>{character.name}</button>:<h2 className="dashboard-hero-name">{character.name}</h2>}
 <p className="dashboard-hero-character">{character.level>0?`Nível ${character.level}`:'Nível não informado'}{character.world?` · ${character.world}`:''}</p>
 <button type="button" className="dashboard-hero-rashid" aria-label={city?`Ver localização de Rashid em ${city}`:'Consultar localização de Rashid'} onClick={onLocation}>
 <span className="dashboard-hero-rashid-sprite">{spriteFailed?<Coins size={34} aria-hidden="true"/>:<img src={rashidSprite} alt="" aria-hidden="true" width={35} height={38} onError={()=>setSpriteFailed(true)}/>}</span>
 <span className="dashboard-hero-rashid-copy"><strong>{city??(error?'Localização a confirmar':'Consultando…')}</strong></span><ChevronRight size={16} aria-hidden="true"/>
 </button></div></section>;
}
