import { useEffect, useRef, useState } from "react";
import { Award, Check, ShieldCheck, Sparkles, Swords, Target, Trophy } from "lucide-react";

export type HuntImpactData = {
  duplicate: boolean; valid_kills: number; charm_points: number; boss_points: number; completed: number;
  changes: { id: number; name: string; catalog: string; before: number; after: number; added: number; required: number; valid_kills: number; points: number; newly_completed: boolean }[];
  badges: { id: string; title: string; tier: string; secret?: boolean }[];
  challenges: { id: number; title: string; metric: string; target: number; hidden: boolean; before?: number; after?: number; added?: number }[];
};
const number = (value: number) => value.toLocaleString("pt-BR");

function ImpactBar({ before, after, target, animate, name }: { before: number; after: number; target: number; animate: boolean; name: string }) {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [filled, setFilled] = useState(!animate || reduced);
  useEffect(() => {
    if (!animate || reduced) { setFilled(true); return; }
    let frame2 = 0;
    const frame1 = requestAnimationFrame(() => { frame2 = requestAnimationFrame(() => setFilled(true)); });
    return () => { cancelAnimationFrame(frame1); cancelAnimationFrame(frame2); };
  }, [animate, reduced]);
  const max = Math.max(1, target);
  const value = Math.min(max, Math.max(0, filled ? after : before));
  const base=Math.min(max,Math.max(0,before));
  return <div className={`hunt-impact-bar ${animate ? "animated" : ""}`} role="progressbar" aria-label={name} aria-valuemin={0} aria-valuemax={max} aria-valuenow={Math.min(max, Math.max(0, after))}><span className="hunt-impact-existing" style={{width:`${base/max*100}%`}}/><span className="hunt-impact-added" style={{width:`${Math.max(0,value-base)/max*100}%`}}/></div>;
}

export default function HuntImpact({ data, confirmed = false }: { data: HuntImpactData; confirmed?: boolean }) {
  const root = useRef<HTMLElement>(null);
  useEffect(() => { if (confirmed) root.current?.closest<HTMLElement>(".dialog")?.scrollTo({ top: 0 }); }, [confirmed]);
  const [expanded, setExpanded] = useState(false);
  const changed = data.changes.filter(c => c.added > 0);
  return <section ref={root} className={`hunt-impact ${confirmed ? "confirmed" : ""}`} aria-label={confirmed ? "Resultado da hunt" : "Impacto previsto da hunt"}>
    <div className="hunt-impact-heading"><span>{confirmed ? <Check size={24} /> : <Target size={24} />}</span><div><h3>{confirmed ? "Hunt registrada!" : "O que esta hunt vai avançar"}</h3><p>{confirmed ? "Confira as conquistas desta sessão." : "Estimativa com as quantidades editadas, descontando sobreposições e excedentes."}</p></div></div>
    {data.duplicate && <p role="alert" className="form-error">Esta versão da hunt já foi importada. Nenhum avanço será aplicado novamente.</p>}
    <div className="hunt-impact-metrics">{[{ icon:Swords, value:data.valid_kills, label:"kills válidas" },{ icon:ShieldCheck, value:data.completed, label:"criaturas completadas" },{ icon:Sparkles, value:data.charm_points, label:"Charm Points" },{ icon:Trophy, value:data.boss_points, label:"Boss Points" }].map(item => <div key={item.label}><item.icon size={18} /><strong>+{number(item.value)}</strong><span>{item.label}</span></div>)}</div>
    <div className="hunt-impact-progress">{(expanded ? changed : changed.slice(0, 6)).map(c => <article key={`${c.catalog}:${c.id}`} className={c.newly_completed ? "completed" : ""}><div><strong>{c.name}</strong><span>+{number(c.added)} kills{c.points > 0 ? ` · +${number(c.points)} ${c.catalog === "bestiary" ? "CP" : "Boss Points"}` : ""}</span></div><ImpactBar before={c.before} after={c.after} target={c.required} animate={confirmed} name={`Progresso de ${c.name}`} /><small>{number(c.before)} → {number(c.after)} / {number(c.required)}{c.newly_completed ? (confirmed ? " · Completo!" : " · Vai completar") : c.catalog === "bestiary" && !c.valid_kills ? " · Bestiary já completo" : ""}</small></article>)}</div>
    {changed.length > 6 && <button className="small-button" aria-expanded={expanded} onClick={() => setExpanded(value => !value)}>{expanded ? "Mostrar menos criaturas" : `Ver progresso das ${changed.length} criaturas`}</button>}
    {!!data.challenges.length && <section className="hunt-impact-challenges"><h4><Target size={17} /> {confirmed ? "Avanço nos desafios" : "Contribuição prevista nos desafios"}</h4>{data.challenges.map(c => <article key={c.id}><strong>{c.title}</strong>{c.hidden ? <p>Personagem privado: sua contribuição não aparece no ranking público.</p> : <><span>+{number(c.added ?? 0)} {c.metric === "valid_kills" ? "kills válidas" : "kills totais"}</span><ImpactBar before={c.before ?? 0} after={c.after ?? 0} target={c.target || Math.max(c.after ?? 0, 1)} animate={confirmed} name={`Placar no desafio ${c.title}`} /><small>{number(c.before ?? 0)} → {number(c.after ?? 0)}{c.target ? ` / meta de ${number(c.target)}` : " no placar"}{c.target && (c.before ?? 0) < c.target && (c.after ?? 0) >= c.target ? (confirmed ? " · Meta atingida!" : " · Vai atingir a meta") : ""}</small></>}</article>)}{!confirmed && <p className="comparison-note">O prazo e a participação serão verificados novamente ao confirmar.</p>}</section>}
    <section className="hunt-impact-badges"><h4><Award size={17} /> {confirmed ? "Badges desbloqueados" : "Badges previstos"}</h4>{data.badges.length ? <div>{data.badges.map(b => <span key={b.id}><Award size={18} /><strong>{b.title}</strong><small>{b.secret ? "Conquista secreta revelada!" : b.tier}</small></span>)}</div> : <p className="comparison-note">Nenhum novo badge nesta hunt. O avanço continua contando para os próximos marcos.</p>}</section>
    {!confirmed && <p className="comparison-note">Nada foi aplicado ainda. Se o progresso mudar em outra sessão, o resultado pode variar na confirmação. Kills comuns não registram Echo Warden automaticamente.</p>}
  </section>;
}
