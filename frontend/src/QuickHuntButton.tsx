import{Plus,Swords}from'lucide-react';
export default function QuickHuntButton({characterName,disabled=false,onClick}:{characterName:string;disabled?:boolean;onClick:()=>void}){
 return <button id="quick-hunt-action" type="button" className="quick-hunt" disabled={disabled} onClick={onClick} aria-label={`Registrar hunt para ${characterName}`} title={`Registrar hunt · ${characterName}`}><span className="quick-hunt-icon" aria-hidden="true"><Swords size={23}/><Plus size={12}/></span><span className="quick-hunt-label"><strong>Registrar hunt</strong><small>{characterName}</small></span></button>;
}
