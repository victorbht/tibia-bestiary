import type {HuntImpactData} from './HuntImpact';
const n=(v:number)=>v.toLocaleString('pt-BR');
/** Displays the server's current impact; it never computes or applies a kill delta. */
export default function HuntPreviewProgress({change,compact=false}:{change:Pick<HuntImpactData['changes'][number],'name'|'before'|'after'|'added'|'required'>;compact?:boolean}){
 const max=change.required;if(!(max>0))return null;
 const actualBefore=Math.max(0,change.before),actualAfter=Math.max(0,change.after);
 const before=Math.min(max,actualBefore),after=Math.min(max,actualAfter),gain=Math.max(0,after-before);
 return <div className={`hunt-preview-progress${compact?" compact":""}`}><div className="hunt-preview-track" role="progressbar" aria-label={`Avanço previsto de ${change.name}`} aria-valuemin={0} aria-valuemax={max} aria-valuenow={after} aria-valuetext={`${n(actualBefore)} antes, ${n(change.added)} kills adicionadas, ${n(actualAfter)} no total; meta ${n(max)}, ${n(gain)} kills de avanço válido`}><span className="before" style={{width:`${before/max*100}%`}}/><span className="gain" style={{width:`${gain/max*100}%`}}/></div>{compact?<small className="hunt-kill-equation">{n(actualBefore)} + {n(change.added)} = <b>{n(actualAfter)}</b></small>:<div><span>Antes <b>{n(actualBefore)}</b></span><strong>+{n(gain)} de avanço</strong><span>Após <b>{n(actualAfter)}</b> · meta {n(max)}</span></div>}</div>;
}
