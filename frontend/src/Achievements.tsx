import { useEffect, useState } from "react";
import { Award, Check, Ghost, LockKeyhole, ScrollText, ShieldCheck, Swords, Trophy } from "lucide-react";

type Badge = { id: string; family: string; title: string; tier: string; level: number; label: string; target: number; current: number; unlocked: boolean; percent: number };
type Data = { items: Badge[]; unlocked: number; total: number };
type Api = (path: string) => Promise<any>;
const number = (value: number) => value.toLocaleString("pt-BR");
const icons: Record<string, typeof Award> = { valid_kills: Swords, completed: ShieldCheck, echo: Ghost, bosses: Trophy, hunts: ScrollText };
const families = { valid_kills: "Kills válidas", completed: "Bestiary", echo: "Echo Wardens", bosses: "Bosstiary", hunts: "Hunts" };

function useAchievements(api: Api, revision?: unknown) {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let stopped = false;
    setError(false);
    void api("/online/achievements").then(value => { if (!stopped) setData(value); }).catch(() => { if (!stopped) setError(true); });
    return () => { stopped = true; };
  }, [api, revision, retry]);
  return { data, error, reload: () => setRetry(value => value + 1) };
}

function BadgeIcon({ badge }: { badge: Badge }) {
  const Icon = icons[badge.family] || Award;
  return <span className={`achievement-medal level-${badge.level} ${badge.unlocked ? "unlocked" : "locked"}`}><Icon size={28} strokeWidth={1.7} />{badge.unlocked ? <Check className="achievement-state" size={14} /> : <LockKeyhole className="achievement-state" size={14} />}</span>;
}

export function AchievementsPreview({ api, revision, onOpen }: { api: Api; revision: unknown; onOpen: () => void }) {
  const { data, error } = useAchievements(api, revision);
  const next = data?.items.filter(item => !item.unlocked && !data.items.some(other => other.family === item.family && !other.unlocked && other.target < item.target)).sort((a, b) => b.percent - a.percent).slice(0, 3) ?? [];
  return <section className="home-card achievements-preview" aria-label="Conquistas da conta"><div className="home-card-heading"><div><p className="eyebrow">Marcos da sua jornada</p><h3><Award size={19} /> Suas conquistas</h3></div><button className="home-text-button" onClick={onOpen}>Ver badges <Award size={16} /></button></div>
    <p className="achievement-preview-count">{error ? "Abra suas conquistas para tentar novamente." : data ? <><strong>{data.unlocked}</strong> de {data.total} badges desbloqueados</> : "Carregando conquistas…"}</p>
    <div className="achievement-next">{next.map(badge => <button key={badge.id} onClick={onOpen}><BadgeIcon badge={badge} /><span><strong>{badge.title} · {badge.tier}</strong><small>{number(badge.current)} / {number(badge.target)} · {badge.label}</small><progress max={100} value={badge.percent} aria-label={`Progresso de ${badge.title} ${badge.tier}`} /></span></button>)}</div>
    {data && !next.length && <p>Todas as conquistas disponíveis foram desbloqueadas!</p>}
  </section>;
}

export function AchievementsPanel({ api }: { api: Api }) {
  const { data, error, reload } = useAchievements(api);
  const [filter, setFilter] = useState("all");
  const [family, setFamily] = useState("all");
  const items = data?.items.filter(item => (family === "all" || item.family === family) && (filter === "all" || filter === "unlocked" && item.unlocked || filter === "locked" && !item.unlocked)) ?? [];
  return <section className="achievements-panel" aria-label="Badges do usuário">
    <p className="comparison-note">Conquistas da sua conta, considerando o melhor progresso de cada espécie entre seus personagens. Espécies e hunts idênticas não são somadas novamente.</p>
    {error && <p role="alert" className="online-alert error">Não foi possível carregar suas conquistas. <button className="online-link" onClick={reload}>Tentar novamente</button></p>}
    {!data && !error && <p role="status">Carregando conquistas…</p>}
    {data && <>
      <div className="achievement-summary"><Award size={38} /><div><strong>{data.unlocked}<small> / {data.total}</small></strong><span>badges desbloqueados</span></div><progress max={data.total} value={data.unlocked} aria-label="Total de badges desbloqueados" /></div>
      <div className="achievement-filters"><label>Exibir<select aria-label="Filtrar badges" value={filter} onChange={e => setFilter(e.target.value)}><option value="all">Todos os badges</option><option value="unlocked">Desbloqueados</option><option value="locked">A conquistar</option></select></label><label>Categoria<select aria-label="Categoria dos badges" value={family} onChange={e => setFamily(e.target.value)}><option value="all">Todas as categorias</option>{Object.entries(families).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label><button className="online-secondary" onClick={reload}>Atualizar</button></div>
      <div className="achievement-grid">{items.map(badge => <article key={badge.id} className={`achievement-card ${badge.unlocked ? "unlocked" : "locked"}`}><BadgeIcon badge={badge} /><div className="achievement-card-content"><span className={`achievement-tier level-${badge.level}`}>{badge.tier}</span><h3>{badge.title}</h3><p>{number(badge.target)} · {badge.label}</p><strong className="achievement-card-status">{badge.unlocked ? <><Check size={14} /> Desbloqueado</> : <><LockKeyhole size={13} /> Faltam {number(badge.target - badge.current)}</>}</strong><progress max={100} value={badge.percent} aria-label={`Progresso de ${badge.title} ${badge.tier}`} /><small>{number(Math.min(badge.current, badge.target))} / {number(badge.target)}</small></div></article>)}</div>
      {!items.length && <p className="online-empty">Nenhum badge para estes filtros. Continue sua jornada para desbloquear os próximos.</p>}
      <p className="comparison-note">Badges são marcos visuais do progresso atual, sem alterar Charm Points. Dados offline importados também contam. Correções ou exclusões podem bloquear novamente uma conquista. Suas conquistas de conta ficam visíveis apenas para você.</p>
    </>}
  </section>;
}
