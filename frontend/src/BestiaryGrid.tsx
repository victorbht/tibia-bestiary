import type { ReactNode } from 'react';
import { Check, Gem, Ghost, Pencil, Sparkles, Star } from 'lucide-react';
export type GridCreature = {
  creature_id:number; name:string; image_url?:string|null; bestiary_class?:string|null; difficulty?:string|null;
  kills:number; kills_required:number; remaining_kills:number; progress_percent:number; completed:boolean;
  current_stage?:number; stage_1_kills?:number; stage_2_kills?:number; stage_3_kills?:number;
  charm_points:number; animus_mastery?:boolean; animus_xp_bonus?:number; echo_warden_completed?:boolean; echo_warden_charm_points?:number;
};
const number=(value:number)=>value.toLocaleString('pt-BR');
export default function BestiaryGrid({rows,avatar,progress,onPlan,onEdit,onFavorite,favoriteIds,favoriteBusy,canFavorite,echoPoints}:{
  rows:GridCreature[];avatar:(item:GridCreature)=>ReactNode;progress:(item:GridCreature)=>ReactNode;
  onPlan:(item:GridCreature)=>void;onEdit:(item:GridCreature)=>void;onFavorite:(item:GridCreature)=>void;
  favoriteIds:ReadonlySet<number>;favoriteBusy:number|null;canFavorite:boolean;echoPoints:(item:GridCreature)=>number;
}){
  if(!rows.length)return <div className="bestiary-grid-empty"><Ghost size={30}/><h3>Nenhuma criatura encontrada</h3><p>Experimente ajustar a busca ou os filtros.</p></div>;
  return <div className="bestiary-icon-grid" role="list" aria-label="Criaturas do Bestiary em ícones">{rows.map(item=>{
    const saved=favoriteIds.has(item.creature_id);
    const stage=item.current_stage??[item.stage_1_kills,item.stage_2_kills,item.stage_3_kills||item.kills_required].filter(value=>value&&item.kills>=value).length;
    const state=item.completed?'complete':item.kills>0?'in-progress':'not-started';
    const echo=!!item.echo_warden_completed;
    const points=item.echo_warden_charm_points??echoPoints(item);
    return <article role="listitem" key={item.creature_id} className={`bestiary-icon-card ${state}`}>
      <div className="bestiary-icon-tools"><button type="button" className={`bestiary-icon-star ${saved?'saved':''}`} disabled={!canFavorite||favoriteBusy!==null} aria-pressed={saved} aria-label={`${saved?'Remover':'Adicionar'} ${item.name} ${saved?'dos':'aos'} objetivos`} title={canFavorite?(saved?'Remover dos objetivos':'Adicionar aos objetivos'):'Selecione um personagem para salvar objetivos'} onClick={()=>onFavorite(item)}><Star size={15} fill={saved?'currentColor':'none'}/></button>
        <button type="button" className={`bestiary-icon-echo ${echo?'done':'pending'}`} onClick={()=>onEdit(item)} aria-label={`Echo Warden de ${item.name}: ${echo?'conquistado':'pendente'}. ${points} Charm Points extras. Editar registro.`} title={`Echo Warden ${echo?'conquistado':'pendente'} · +${points} CP · Clique para editar`}><Ghost size={15}/>{echo?<Check size={10}/>:<span>—</span>}</button>
        <button type="button" className={`bestiary-icon-animus ${item.animus_mastery?'done':'pending'}`} onClick={()=>onEdit(item)} aria-label={`Animus Mastery de ${item.name}: ${item.animus_mastery?'conquistado':'pendente'}. Editar registro.`} title={`Animus Mastery ${item.animus_mastery?`conquistado · +${number(item.animus_xp_bonus??2)}% XP`:'pendente'} · Clique para editar`}><Gem size={15}/>{item.animus_mastery?<Check size={10}/>:<span>—</span>}</button>
      </div>
      <button type="button" className="bestiary-icon-main" onClick={()=>onPlan(item)} aria-label={`Ver hunts sugeridas de ${item.name}. ${number(item.kills)} de ${number(item.kills_required)} kills. ${item.completed?'Bestiary completo':`Faltam ${number(item.remaining_kills)} kills`}.`} title={`${item.name} · ${item.bestiary_class||'Classe não informada'} · ${item.difficulty||'Dificuldade não informada'}`}>
        <span className="bestiary-icon-sprite">{avatar(item)}</span><strong className="bestiary-icon-name">{item.name}</strong>
        <span className={`bestiary-icon-status ${state}`}>{item.completed?<><Check size={11}/> Completo</>:item.kills>0?'Em andamento':'Não iniciado'}</span>
        <span className="bestiary-icon-progress">{progress(item)}</span><span className="bestiary-icon-kills">{number(item.kills)} <span>/ {number(item.kills_required)}</span></span>
        <span className="bestiary-icon-stage">{item.completed?'3/3 estágios':`Estágio ${stage}/3 · faltam ${number(item.remaining_kills)}`}</span>
      </button>
      <div className="bestiary-icon-footer"><span title={`Recompensa do Bestiary: ${item.charm_points} CP${echo?` · Echo Warden: +${points} CP`:''}`}><Sparkles size={12}/>{item.charm_points} CP{echo&&<small> +{points}</small>}</span><button type="button" onClick={()=>onEdit(item)} aria-label={`Atualizar kills, Echo Warden e Animus Mastery de ${item.name}`} title="Atualizar kills, Echo Warden e Animus Mastery"><Pencil size={12}/><span>Editar</span></button></div>
    </article>;
  })}</div>;
}
