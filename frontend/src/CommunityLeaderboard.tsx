import CreatureLoading from "./CreatureLoading";
import { useEffect, useState } from "react";
import { ChevronRight, CircleHelp, Ghost, Globe, Search, ShieldCheck, Trophy, Users } from "lucide-react";
import VocationIcon from "./VocationIcon";

type Entry = { character_id: number; name: string; world: string | null; level: number; vocation: string | null; mine: boolean; rank: number; score: number; charm_points: number; base_charm_points: number; completed: number; valid_kills: number; echo_wardens: number; echo_points: number; boss_points: number; bosses_completed: number };
type Data = { items: Entry[]; my_positions: Entry[]; has_private_characters: boolean; total: number; matching: number; top_score: number; worlds: string[]; page: number; pages: number; updated_at: string };
type Api = (path: string) => Promise<any>;
const groups = {
  bestiary: { label: "Bestiary", icon: ShieldCheck, metrics: ["charm_points", "completed", "valid_kills"] },
  echo: { label: "Echo Wardens", icon: Ghost, metrics: ["echo_wardens", "echo_points"] },
  bosstiary: { label: "Bosstiary", icon: Trophy, metrics: ["boss_points", "bosses_completed"] },
};
const labels: Record<string, string> = { charm_points: "Charm Points · com Echo", completed: "Espécies completas", valid_kills: "Kills válidas", echo_wardens: "Echo Wardens", echo_points: "Pontos de Echo", boss_points: "Boss Points", bosses_completed: "Bosses completos" };
const number = (value: number) => value.toLocaleString("pt-BR");

export default function CommunityLeaderboard({ api, onProfile }: { api: Api; onProfile: (id?: number) => void }) {
  const [group, setGroup] = useState<keyof typeof groups>("bestiary");
  const [metric, setMetric] = useState("charm_points");
  const [world, setWorld] = useState("");
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [size, setSize] = useState("25");
  const [revision, setRevision] = useState(0);
  const [data, setData] = useState<Data | null>(null);
  const [worlds, setWorlds] = useState<string[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let stopped = false;
    setData(null); setError("");
    const params = new URLSearchParams({ metric, world, q: query, page: String(page), page_size: size });
    void api(`/online/leaderboard?${params}`).then(value => { if (!stopped) { setData(value); setWorlds(value.worlds); } })
      .catch(err => { if (!stopped) setError(err instanceof Error ? err.message : "Não foi possível carregar o ranking."); });
    return () => { stopped = true; };
  }, [api, metric, world, query, page, size, revision]);
  return <section className="community-leaderboard" aria-label="Ranking da comunidade">
    <nav className="leaderboard-categories" aria-label="Categoria do ranking">{Object.entries(groups).map(([key, item]) => <button key={key} aria-pressed={group === key} onClick={() => { setGroup(key as keyof typeof groups); setMetric(item.metrics[0]); setPage(1); }}><item.icon size={18} />{item.label}</button>)}</nav>
    <div className="leaderboard-controls"><label>Ordenar por<select aria-label="Métrica do ranking" value={metric} onChange={e => { setMetric(e.target.value); setPage(1); }}>{groups[group].metrics.map(key => <option key={key} value={key}>{labels[key]}</option>)}</select></label><label>Mundo<select aria-label="Mundo do ranking" value={world} onChange={e => { setWorld(e.target.value); setPage(1); }}><option value="">Todos os mundos</option>{world && !worlds.includes(world) && <option value={world}>{world}</option>}{worlds.map(value => <option key={value} value={value}>{value}</option>)}</select></label><button className="online-secondary" onClick={() => setRevision(value => value + 1)}>Atualizar ranking</button></div>
    <form className="leaderboard-search" onSubmit={e => { e.preventDefault(); setQuery(search.trim()); setPage(1); }}><input type="search" aria-label="Buscar personagem no ranking" maxLength={100} placeholder="Buscar personagem" value={search} onChange={e => setSearch(e.target.value)} /><button><Search size={16} /> Buscar</button>{query && <button type="button" className="online-secondary" onClick={() => { setSearch(""); setQuery(""); setPage(1); }}>Limpar busca</button>}</form>
    <details className="leaderboard-method"><summary><CircleHelp size={15} /> Como funciona o ranking?</summary><p>O ranking usa o progresso atual de personagens públicos. Charm Points incluem Bestiary e Echo; kills válidas excluem excedentes à meta de cada criatura. Boss Points consideram os estágios concluídos. Dados offline importados e ajustes manuais também contam.</p><p>Empates na métrica escolhida dividem a posição (1º, 1º, 3º). Nomes apenas organizam a exibição dos empatados. O filtro de mundo recalcula posições; a busca por nome preserva essas posições. Os dados são registrados pelos jogadores.</p></details>
    {error && <p role="alert" className="online-alert error">{error} <button className="online-link" onClick={() => setRevision(value => value + 1)}>Tentar novamente</button></p>}
    {!data && !error && <CreatureLoading label="Carregando ranking…" />}
    {data && <>
      {data.has_private_characters && <div className="leaderboard-private-note"><p>Seus personagens privados não aparecem no ranking.</p><button className="online-link" onClick={() => onProfile()}>Configurar visibilidade</button></div>}
      {!!data.my_positions.length && <section className="leaderboard-mine" aria-label="Suas posições"><h3><Users size={17} /> Suas posições · {world || "Todos os mundos"}</h3><div>{data.my_positions.map(row => <button key={row.character_id} className="online-secondary" onClick={() => onProfile(row.character_id)}><strong>{row.rank}º</strong><span><span className="character-heading"><VocationIcon vocation={row.vocation} />{row.name}</span><small>{number(row.score)} · {labels[metric]}</small></span><ChevronRight size={16} /></button>)}</div></section>}
      <div className="leaderboard-heading"><div><h3>{groups[group].label} <small>· {labels[metric]}</small></h3><p><Globe size={13} /> {world || "Todos os mundos"} · {number(data.total)} personagens públicos{query ? ` · ${number(data.matching)} encontrados` : ""}</p></div><small>Atualizado às {new Date(data.updated_at).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}</small></div>
      <ol className="leaderboard-list">{data.items.map(row => <li key={row.character_id} className={row.mine ? "is-mine" : ""}><span className={`leaderboard-rank ${row.rank <= 3 ? `podium-${row.rank}` : ""}`}>{row.rank <= 3 && <Trophy size={13} />}<strong>{row.rank}º</strong></span><div className="leaderboard-character"><strong className="character-heading"><VocationIcon vocation={row.vocation} /><span>{row.name}{row.mine && <small>Você</small>}</span></strong><span>{row.world || "Mundo não informado"} · Nível {row.level || "—"}{row.vocation ? ` · ${row.vocation}` : ""}</span><progress max={Math.max(1, data.top_score)} value={row.score} aria-label={`${labels[metric]} de ${row.name}`} /><small>{group === "bestiary" ? `${number(row.completed)} completas · ${number(row.valid_kills)} kills válidas` : group === "echo" ? `${number(row.echo_wardens)} Echo Wardens · ${number(row.echo_points)} pontos de Echo` : `${number(row.bosses_completed)} bosses completos · ${number(row.boss_points)} Boss Points`}</small></div><div className="leaderboard-result"><strong>{number(row.score)}</strong><small>{labels[metric]}</small><button className="online-secondary" aria-label={`Ver progresso e comparar ${row.name}`} onClick={() => onProfile(row.character_id)}>{row.mine ? "Ver progresso" : "Comparar"}<ChevronRight size={14} /></button></div></li>)}</ol>
      {!data.items.length && <div className="online-empty"><Trophy size={28} /><h4>{data.total ? "Nenhum personagem encontrado" : "Nenhum personagem público neste filtro"}</h4><p>{query ? "Tente outro nome ou limpe a busca." : "Torne seu personagem público para participar da comunidade."}</p></div>}
      <nav className="leaderboard-pagination" aria-label="Páginas do ranking"><label>Exibir<select aria-label="Personagens por página no ranking" value={size} onChange={e => { setSize(e.target.value); setPage(1); }}><option value="25">25</option><option value="50">50</option></select></label><div><button className="online-secondary" disabled={data.page <= 1} onClick={() => setPage(data.page - 1)}>Anterior</button><span>{data.page} / {data.pages}</span><button className="online-secondary" disabled={data.page >= data.pages} onClick={() => setPage(data.page + 1)}>Próxima</button></div></nav>
    </>}
  </section>;
}
