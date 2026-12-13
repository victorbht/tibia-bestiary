import {useState} from 'react';
import {ExternalLink,HelpCircle,Swords,Trophy} from 'lucide-react';
export type QuestEncountersData={reviewed_at:string;source_url:string;note:string;groups:{title:string;kind:'route'|'boss'|'conditional';condition:string;creatures:{name:string;image_url?:string|null}[]}[]};
const labels={route:'Percurso',boss:'Bosses',conditional:'Condicionais'};
function Encounter({name,image_url,kind}:{name:string;image_url?:string|null;kind:string}){
 const[failed,setFailed]=useState(false);const Icon=kind==='boss'?Trophy:Swords;
 return <li className="quest-encounter"><span className="quest-encounter-sprite" aria-hidden="true">{image_url&&!failed?<img src={image_url} alt="" loading="lazy" onError={()=>setFailed(true)}/>:<Icon size={23}/>}</span><span title={name}>{name}</span></li>
}
export default function QuestEncounters({data}:{data?:QuestEncountersData|null}){
 const[filter,setFilter]=useState('all');
 if(!data)return <p>Lista de encontros ainda não revisada para esta quest. Consulte a referência antes de planejar o percurso.</p>;
 const groups=data.groups.filter(g=>filter==='all'||g.kind===filter);
 return <div className="quest-encounters"><p>{data.note}</p><div className="quest-encounter-filters" role="group" aria-label="Tipos de encontro">{['all','route','boss','conditional'].filter(k=>k==='all'||data.groups.some(g=>g.kind===k)).map(k=><button type="button" key={k} aria-pressed={filter===k} onClick={()=>setFilter(k)}>{k==='all'?'Todos':labels[k as keyof typeof labels]}</button>)}</div>{groups.map(g=><section key={g.title} className="quest-encounter-group"><h5>{g.kind==='boss'?<Trophy size={14}/>:g.kind==='conditional'?<HelpCircle size={14}/>:<Swords size={14}/>}<span>{g.title}</span><small>{labels[g.kind]}</small></h5>{g.condition&&<p className="quest-encounter-condition">{g.condition}</p>}<ul>{g.creatures.map(c=><Encounter key={c.name} {...c} kind={g.kind}/>)}</ul></section>)}<footer><a href={data.source_url} target="_blank" rel="noreferrer">Consultar encontros na referência <ExternalLink size={12}/></a><small>Revisado em {data.reviewed_at.split('-').reverse().join('/')}</small></footer></div>
}
