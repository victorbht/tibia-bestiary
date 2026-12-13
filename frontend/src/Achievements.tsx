import CreatureLoading from "./CreatureLoading";
import { useEffect, useState } from "react";
import { Award, Check, LockKeyhole, Sparkles } from "lucide-react";
import BadgeIcon from "./BadgeMedal";

type Badge = { id: string; family: string; title: string; tier: string; level: number; label: string; target: number; current: number; unlocked: boolean; percent: number; secret?: boolean };
type Data = { items: Badge[]; unlocked: number; total: number; secret_locked?: number; secret_unlocked?: number };
type Api = (path: string) => Promise<any>;
const number = (value: number) => value.toLocaleString("pt-BR");
const families = { market_quotes: "Mercado · contribuições", market_days: "Mercado · participação", market_assets: "Mercado · ativos", community: "Comunidade", valid_kills: "Kills válidas", completed: "Bestiary", echo: "Echo Wardens", bosses: "Bosstiary", hunts: "Hunts",
  explored: "Exploração", classes: "Classes", charm: "Charm Points", boss_points: "Boss Points", streak: "Sequência diária", animus: "Animus Mastery", accesses: "Acessos", quests: "Quests", secret: "Conquistas secretas" };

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
  useEffect(() => {
    const saved = () => setRetry(value => value + 1);
    window.addEventListener("tracker:progress-saved", saved);
    return () => window.removeEventListener("tracker:progress-saved", saved);
  }, []);
  return { data, error, reload: () => setRetry(value => value + 1) };
}


export function AchievementsPreview({ api, revision, onOpen }: { api: Api; revision: unknown; onOpen: () => void }) {
  const { data, error } = useAchievements(api, revision);
  const next = data?.items.filter(item => !item.unlocked && !data.items.some(other => other.family === item.family && (item.family !== "community" || other.id === item.id) && !other.unlocked && other.target < item.target)).sort((a, b) => b.percent - a.percent).slice(0, 3) ?? [];
  return <section className="home-card achievements-preview" aria-label="Conquistas da conta"><div className="home-card-heading"><div><p className="eyebrow">Marcos da sua jornada</p><h3><Award size={19} /> Suas conquistas</h3></div><button className="home-text-button" onClick={onOpen}>Ver badges <Award size={16} /></button></div>
    <p className="achievement-preview-count">{error ? "Abra suas conquistas para tentar novamente." : data ? <><strong>{data.unlocked}</strong> de {data.total} badges desbloqueados</> : <CreatureLoading compact label="Carregando conquistas…" />}</p>
    <div className="achievement-next">{next.map(badge => <button key={badge.id} onClick={onOpen}><BadgeIcon badge={badge} /><span><strong>{badge.title} · {badge.tier}</strong><small>{number(badge.current)} / {number(badge.target)} · {badge.label}</small><progress max={100} value={badge.percent} aria-label={`Progresso de ${badge.title} ${badge.tier}`} /></span></button>)}</div>
    {!!data?.secret_locked && <p className="achievement-secret-hint"><LockKeyhole size={14} /> {data.secret_locked} conquistas secretas aguardam sua descoberta.</p>}
    {data && !next.length && <p>{data.secret_locked ? "Todos os marcos visíveis foram desbloqueados. Ainda há segredos para descobrir." : "Todas as conquistas disponíveis foram desbloqueadas!"}</p>}
  </section>;
}

export function AchievementsPanel({ api }: { api: Api }) {
  const { data, error, reload } = useAchievements(api);
  const [filter, setFilter] = useState("all");
  const [family, setFamily] = useState("all");
  const items = data?.items.filter(item => (family === "all" || item.family === family) && (filter === "all" || filter === "unlocked" && item.unlocked || filter === "locked" && !item.unlocked)) ?? [];
  const showSecrets = !!data?.secret_locked && filter !== "unlocked" && (family === "all" || family === "secret");
  return <section className="achievements-panel" aria-label="Badges do usuário">
    <p className="comparison-note">Conquistas da sua conta: melhor progresso de cada espécie, Animus Mastery, quests e marcos de acesso únicos entre seus personagens. Repetições não somam novamente; quests só contam após confirmar Concluída no checklist.</p>
    {error && <p role="alert" className="online-alert error">Não foi possível carregar suas conquistas. <button className="online-link" onClick={reload}>Tentar novamente</button></p>}
    {!data && !error && <CreatureLoading label="Carregando conquistas…" />}
    {data && <>
      <div className="achievement-summary"><Award size={38} /><div><strong>{data.unlocked}<small> / {data.total}</small></strong><span>badges desbloqueados</span></div><progress max={data.total} value={data.unlocked} aria-label="Total de badges desbloqueados" /></div>
      <div className="achievement-filters"><label>Exibir<select aria-label="Filtrar badges" value={filter} onChange={e => setFilter(e.target.value)}><option value="all">Todos os badges</option><option value="unlocked">Desbloqueados</option><option value="locked">A conquistar</option></select></label><label>Categoria<select aria-label="Categoria dos badges" value={family} onChange={e => setFamily(e.target.value)}><option value="all">Todas as categorias</option>{Object.entries(families).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label><button className="online-secondary" onClick={reload}>Atualizar</button></div>
      <div className="achievement-grid">{items.map(badge => <article key={badge.id} className={`achievement-card ${badge.unlocked ? "unlocked" : "locked"} ${badge.secret ? "secret-revealed" : ""}`}><BadgeIcon badge={badge} /><div className="achievement-card-content"><span className={`achievement-tier level-${badge.level}`}>{badge.secret ? <><Sparkles size={12} /> Secreta revelada</> : badge.tier}</span><h3>{badge.title}</h3><p>{badge.secret ? badge.label : `${number(badge.target)} · ${badge.label}`}</p><strong className="achievement-card-status">{badge.unlocked ? <><Check size={14} /> Desbloqueado</> : <><LockKeyhole size={13} /> Faltam {number(badge.target - badge.current)}</>}</strong>{!badge.secret && <><progress max={100} value={badge.percent} aria-label={`Progresso de ${badge.title} ${badge.tier}`} /><small>{number(Math.min(badge.current, badge.target))} / {number(badge.target)}</small></>}</div></article>)}
        {showSecrets && <article className="achievement-card secret-locked" aria-label="Conquistas secretas bloqueadas"><span className="achievement-mystery" aria-hidden="true">?</span><div className="achievement-card-content"><span className="achievement-tier">Mistério</span><h3>{data.secret_locked} conquistas secretas</h3><p>Nome e requisitos serão revelados quando você conquistar cada uma. Continue explorando criaturas, almas, quests e acessos.</p><strong className="achievement-card-status"><LockKeyhole size={13} /> Ainda não descobertas</strong></div></article>}
      </div>
      {!items.length && !showSecrets && <p className="online-empty">Nenhum badge para estes filtros. Continue sua jornada para desbloquear os próximos.</p>}
      <p className="comparison-note">Badges são marcos visuais do progresso atual, sem alterar Charm Points. O progresso de Animus importado também conta. Quests e acessos usam o checklist confirmado no tracker. Correções ou exclusões podem bloquear novamente uma conquista. As conquistas da conta só aparecem publicamente quando você ativa o compartilhamento.</p>
      <div className="achievement-share-note"><Award size={20} /><div><strong>Quer exibir suas conquistas na comunidade?</strong><p>Em Configurações, abra Molduras e badges da conta. A vitrine representa suas conquistas agregadas, sem divulgar os nomes e fichas dos personagens privados.</p><button className="online-secondary" onClick={() => window.dispatchEvent(new Event("tracker:open-preferences"))}>Configurar identidade da conta</button></div></div>
    </>}
  </section>;
}
