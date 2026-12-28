import type {HuntImpactData} from './HuntImpact';
const n=(v:number)=>v.toLocaleString('pt-BR');
/** Displays the server's current impact; it never computes or applies a kill delta. */
export default function HuntPreviewProgress({change}:{change:HuntImpactData['changes'][number]}){
 const max=change.required;if(!(max>0))return null;
 const before=Math.min(max,Math.max(0,change.before)),after=Math.min(max,Math.max(0,change.after)),gain=Math.max(0,after-before);
 return <div className="hunt-preview-progress"><div className="hunt-preview-track" role="progressbar" aria-label={`Avanço previsto de ${change.name}`} aria-valuemin={0} aria-valuemax={max} aria-valuenow={after} aria-valuetext={`${n(before)} antes, ${n(gain)} de avanço, ${n(after)} de ${n(max)}`}><span className="before" style={{width:`${before/max*100}%`}}/><span className="gain" style={{width:`${gain/max*100}%`}}/></div><div><span>Antes <b>{n(before)}</b></span><strong>+{n(gain)} de avanço</strong><span>Após <b>{n(after)}/{n(max)}</b></span></div></div>;
}
