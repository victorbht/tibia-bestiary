import { useState } from "react";
import { ArrowDown, ArrowUp, Equal, Gem, Ghost, ShieldCheck, Swords, Trophy } from "lucide-react";
import { BadgeComparison, type PublicBadgeSet } from "./PublicBadges";
import VocationIcon from "./VocationIcon";

export type ComparisonRow = { name: string; image_url?: string | null; mine: number; theirs: number; required: number; difference: number; my_animus?: boolean | null; their_animus?: boolean | null; my_echo: boolean | null; their_echo: boolean | null };
export type CommunityComparisonData = { mine: string; theirs: string; bestiary: ComparisonRow[]; bosstiary: ComparisonRow[];
  equipment?: import("./CommunityEquipmentComparison").EquipmentComparisonData;
  vocations?: { mine: string | null; theirs: string | null };
  badges?: { mine: PublicBadgeSet; theirs: PublicBadgeSet };
  summaries: Record<"bestiary" | "bosstiary", { my_points: number; their_points: number; my_completed: number; their_completed: number }> };
const number = (value: number) => value.toLocaleString("pt-BR");

export default function CommunityComparison({ data, tab }: { data: CommunityComparisonData; tab: "bestiary" | "bosstiary" }) {
  const [filter, setFilter] = useState("progress");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState("gap");
  const [page, setPage] = useState(1);
  const rows = data[tab];
  const ahead = rows.filter(row => row.difference > 0).length;
  const behind = rows.filter(row => row.difference < 0).length;
  const tied = rows.length - ahead - behind;
  const summary = data.summaries[tab];
  const echoMine = rows.filter(row => row.my_echo).length;
  const echoTheirs = rows.filter(row => row.their_echo).length;
  const myKills = rows.reduce((sum, row) => sum + row.mine, 0);
  const theirKills = rows.reduce((sum, row) => sum + row.theirs, 0);
  const total = rows.reduce((sum, row) => sum + row.required, 0);
  const filtered = rows.filter(row => row.name.toLocaleLowerCase("pt-BR").includes(search.toLocaleLowerCase("pt-BR")) && (
    filter === "all" || filter === "progress" && (row.mine > 0 || row.theirs > 0 || row.my_echo || row.their_echo || row.my_animus || row.their_animus) ||
    filter === "ahead" && row.difference > 0 || filter === "behind" && row.difference < 0 ||
    filter === "equal" && row.difference === 0 || filter === "echo" && row.my_echo !== row.their_echo || filter === "animus" && Boolean(row.my_animus) !== Boolean(row.their_animus)
  )).sort((a, b) => (sort === "gap" ? Math.abs(b.difference) - Math.abs(a.difference) : sort === "behind" ? a.difference - b.difference : sort === "ahead" ? b.difference - a.difference : 0) || a.name.localeCompare(b.name, "pt-BR"));
  const pages = Math.max(1, Math.ceil(filtered.length / 25));
  const current = Math.min(page, pages);
  const metrics = [
    { label: tab === "bestiary" ? "Charm Points · com Echo" : "Boss Points", mine: summary.my_points, theirs: summary.their_points, icon: <Trophy size={18} /> },
    { label: "Completos", mine: summary.my_completed, theirs: summary.their_completed, icon: <ShieldCheck size={18} /> },
    { label: "Kills válidas", mine: myKills, theirs: theirKills, icon: <Swords size={18} /> },
    ...(tab === "bestiary" ? [{ label: "Echo Wardens", mine: echoMine, theirs: echoTheirs, icon: <Ghost size={18} /> }, { label: "Animus Mastery", mine: rows.filter(row => row.my_animus).length, theirs: rows.filter(row => row.their_animus).length, icon: <Gem size={18} /> }] : []),
  ];
  return <section className="community-comparison" aria-label="Comparativo entre personagens">
    <div className="community-versus"><strong><span className="character-heading"><VocationIcon vocation={data.vocations?.mine} /><span>{data.mine}</span></span><small>Seu personagem</small></strong><span>×</span><strong><span className="character-heading"><VocationIcon vocation={data.vocations?.theirs} /><span>{data.theirs}</span></span><small>Personagem comparado</small></strong></div>
    <p className="comparison-note">As diferenças são vistas pelo seu personagem. Kills excedentes à meta não entram na comparação.</p>
    {data.badges && <BadgeComparison mine={data.badges.mine} theirs={data.badges.theirs} mineName={data.mine} theirName={data.theirs} />}
    <div className="comparison-scoreboard">
      {[{ key: "ahead", label: "À frente", count: ahead, icon: <ArrowUp size={20} /> }, { key: "behind", label: "Atrás", count: behind, icon: <ArrowDown size={20} /> }, { key: "equal", label: "Empatados", count: tied, icon: <Equal size={20} /> }].map(item => <button key={item.key} className={`comparison-score ${item.key}`} aria-pressed={filter === item.key} onClick={() => { setFilter(filter === item.key ? "progress" : item.key); setPage(1); }}>{item.icon}<strong>{number(item.count)}</strong><span>{item.label}</span></button>)}
    </div>
    <div className="comparison-distribution" role="img" aria-label={`${ahead} à frente, ${behind} atrás e ${tied} empatados, de ${rows.length} registros do catálogo`}>
      <span className="ahead" style={{ flex: ahead }} /><span className="behind" style={{ flex: behind }} /><span className="equal" style={{ flex: tied }} />
    </div>
    <p className="comparison-note">Placar por kills válidas · {number(rows.length)} registros do catálogo, incluindo os não iniciados.</p>
    <div className="comparison-metrics">{metrics.map(metric => {
      const max = Math.max(metric.mine, metric.theirs, 1);
      const difference = metric.mine - metric.theirs;
      return <article key={metric.label}><h5>{metric.icon}{metric.label}</h5><div className="comparison-pair"><span>Você <b>{number(metric.mine)}</b></span><div className="comparison-track"><i className="mine" style={{ width: `${metric.mine / max * 100}%` }} /></div><span>{data.theirs} <b>{number(metric.theirs)}</b></span><div className="comparison-track"><i className="theirs" style={{ width: `${metric.theirs / max * 100}%` }} /></div></div><small>{difference === 0 ? "Mesmo total" : `${number(Math.abs(difference))} ${difference > 0 ? "a mais" : "a menos"} para você`}</small></article>;
    })}</div>
    <div className="comparison-kills-total"><span>Progresso por kills válidas no catálogo</span><strong>Você: {total ? (myKills / total * 100).toFixed(1) : "0"}% · {data.theirs}: {total ? (theirKills / total * 100).toFixed(1) : "0"}%</strong></div>
    <div className="comparison-controls">
      <label>Buscar criatura<input aria-label="Buscar criatura no comparativo" type="search" value={search} placeholder="Nome da criatura" onChange={event => { setSearch(event.target.value); setPage(1); }} /></label>
      <label>Exibir<select aria-label="Exibir no comparativo" value={filter} onChange={event => { setFilter(event.target.value); setPage(1); }}><option value="progress">Com progresso</option><option value="all">Todo o catálogo</option><option value="ahead">Estou à frente</option><option value="behind">Estou atrás</option><option value="equal">Empatados</option>{tab === "bestiary" && <><option value="echo">Echo Warden diferente</option><option value="animus">Animus Mastery diferente</option></>}</select></label>
      <label>Ordenar<select aria-label="Ordenar comparativo" value={sort} onChange={event => { setSort(event.target.value); setPage(1); }}><option value="gap">Maior diferença</option><option value="behind">Maior desvantagem</option><option value="ahead">Maior vantagem</option><option value="name">Nome A–Z</option></select></label>
    </div>
    <div className="guild-progress-table"><table className="community-comparison-table"><caption className="comparison-note">{number(filtered.length)} {tab === "bestiary" ? "criaturas" : "bosses"} encontrados</caption><thead><tr><th scope="col">{tab === "bestiary" ? "Criatura" : "Boss"}</th><th scope="col">Kills válidas / meta</th><th scope="col">Sua diferença</th>{tab === "bestiary" && <><th scope="col">Echo Warden</th><th scope="col">Animus Mastery</th></>}</tr></thead><tbody>
      {filtered.slice((current - 1) * 25, current * 25).map(row => <tr key={row.name} className={row.difference > 0 ? "ahead" : row.difference < 0 ? "behind" : "equal"}>
        <th scope="row"><div className="comparison-creature">{row.image_url && <img src={row.image_url} alt="" loading="lazy" onError={event => { event.currentTarget.style.display = "none"; }} />}<span>{row.name}</span></div></th>
        <td className="comparison-kills-cell" data-label="Kills válidas / meta"><div className="comparison-pair"><span>Você <b>{number(row.mine)} / {number(row.required)}</b></span><div className="comparison-track"><i className="mine" style={{ width: `${row.required ? row.mine / row.required * 100 : 0}%` }} /></div><span>{data.theirs} <b>{number(row.theirs)} / {number(row.required)}</b></span><div className="comparison-track"><i className="theirs" style={{ width: `${row.required ? row.theirs / row.required * 100 : 0}%` }} /></div></div></td>
        <td className="comparison-gap-cell" data-label="Diferença"><span className={`comparison-difference ${row.difference > 0 ? "ahead" : row.difference < 0 ? "behind" : "equal"}`}>{row.difference > 0 ? <ArrowUp size={14} /> : row.difference < 0 ? <ArrowDown size={14} /> : <Equal size={14} />}{row.difference > 0 ? "+" : ""}{number(row.difference)}</span></td>
        {tab === "bestiary" && <td data-label="Echo Warden"><div className="comparison-echo"><span>Você: <b>{row.my_echo ? "Feito" : "Pendente"}</b></span><span>{data.theirs}: <b>{row.their_echo ? "Feito" : "Pendente"}</b></span></div></td>}
        {tab === "bestiary" && <td data-label="Animus Mastery"><div className="comparison-echo"><span>Você: <b>{row.my_animus ? "Conquistado" : "Pendente"}</b></span><span>{data.theirs}: <b>{row.their_animus ? "Conquistado" : "Pendente"}</b></span></div></td>}
      </tr>)}
    </tbody></table></div>
    {!filtered.length && <p className="online-empty">Nenhum resultado para esses filtros.</p>}
    <nav className="comparison-pagination" aria-label="Páginas do comparativo"><button className="online-secondary" disabled={current <= 1} onClick={() => setPage(current - 1)}>Anterior</button><span>{current} / {pages}</span><button className="online-secondary" disabled={current >= pages} onClick={() => setPage(current + 1)}>Próxima</button></nav>
  </section>;
}
