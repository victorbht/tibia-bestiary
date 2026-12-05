import CreatureLoading from "./CreatureLoading";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Check, MapPin, RefreshCw, Search, Target, Users, X } from "lucide-react";

type Creature = {
  creature_id: number; name: string; image_url?: string | null; bestiary_class?: string | null;
  difficulty?: string | null; kills: number; kills_required: number; remaining_kills: number;
  progress_percent: number; charm_points: number; completed: boolean;
};
type Spot = {
  slug: string; name: string; location: string; recommended_level: string; access_notes: string;
  confidence: string; source: string; weekly_targets_count: number; weekly_bestiary_count: number;
  useful_creatures_count: number; useful_charm_points: number; above_level: boolean;
  vocation_fit: string; team_recommended: boolean; reason: string;
  creatures: Array<Creature & { density: string; is_weekly_target: boolean }>;
};
type Plan = {
  character: { name: string; level: number; vocation?: string | null };
  selected_ids: number[]; catalogue: Creature[]; spots: Spot[]; notice: string;
  summary: { selected: number; without_spots: number; available_spots: number; filtered_spots: number; shown_spots: number };
};
type Request = <T>(path: string, options?: RequestInit) => Promise<T>;
const count = (value: number) => value.toLocaleString("pt-BR");

export default function WeeklyHuntPlanner({ characterId, request, onPlan, avatar }: {
  characterId: number; request: Request; onPlan: (item: Creature) => void; avatar: (item: Creature) => ReactNode;
}) {
  const [data, setData] = useState<Plan | null>(null);
  const [draft, setDraft] = useState<number[] | null>(null);
  const [query, setQuery] = useState("");
  const [levelOnly, setLevelOnly] = useState(false);
  const [vocationOnly, setVocationOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let cancelled = false;
    setLoading(true); setError("");
    void request<Plan>(`/characters/${characterId}/hunt-planner/weekly?within_level=${levelOnly}&vocation_only=${vocationOnly}`)
      .then(value => { if (!cancelled) setData(value); })
      .catch(err => { if (!cancelled) setError(err instanceof Error ? err.message : "Falha ao carregar weekly"); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [characterId, levelOnly, vocationOnly, revision, request]);
  const selected = useMemo(() => new Set(draft ?? data?.selected_ids ?? []), [draft, data]);
  const dirty = !!data && JSON.stringify([...selected].sort((a, b) => a - b)) !== JSON.stringify(data.selected_ids);
  const byId = useMemo(() => new Map(data?.catalogue.map(item => [item.creature_id, item]) ?? []), [data]);
  const matches = useMemo(() => (data?.catalogue ?? []).filter(item => item.name.toLocaleLowerCase("pt-BR").includes(query.toLocaleLowerCase("pt-BR")))
    .sort((a, b) => Number(selected.has(b.creature_id)) - Number(selected.has(a.creature_id)) || a.name.localeCompare(b.name)), [data, query, selected]);
  function toggle(id: number) {
    const next = new Set(selected);
    if (next.has(id)) next.delete(id);
    else if (next.size < 30) next.add(id);
    else { setError("Selecione no máximo 30 criaturas por vez."); return; }
    setDraft([...next]); setError(""); setMessage("");
  }
  async function save() {
    const ids = [...selected];
    setSaving(true); setError(""); setMessage("");
    try {
      await request(`/characters/${characterId}/hunt-planner/weekly/targets`, { method: "PUT", body: JSON.stringify({ creature_ids: ids }) });
      setData(previous => previous ? { ...previous, selected_ids: ids.sort((a, b) => a - b) } : previous);
      window.dispatchEvent(new Event("tracker:weekly-updated"));
      setDraft(null); setMessage("Weekly salva para este personagem."); setRevision(value => value + 1);
    } catch (err) { setError(err instanceof Error ? err.message : "Falha ao salvar weekly"); }
    finally { setSaving(false); }
  }
  return <section className="weekly-planner" aria-label="Planejador da weekly">
    <div className="objective-dialog-intro"><span className="home-symbol"><Target size={27} /></span><div><h4>Uma rota para vários alvos</h4><p>Marque as criaturas da sua weekly. Mesmo com o bestiário completo, elas continuam sendo consideradas na busca por spots.</p></div></div>
    {error && <div className="online-alert error" role="alert">{error}<button type="button" className="small-button" onClick={() => setRevision(value => value + 1)}>Tentar novamente</button></div>}
    {message && <p className="weekly-success" role="status"><Check size={16} /> {message}</p>}
    {loading && <CreatureLoading label="Atualizando recomendações…" />}
    {data && <>
      <div className="weekly-profile"><strong>{data.character.name}</strong><span>Nível {data.character.level || "não informado"} · {data.character.vocation || "Vocação não informada"}</span></div>
      <div className="weekly-controls"><label><Search size={16} /><input type="search" aria-label="Buscar criaturas da weekly" value={query} onChange={event => setQuery(event.target.value)} placeholder="Buscar criatura no catálogo" disabled={saving} /></label><span>{selected.size}/30 alvos</span><button type="button" className="small-button" disabled={saving || !selected.size} onClick={() => { setDraft([]); setMessage(""); }}>Limpar seleção</button></div>
      {selected.size > 0 && <div className="weekly-selected" aria-label="Alvos selecionados">{[...selected].map(id => <button type="button" key={id} disabled={saving} onClick={() => toggle(id)} aria-label={`Remover ${byId.get(id)?.name} da weekly`}>{byId.get(id)?.name}<X size={13} /></button>)}</div>}
      <div className="weekly-catalogue">{matches.slice(0, 60).map(item => <label key={item.creature_id} className={`weekly-choice ${selected.has(item.creature_id) ? "selected" : ""}`}>
        <input type="checkbox" checked={selected.has(item.creature_id)} disabled={saving} onChange={() => toggle(item.creature_id)} />{avatar(item)}<span><strong>{item.name}</strong><small>{item.completed ? "Bestiário completo · ainda pode ser alvo da weekly" : `${count(item.remaining_kills)} kills para completar o bestiário`}</small></span>
      </label>)}</div>
      <p className="home-support">Mostrando {Math.min(matches.length, 60)} de {matches.length} criaturas. Use a busca para encontrar outras.</p>
      <div className="weekly-actions"><button type="button" disabled={saving || loading} onClick={() => void save()}>{saving ? "Salvando…" : dirty ? "Salvar weekly e encontrar hunts" : "Confirmar weekly desta semana"}</button><button type="button" className="small-button" disabled={saving || loading} onClick={() => setRevision(value => value + 1)}><RefreshCw size={14} /> Atualizar</button></div>
      {dirty ? <p className="objective-no-spots" role="status">Salve a seleção para atualizar as recomendações.</p> : !loading && <>
        <div className="weekly-filters"><label><input type="checkbox" checked={levelOnly} disabled={saving || !data.character.level} onChange={event => setLevelOnly(event.target.checked)} /> Ocultar acima do meu nível</label><label><input type="checkbox" checked={vocationOnly} disabled={saving || !data.character.vocation} onChange={event => setVocationOnly(event.target.checked)} /> Evitar especializações de outra vocação</label></div>
        <p className="home-support">{data.notice}</p>
        <div className="objective-summary"><div><strong>{data.summary.selected}</strong><span>Alvos da weekly</span></div><div><strong>{data.summary.filtered_spots}</strong><span>Locais encontrados</span></div><div><strong>{data.summary.without_spots}</strong><span>Alvos sem spot na base</span></div></div>
        {data.spots.length === 0 && <div className="change-empty"><MapPin size={28} /><p>{!data.summary.selected ? "Selecione e salve os alvos da sua weekly para começar." : data.summary.available_spots ? "Nenhum spot atende aos filtros atuais. Ajuste os filtros para ver outras opções." : "Ainda não há spots cadastrados para esses alvos."}</p></div>}
        <div className="planner-list">{data.spots.map(spot => <article className="planner-card weekly-spot" key={spot.slug}>
          <div className="planner-card-head"><div><p className="eyebrow">{spot.weekly_targets_count} de {data.summary.selected} alvos selecionados</p><h3>{spot.name}</h3></div><span className={`confidence-pill ${spot.confidence}`}>Confiança {spot.confidence}</span></div>
          <p className="weekly-reason"><Target size={17} /> {spot.reason}</p>
          <div className="planner-meta"><span><MapPin size={14} /> {spot.location}</span><span>Nível {spot.recommended_level}</span>{spot.team_recommended && <span><Users size={14} /> Planeje duo/equipe</span>}<span>Até {count(spot.useful_charm_points)} CP de bestiários pendentes</span></div>
          {spot.above_level && <p className="objective-no-spots">A referência de nível deste local está acima do seu personagem.</p>}
          {spot.vocation_fit === "different" && <p className="objective-no-spots">A base indica uma especialização para magos neste local.</p>}
          <p className="planner-notes">{spot.access_notes}</p>
          <div className="objective-spot-creatures">{spot.creatures.map(creature => <button type="button" key={creature.creature_id} className={creature.is_weekly_target ? "is-objective" : ""} onClick={() => onPlan(byId.get(creature.creature_id) ?? creature)}>
            {avatar(creature)}<span><strong>{creature.name}{creature.is_weekly_target && <Target size={12} />}</strong><small>{creature.is_weekly_target ? "Alvo da weekly · " : ""}{creature.completed ? "Bestiário completo" : `Faltam ${count(creature.remaining_kills)} no bestiário`} · respawn {creature.density}</small></span>
          </button>)}</div>
          <details className="evolution-method"><summary>Fonte e critérios</summary><p className="home-support">{spot.source}</p><p className="home-support">Prioridade: quantidade de alvos da weekly, bestiários pendentes no respawn e referências do personagem. Charm Points dependem de completar os bestiários e não devem ser somados entre spots alternativos.</p></details>
        </article>)}</div>
        {data.summary.filtered_spots > data.summary.shown_spots && <p className="home-support">Exibindo as {data.summary.shown_spots} primeiras opções de {data.summary.filtered_spots}.</p>}
      </>}
    </>}
  </section>;
}
