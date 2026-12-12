import {useEffect,useState} from 'react';
import CreatureLoading from './CreatureLoading';
import ReconnectButton from './ReconnectButton';
export default function SystemLoading({error}:{error?:string}){
 const[slow,setSlow]=useState(false);
 useEffect(()=>{const timer=setTimeout(()=>setSlow(true),12000);return()=>clearTimeout(timer)},[]);
 return <main className="boot-screen"><span className="boot-brand">TIBIA TRACKER</span><CreatureLoading label="Preparando sua jornada…"/><div className="boot-meter" aria-hidden="true"><i/></div><p>{error||'Carregando o mundo das suas conquistas.'}</p>{(error||slow)&&<><small>O primeiro acesso pode levar um pouco mais de tempo.</small><ReconnectButton/></>}</main>
}
