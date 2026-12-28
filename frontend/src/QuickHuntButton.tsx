import{Plus,Swords}from'lucide-react';
export default function QuickHuntButton({characterName,disabled=false,onClick,dock=false}:{characterName:string;disabled?:boolean;onClick:()=>void;dock?:boolean}){
 return <button id={dock?"mobile-quick-hunt-action":"quick-hunt-action"} type="button" className={dock?"mobile-register-hunt":"quick-hunt"} disabled={disabled} onClick={onClick} aria-label={`Registrar hunt para ${characterName}`} title={`Registrar hunt · ${characterName}`}>{dock?<><Plus size={24} aria-hidden="true"/><span>Registrar</span></>:<><span className="quick-hunt-icon" aria-hidden="true"><Swords size={23}/><Plus size={12}/></span><span className="quick-hunt-label"><strong>Registrar hunt</strong><small>{characterName}</small></span></>}</button>;
}
