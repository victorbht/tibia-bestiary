import GroupedNumberInput from './GroupedNumberInput';
import { useEffect, useState } from 'react';
import { Check, RotateCcw } from 'lucide-react';
export default function MarketPriceEditor({ name, price, updatedAt, disabled, onSave }: { name:string; price?:number|null; updatedAt?:string|null; disabled?:boolean; onSave:(price:number|null)=>Promise<void> }) {
  const [draft,setDraft]=useState(price==null?'':String(price));
  const [busy,setBusy]=useState(false);const [error,setError]=useState('');const [notice,setNotice]=useState('');
  useEffect(()=>setDraft(price==null?'':String(price)),[price]);
  const value=draft.trim()===''?null:Number(draft);
  const valid=value===null||Number.isSafeInteger(value)&&value>=0&&value<=1e9;
  const changed=valid&&value!==(price??null);
  async function save(next:number|null){if(busy)return;setBusy(true);setError('');setNotice('');try{await onSave(next);setDraft(next==null?'':String(next));setNotice(next==null?'Valor removido':'Valor salvo');}catch(err){setError(err instanceof Error?err.message:'Não foi possível salvar o preço.');}finally{setBusy(false);}}
  return <div className="market-price-editor"><label><span>Market médio · gps/un.</span><GroupedNumberInput aria-label={`Valor médio de market de ${name}`} placeholder="Não informado" value={draft} disabled={disabled||busy} onChange={value=>{setDraft(value);setNotice('');}} /></label><div className="market-price-actions"><button type="button" className="small-button" aria-label={`Salvar valor médio de ${name}`} title="Salvar valor médio" disabled={disabled||busy||!changed} onClick={()=>void save(value)}><Check size={14}/>{busy?'Salvando…':'Salvar'}</button>{price!=null&&<button type="button" className="secondary small-button" aria-label={`Remover valor médio de ${name}`} title="Remover valor informado" disabled={disabled||busy} onClick={()=>void save(null)}><RotateCcw size={13}/></button>}</div>{!valid&&<small role="alert" className="form-error">Use um valor inteiro de 0 a 1.000.000.000.</small>}{error&&<small role="alert" className="form-error">{error}</small>}{notice&&<small role="status" className="market-price-notice">{notice}</small>}{updatedAt&&!notice&&<small className="market-price-date" title={new Date(updatedAt).toLocaleString('pt-BR')}>Atualizado em {new Date(updatedAt).toLocaleDateString('pt-BR')}</small>}</div>;
}
