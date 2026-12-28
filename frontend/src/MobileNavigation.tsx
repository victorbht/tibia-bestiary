import {LayoutDashboard,ShieldCheck,History,Users} from 'lucide-react';
import {Fragment,type CSSProperties} from 'react';
import QuickHuntButton from './QuickHuntButton';
import './mobileNavigation.css';
/** Handheld shortcuts use the same navigation and character context as the sidebar. */
export default function MobileNavigation({active,online,characterName,disabled=false,drawerOpen,onNavigate,onHunt}:{active:string;online:boolean;characterName?:string;disabled?:boolean;drawerOpen:boolean;onNavigate:(id:string)=>void;onHunt:()=>void}){
 const items=[{id:'dashboard',label:'Dashboard',Icon:LayoutDashboard},{id:'bestiary',label:'Bestiary',Icon:ShieldCheck},{id:'hunt-history',label:'Hunts',Icon:History},{id:'profiles',label:'Comunidade',Icon:Users}].filter(item=>online||item.id!=='profiles');
 const layout=items.flatMap((item,index)=>[...(index===2&&characterName?['.95fr']:[]),item.id==='profiles'?'1.35fr':item.id==='dashboard'?'1.15fr':'1fr']).join(' ');
 return <nav className="mobile-bottom-nav" aria-label="Navegação rápida" aria-hidden={drawerOpen||undefined} inert={drawerOpen} data-drawer-open={drawerOpen} style={{'--mobile-nav-layout':layout} as CSSProperties}><div className="mobile-bottom-inner">{items.map((item,index)=>{const current=active===item.id||item.id==='bestiary'&&active==='classes';return <Fragment key={item.id}>{index===2&&characterName&&<QuickHuntButton dock characterName={characterName} disabled={disabled} onClick={onHunt}/>}<button type="button" className="mobile-nav-destination" aria-label={item.label} aria-current={current?'page':undefined} disabled={item.id==='hunt-history'&&(!characterName||disabled)} title={item.id==='hunt-history'&&!characterName?'Selecione um personagem para ver suas hunts':item.label} onClick={()=>onNavigate(item.id)}><item.Icon size={21} aria-hidden="true"/><span>{item.label}</span></button></Fragment>})}</div></nav>;
}
