import{useEffect,useState}from'react';
import{LayoutDashboard,ShieldCheck,BarChart3,Trophy,Star,Swords,Upload,History,Target,PawPrint,Archive,Sparkles,Clock,Users,User,Download,RotateCcw,Database,Settings,UserPlus,Search,ChevronDown,X,CircleHelp,Calculator,BookOpen,Map,Mail}from'lucide-react';
import type{LucideIcon}from'lucide-react';
import{menuSurfaces,normalizeMenuText,type NavItem}from'./navigation';
const icons:Record<string,LucideIcon>={shield:ShieldCheck,chart:BarChart3,trophy:Trophy,star:Star,swords:Swords,upload:Upload,history:History,target:Target,paw:PawPrint,archive:Archive,sparkles:Sparkles,clock:Clock,users:Users,user:User,download:Download,undo:RotateCcw,database:Database,settings:Settings,userplus:UserPlus,help:CircleHelp,calculator:Calculator,book:BookOpen,map:Map,mail:Mail};
export default function TrackerNavigation({online,admin,hasCharacter,active,onNavigate,collapsed,onExpand,syncing}:{online:boolean;admin:boolean;hasCharacter:boolean;active:string;onNavigate:(id:string)=>void;collapsed:boolean;onExpand:()=>void;syncing:boolean}){
 const[open,setOpen]=useState(''),[query,setQuery]=useState('');
 const[desktop,setDesktop]=useState(()=>window.matchMedia('(min-width:1051px)').matches);
 useEffect(()=>{const media=window.matchMedia('(min-width:1051px)');const change=()=>setDesktop(media.matches);media.addEventListener('change',change);return()=>media.removeEventListener('change',change)},[]);
 const compact=collapsed&&desktop,{primary,groups,utility}=menuSurfaces(online,admin,query),homeMatches=!query||normalizeMenuText('Dashboard início resumo').includes(normalizeMenuText(query));
 useEffect(()=>{const group=menuSurfaces(online,admin).groups.find(group=>group.items.some(item=>item.id===active));setOpen(group?.id??'')},[active,online,admin]);
 function choose(id:string){setQuery('');onNavigate(id)}
 function itemButton(item:NavItem){const Icon=icons[item.icon];const label=item.id==='profiles'&&!query?'Comunidade':item.label;return <button type="button" key={item.id} title={label} data-label={label} aria-label={label} aria-current={active===item.id?'page':undefined} disabled={!!item.needsCharacter&&!hasCharacter||item.id==='sync'&&syncing} onClick={()=>choose(item.id)}><Icon size={18}/><span className="sidebar-action-label">{item.id==='sync'&&syncing?'Sincronizando…':label}</span></button>}
 return <nav className="tracker-tree" aria-label="Navegação principal">
 <div className="tree-search"><Search size={16}/><input type="search" aria-label="Buscar função no menu" placeholder="O que você quer fazer?" value={query} onChange={event=>setQuery(event.target.value)}/>{query&&<button type="button" aria-label="Limpar busca do menu" onClick={()=>setQuery('')}><X size={15}/></button>}</div>
 <div className="tree-primary">{homeMatches&&<button type="button" className="tree-home" data-label="Dashboard" title="Dashboard" aria-label="Dashboard" aria-current={active==='dashboard'?'page':undefined} onClick={()=>choose('dashboard')}><LayoutDashboard size={19}/><span className="sidebar-action-label">Dashboard</span></button>}{primary.map(itemButton)}</div>
 {!query&&groups.length>0&&<p className="tree-section-label">Explorar</p>}
 {groups.map(group=>{const Icon=icons[group.icon];const expanded=!!query||open===group.id;const selected=group.items.some(item=>item.id===active);return <div className={`tree-group ${selected?'selected':''}`} key={group.id}><button type="button" className="tree-group-trigger" title={group.label} aria-label={group.label} data-label={group.label} aria-expanded={expanded&&!compact} aria-controls={`nav-${group.id}`} onClick={()=>{if(compact){onExpand();setOpen(group.id)}else setOpen(expanded?'':group.id)}}><Icon size={19}/><span className="sidebar-action-label">{group.label}</span><ChevronDown size={14} className={`tree-chevron ${expanded?'open':''}`}/></button>
 {expanded&&!compact&&<div id={`nav-${group.id}`} className="tree-children">{group.items.map(itemButton)}</div>}</div>})}
 {!groups.length&&!primary.length&&!homeMatches&&<p className="tree-no-results" role="status">Nenhuma função encontrada. Tente “hunt”, “itens” ou “stamina”.</p>}
 {!!utility.length&&<div className="tree-utility">{utility.map(itemButton)}</div>}
 </nav>
}
