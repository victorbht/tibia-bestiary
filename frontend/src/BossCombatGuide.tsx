import {AlertTriangle,CheckCircle2,ExternalLink,HelpCircle,ListOrdered,Swords} from 'lucide-react';
import './bossCombatGuide.css';

export type CombatGuide={mechanics_status:'mechanics'|'direct'|'unverified';coverage:'reviewed'|'reference_only'|'missing';summary:string;steps:{title:string;description:string}[];warnings:string[];sources:{label:string;url:string}[];reviewed_at:string|null;reference_strategy?:string|null;scope?:'key_mechanics'};

function useful(value:string|null|undefined){
 const text=value?.trim();
 return text&&!/^(unknown|desconhecid[oa]|none|nenhum[ae]?|\?)[.!]?$/i.test(text)&&!/^(see|consulte|veja)\s+.{0,100}quest\.?$/i.test(text)?text:null;
}
export default function BossCombatGuide({guide,legacyText,sourceUrl,original=false}:{guide?:CombatGuide;legacyText?:string|null;sourceUrl?:string|null;original?:boolean}){
 const reviewed=guide?.coverage==='reviewed',direct=reviewed&&guide.mechanics_status==='direct';
 const reference=useful(guide?guide.reference_strategy:legacyText);
 if(original)return <p className="boss-combat-original">{useful(legacyText)||'A referência original não fornece uma estratégia útil para este encontro.'}</p>;
 const Icon=direct?Swords:reviewed?ListOrdered:HelpCircle;
 const label=direct?'Combate direto':reviewed?'Mecânica descrita':reference?'Estratégia de referência':'Mecânica não verificada';
 return <div className="boss-combat-guide" data-coverage={guide?.coverage??(reference?'reference_only':'missing')}>
  <span className={`boss-combat-status ${reviewed?direct?'direct':'mechanics':'unverified'}`}><Icon size={15}/>{label}</span>
  {reviewed?<>
   <p className="boss-combat-summary">{guide.summary}</p>
   {guide.scope==='key_mechanics'&&<p className="boss-combat-scope">Mecânicas principais resumidas. Consulte o guia completo para organizar funções, tempos e variantes do encontro.</p>}
   <ol className="boss-combat-steps" aria-label="Passos do combate">{guide.steps.map((step,i)=><li key={i}><strong>{step.title}</strong><p>{step.description}</p></li>)}</ol>
   {!!guide.warnings.length&&<aside className="boss-combat-warnings" aria-label="Cuidados no combate"><strong><AlertTriangle size={16}/> Atenção</strong><ul>{guide.warnings.map(warning=><li key={warning}>{warning}</li>)}</ul></aside>}
   <footer className="boss-combat-sources"><small><CheckCircle2 size={13}/> Revisado em {guide.reviewed_at?.split('-').reverse().join('/')}</small>{guide.sources.map(source=><a key={source.url} href={source.url} target="_blank" rel="noreferrer">{source.label}<ExternalLink size={12}/></a>)}</footer>
  </>:<>
   {reference&&<p className="boss-combat-original">{reference}</p>}
   <p className="boss-combat-unverified">{reference?'Os detalhes de mecânica deste texto ainda não foram revisados.':'Ainda não há uma estratégia verificada para este encontro.'} Não assuma que o boss não tenha mecânica.</p>
   {sourceUrl&&<a href={sourceUrl} target="_blank" rel="noreferrer">Consultar referência do boss<ExternalLink size={12}/></a>}
  </>}
 </div>;
}
