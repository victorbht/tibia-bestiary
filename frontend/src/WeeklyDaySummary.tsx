import {ArrowUpRight,Coins,History,Swords,TrendingUp} from 'lucide-react';
import Dialog from './Dialog';
import type{WeekDaySummary}from'./summaryCharts.mjs';
import './weeklyDaySummary.css';
const options={valid_kills:{label:'Kills válidas',Icon:Swords},xp_gain:{label:'XP total',Icon:TrendingUp},profit:{label:'Profit',Icon:Coins}};
export default function WeeklyDaySummary({data,onClose,onHistory}:{data:WeekDaySummary;onClose:()=>void;onHistory:()=>void}){
 return <Dialog title={`Resumo de ${data.dateLabel}`} className="weekly-day-dialog" onClose={onClose} footer={<button type="button" className="primary-action weekly-day-history" disabled={!data.hunts||!data.since||!data.until} onClick={onHistory}><History size={16}/> Ver hunts desse dia <ArrowUpRight size={15}/></button>}>
 <p className="weekly-day-context">{data.label}{data.today?' · hoje':''}{data.cutoff?` · até ${data.cutoff}`:''}</p>
 <div className="weekly-day-metrics">{data.cells.map(cell=>{const{label,Icon}=options[cell.key];return <div key={cell.key} className={cell.key==='profit'&&cell.value!==null&&cell.value<0?'is-loss':''}><span><Icon size={17}/>{label}</span><strong>{cell.value===null?'—':cell.value.toLocaleString('pt-BR')}{cell.value!==null&&cell.key==='profit'&&<small> gp</small>}{cell.value!==null&&!cell.known&&<small> +</small>}</strong><small>{cell.value===null?'Não informado':!cell.known?'Total parcial':'Confirmado'}</small></div>})}<div><span><History size={17}/>Hunts</span><strong>{data.hunts.toLocaleString('pt-BR')}</strong><small>{data.hunts===1?'Importação':'Importações'}</small></div></div>
 <p className="weekly-day-note">{!data.hunts?'Nenhuma hunt importada neste dia.':'Pela data de importação, no fuso do gráfico.'}{data.cells.some(cell=>!cell.known)&&' Há hunts sem dados completos.'}</p>
 </Dialog>;
}
