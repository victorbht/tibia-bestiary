import{Sparkles}from'lucide-react';
import{imbuementIcons}from'./imbuementIcons';
export default function ImbuementIcon({name,tier,large=false}:{name:string;tier?:number;large?:boolean}){
 const icon=imbuementIcons[name];
 return <span className={`imbue-game-icon ${large?'large':''}`} aria-hidden="true">{icon?<img src={icon.src} alt="" draggable={false}/>:<Sparkles size={22}/>} {tier!==undefined&&<span className="imbue-icon-tier">{['I','II','III'][tier]}</span>}</span>;
}
