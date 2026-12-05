import CreatureLoading from "./CreatureLoading";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Check, Clock, Plus, Swords, Target, Trophy, Users } from "lucide-react";
import VocationIcon from "./VocationIcon";

type Challenge = { id: number; title: string; metric: "valid_kills" | "total_kills"; target_kills?: number; creatures: { id: number; name: string; required: number }[]; created_at: string; ends_at: string; owned: boolean; joined: boolean; status: "active" | "ended" | "cancelled" };
type Participant = { character_id: number; name: string; vocation?: string | null; rank: number; score: number; manual_delta: number; mine: boolean; target_reached?: boolean; creatures?: { id: number; name: string; kills: number }[] };
type Detail = Challenge & { my_hidden: boolean; leaderboard: Participant[]; summary?: { participants: number; target_reached: number }; updated_at?: string };
type Character = { id: number; name: string; owned: boolean; public: boolean };
type Creature = { id: number; name: string; kills_required: number };
type Api = (path: string, init?: RequestInit) => Promise<any>;
const metricName = (metric: string) => metric === "valid_kills" ? "Kills válidas" : "Kills totais";
const statusName = (status: string) => status === "active" ? "Em andamento" : status === "ended" ? "Encerrado" : "Cancelado";
const date = (value: string) => new Date(value).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

export default function CommunityChallenges({ api, preferredId, onBusy }: { api: Api; preferredId?: number; onBusy: (value: boolean) => void }) {
  const heading = useRef<HTMLElement>(null);
  const [items, setItems] = useState<Challenge[]>([]);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [creatures, setCreatures] = useState<Creature[]>([]);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [creating, setCreating] = useState(false);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [title, setTitle] = useState("");
  const [metric, setMetric] = useState("valid_kills");
  const [duration, setDuration] = useState("168");
  const [withTarget, setWithTarget] = useState(true);
  const [target, setTarget] = useState("1000");
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [autoError, setAutoError] = useState("");
  const [clock, setClock] = useState(Date.now());
  const [selected, setSelected] = useState<number[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("active");
  const [mineOnly, setMineOnly] = useState(false);
  const [character, setCharacter] = useState("");
  const [confirmJoin, setConfirmJoin] = useState(false);
  const [confirmCancel, setConfirmCancel] = useState(false);
  useEffect(() => { heading.current?.scrollIntoView({ block: "start" }); }, [detail?.id, creating]);
  useEffect(() => { onBusy(busy); }, [busy, onBusy]);
  useEffect(() => { const timer = window.setInterval(() => setClock(Date.now()), 60_000); return () => window.clearInterval(timer); }, []);
  useEffect(() => {
    setRefreshing(false); setAutoError("");
    if (!autoRefresh || !detail || detail.status !== "active" || busy) return;
    let stopped = false, pending = false;
    const id = detail.id;
    const timer = window.setInterval(async () => {
      if (pending || document.visibilityState !== "visible") return;
      pending = true; setRefreshing(true);
      try { const value = await api(`/online/challenges/${id}`); if (!stopped) { setDetail(value); setClock(Date.now()); setAutoError(""); } }
      catch { if (!stopped) setAutoError("Falha na atualização automática. Tente Atualizar placar ou aguarde a próxima consulta."); }
      finally { pending = false; if (!stopped) setRefreshing(false); }
    }, 60_000);
    return () => { stopped = true; window.clearInterval(timer); };
  }, [api, detail?.id, detail?.status, autoRefresh, busy]);
  useEffect(() => {
    let stopped = false;
    Promise.all([api("/online/challenges"), api("/online/characters"), api("/creatures")]).then(([list, chars, mobs]) => {
      if (stopped) return;
      setItems(list); setCharacters(chars); setCreatures(mobs.filter((c: Creature) => c.kills_required > 0));
      if (chars.some((c: Character) => c.id === preferredId && c.owned && c.public)) setCharacter(String(preferredId));
    }).catch(err => { if (!stopped) setError(err.message); }).finally(() => { if (!stopped) setBusy(false); });
    return () => { stopped = true; };
  }, [api, preferredId]);
  async function action(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true); setError(""); setNotice("");
    try { await work(); } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível concluir."); }
    finally { setBusy(false); }
  }
  async function refresh(id?: number) {
    const list = await api("/online/challenges"); setItems(list);
    if (id) setDetail(await api(`/online/challenges/${id}`));
  }
  const own = characters.filter(c => c.owned);
  const selectedCharacter = own.find(c => String(c.id) === character);
  const visible = items.filter(item => (status === "all" || item.status === status) && (!mineOnly || item.joined || item.owned));
  const goal = detail?.target_kills ?? 0;
  const myProgress = detail?.leaderboard.find(row => row.mine);
  const selectedCapacity = creatures.filter(c => selected.includes(c.id)).reduce((sum, c) => sum + c.kills_required, 0);
  const invalidTarget = withTarget && (!/^\d+$/.test(target) || Number(target) < 1 || Number(target) > 1_000_000_000 || metric === "valid_kills" && Number(target) > selectedCapacity);
  const minutesLeft = detail ? Math.max(0, Math.ceil((new Date(detail.ends_at).getTime() - clock) / 60_000)) : 0;
  return <section ref={heading} className="community-challenges" aria-label="Desafios da comunidade">
    <p className="challenge-beta-note"><strong>Beta · competição por confiança</strong> Conta o progresso registrado no tracker após a participação, inclusive ajustes manuais. Não há verificação oficial do jogo. Exportações offline não pontuam.</p>
    {error && <p role="alert" className="online-alert error">{error}</p>}
    {notice && <p role="status" className="online-alert success">{notice}</p>}
    {busy && <CreatureLoading label="Carregando…" />}
    {detail ? <>
      <div className="challenge-heading"><button className="online-secondary" disabled={busy} onClick={() => { setDetail(null); setConfirmJoin(false); setConfirmCancel(false); }}><ArrowLeft size={16} /> Todos os desafios</button><button className="online-secondary" disabled={busy} onClick={() => void action(() => refresh(detail.id))}>Atualizar placar</button></div>
      <div className="challenge-detail-title"><span className={`online-badge ${detail.status === "active" ? "active" : ""}`}>{statusName(detail.status)}</span><h3>{detail.title}</h3><p><Swords size={16} /> {metricName(detail.metric)} · <Clock size={16} /> Até {date(detail.ends_at)}</p></div>
      <div className="challenge-tracking-summary"><div><Target size={18} /><strong>{goal ? goal.toLocaleString("pt-BR") : "Sem meta"}</strong><span>{goal ? `${metricName(detail.metric)} por participante` : "Disputa pela maior pontuação"}</span></div><div><Users size={18} /><strong>{detail.summary?.participants ?? detail.leaderboard.length}</strong><span>participantes públicos</span></div>{!!goal && <div><Check size={18} /><strong>{detail.summary?.target_reached ?? 0}</strong><span>atingiram a meta</span></div>}</div>
      {detail.status === "active" && <p className="challenge-time-left"><Clock size={15} /> {minutesLeft ? `Restam ${Math.floor(minutesLeft / 1440)}d ${Math.floor(minutesLeft % 1440 / 60)}h ${minutesLeft % 60}min` : "Prazo concluído. Atualize o placar para conferir o resultado."}</p>}
      <div className="challenge-live-controls">{detail.status === "active" && <label><input type="checkbox" checked={autoRefresh} onChange={e => setAutoRefresh(e.target.checked)} /> Atualizar automaticamente a cada minuto</label>}<small>{refreshing ? <CreatureLoading compact label="Atualizando placar…" /> : detail.updated_at ? `Última consulta: ${new Date(detail.updated_at).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}` : "Use Atualizar placar para consultar o progresso."}</small></div>
      {autoError && <p role="status" className="comparison-note">{autoError}</p>}
      <div className="challenge-targets">{detail.creatures.map(c => <span key={c.id}>{c.name}</span>)}</div>
      <p className="comparison-note">Um personagem por usuário. Regras fixas desde a criação. {detail.metric === "valid_kills" ? "Cada criatura pontua apenas até a meta do Bestiary definida neste desafio." : "Kills além da conclusão do Bestiary também pontuam."} Reduções e reversões corrigem a pontuação; o total mínimo é zero. Hunts são consideradas pela data do registro no tracker, não pelo horário no cliente.</p>
      {detail.my_hidden && <p className="online-alert">Seu personagem está privado e não aparece no ranking. Torne-o público na comparação para voltar a aparecer.</p>}
      {detail.status === "active" && !detail.joined && <div className="challenge-join">
        <h4><Users size={17} /> Participar com meu personagem</h4>
        {!!goal && detail.metric === "valid_kills" && <p>A meta depende do progresso restante do personagem: criaturas já completadas não geram novas kills válidas.</p>}
        <label>Personagem público<select aria-label="Personagem para o desafio" disabled={busy || confirmJoin} value={character} onChange={e => setCharacter(e.target.value)}><option value="">Escolha seu personagem…</option>{own.map(c => <option key={c.id} value={c.id} disabled={!c.public}>{c.name}{!c.public ? " · privado" : ""}</option>)}</select></label>
        {!own.some(c => c.public) && <p>Você precisa de um personagem público. Ajuste a visibilidade em Comparar personagens.</p>}
        {confirmJoin ? <><p>Confirmar <strong>{selectedCharacter?.name}</strong> neste desafio? A contagem começa agora e o personagem não poderá ser trocado.</p><div className="dialog-actions"><button disabled={busy || !selectedCharacter?.public} onClick={() => void action(async () => { await api(`/online/challenges/${detail.id}/join`, { method: "POST", body: JSON.stringify({ character_id: Number(character) }) }); setConfirmJoin(false); await refresh(detail.id); setNotice("Participação confirmada. Seu progresso começa a contar agora."); })}><Check size={16} /> Confirmar participação</button><button className="online-secondary" disabled={busy} onClick={() => setConfirmJoin(false)}>Voltar</button></div></> : <button disabled={busy || !selectedCharacter?.public} onClick={() => setConfirmJoin(true)}>Participar do desafio</button>}
      </div>}
      {detail.joined && !detail.my_hidden && <p className="online-alert success"><Check size={15} /> Você está participando.</p>}
      {myProgress && detail.status !== "cancelled" && <section className={`challenge-personal-goal ${goal && myProgress.score >= goal ? "reached" : ""}`} aria-label="Meu progresso no desafio"><h4><Target size={18} /> {goal ? "Sua meta" : "Seu placar"} · {myProgress.name}</h4><strong>{myProgress.score.toLocaleString("pt-BR")}{goal ? ` / ${goal.toLocaleString("pt-BR")}` : ""} kills</strong>{!!goal && <><progress max={goal} value={Math.min(myProgress.score, goal)} aria-label="Progresso da minha meta no desafio" /><p>{Math.min(myProgress.score / goal * 100, 100).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}% · {myProgress.score >= goal ? "Meta atingida!" : `Faltam ${(goal - myProgress.score).toLocaleString("pt-BR")} kills`}</p></>}<ChallengeContributions row={myProgress} /></section>}
      <h4 className="challenge-ranking-title"><Trophy size={19} /> Ranking {detail.status === "ended" ? "final" : detail.status === "cancelled" ? "cancelado" : "atual"}</h4>
      {detail.status === "cancelled" ? <p>Este desafio foi cancelado e não tem vencedor.</p> : detail.leaderboard.length ? <ol className="challenge-ranking">{detail.leaderboard.map(row => <li key={row.character_id} className={row.mine ? "is-mine" : ""}><span className="challenge-rank">{row.rank}º</span><div><strong className="character-heading"><VocationIcon vocation={row.vocation} /><span>{row.name} {row.mine && <small>Você</small>}</span></strong><progress max={goal || Math.max(1, detail.leaderboard[0].score)} value={goal ? Math.min(row.score, goal) : row.score} aria-label={goal ? `Meta de ${row.name}` : `Pontuação de ${row.name}`} />{!!goal && <small className={row.score >= goal ? "challenge-goal-reached" : ""}>{row.score >= goal ? "Meta atingida" : `Faltam ${(goal - row.score).toLocaleString("pt-BR")} kills`} · {Math.min(row.score / goal * 100, 100).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%</small>}<small>{row.manual_delta !== 0 ? `Saldo de ajustes manuais: ${row.manual_delta.toLocaleString("pt-BR")}` : "Sem saldo de ajustes manuais"}</small><ChallengeContributions row={row} /></div><b>{row.score.toLocaleString("pt-BR")}<small>kills</small></b></li>)}</ol> : <p className="online-empty">Sem participantes públicos por enquanto. Seja o primeiro!</p>}
      <p className="comparison-note">Empates dividem a mesma posição. Personagens privados ficam fora do ranking. Reversões de registros podem corrigir resultados mesmo após o encerramento.</p>
      {detail.owned && detail.status === "active" && <div className="challenge-cancel">{confirmCancel ? <><p>Cancelar o desafio para todos os participantes? Ele ficará sem vencedor.</p><div className="dialog-actions"><button disabled={busy} onClick={() => void action(async () => { await api(`/online/challenges/${detail.id}/cancel`, { method: "POST" }); setConfirmCancel(false); await refresh(detail.id); })}>Confirmar cancelamento</button><button className="online-secondary" disabled={busy} onClick={() => setConfirmCancel(false)}>Manter desafio</button></div></> : <button className="online-link" disabled={busy} onClick={() => setConfirmCancel(true)}>Cancelar este desafio</button>}</div>}
    </> : creating ? <form className="challenge-create" onSubmit={event => { event.preventDefault(); void action(async () => {
      const created = await api("/online/challenges", { method: "POST", body: JSON.stringify({ title, metric, duration_hours: Number(duration), creature_ids: selected, target_kills: withTarget ? Number(target) : 0 }) });
      setCreating(false); setTitle(""); setSelected([]); setQuery(""); await refresh(created.id);
    }); }}>
      <h3>Criar desafio</h3><p>A duração começa ao criar. Cada jogador escolhe seu próprio personagem para participar.</p>
      <label>Nome do desafio<input disabled={busy} required minLength={3} maxLength={80} value={title} onChange={e => setTitle(e.target.value)} placeholder="Ex.: Semana dos dragões" /></label>
      <div className="comparison-controls"><label>Contagem<select aria-label="Contagem do desafio" disabled={busy} value={metric} onChange={e => setMetric(e.target.value)}><option value="valid_kills">Kills válidas</option><option value="total_kills">Kills totais</option></select></label><label>Duração<select aria-label="Duração do desafio" disabled={busy} value={duration} onChange={e => setDuration(e.target.value)}><option value="24">24 horas</option><option value="72">3 dias</option><option value="168">7 dias</option></select></label></div>
      <div className="challenge-goal-setting"><label className="challenge-goal-toggle"><input type="checkbox" disabled={busy} checked={withTarget} onChange={e => setWithTarget(e.target.checked)} /> Definir meta individual de kills</label>{withTarget && <label>Meta por participante<input aria-label="Meta de kills por participante" disabled={busy} required type="number" min={1} max={1_000_000_000} step={1} value={target} onChange={e => setTarget(e.target.value)} /></label>}<p className="comparison-note">Atingir a meta não encerra o desafio: o ranking continua até o prazo. A meta é fixa para todos os participantes.{withTarget && metric === "valid_kills" ? ` Capacidade máxima das criaturas selecionadas: ${selectedCapacity.toLocaleString("pt-BR")} kills. Cada personagem precisa ter progresso restante para pontuar.` : ""}</p>{withTarget && metric === "valid_kills" && selected.length > 0 && Number(target) > selectedCapacity && <p className="form-error">A meta excede as kills válidas disponíveis nas criaturas selecionadas.</p>}</div>
      <label>Buscar criaturas<input disabled={busy} type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Selecione os monstros de um respawn" /></label>
      <div className="challenge-selection-summary"><strong>{selected.length} / 100 criaturas selecionadas</strong>{!!selected.length && <button type="button" className="online-link" disabled={busy} onClick={() => setSelected([])}>Limpar seleção</button>}</div>
      <div className="challenge-creature-picker" role="group" aria-label="Criaturas do desafio">{creatures.filter(c => c.name.toLocaleLowerCase("pt-BR").includes(query.toLocaleLowerCase("pt-BR"))).map(c => <label key={c.id}><input type="checkbox" disabled={busy || selected.length >= 100 && !selected.includes(c.id)} checked={selected.includes(c.id)} onChange={e => setSelected(value => e.target.checked ? [...value, c.id] : value.filter(id => id !== c.id))} />{c.name}<small>{c.kills_required.toLocaleString("pt-BR")} para completar</small></label>)}</div>
      <p className="comparison-note">Os monstros e as metas ficam fixos após criar. Apenas registros feitos após cada participação e antes do prazo contam; progresso offline antigo fica de fora.</p>
      <div className="dialog-actions"><button disabled={busy || !selected.length || title.trim().length < 3 || invalidTarget}><Plus size={16} /> Criar e iniciar desafio</button><button type="button" className="online-secondary" disabled={busy} onClick={() => setCreating(false)}>Voltar</button></div>
    </form> : <>
      <div className="challenge-heading"><div><h3>Uma próxima conquista em conjunto</h3><p>Crie uma disputa ou participe com seu personagem.</p></div><button disabled={busy} onClick={() => setCreating(true)}><Plus size={17} /> Criar desafio</button></div>
      <div className="challenge-filters"><select aria-label="Filtrar desafios" disabled={busy} value={status} onChange={e => setStatus(e.target.value)}><option value="active">Em andamento</option><option value="ended">Encerrados</option><option value="all">Todos</option></select><label><input type="checkbox" checked={mineOnly} onChange={e => setMineOnly(e.target.checked)} /> Meus desafios</label><button className="online-secondary" disabled={busy} onClick={() => void action(() => refresh())}>Atualizar</button></div>
      <div className="challenge-list">{visible.map(item => <button key={item.id} className="challenge-list-card" disabled={busy} onClick={() => void action(async () => { setDetail(await api(`/online/challenges/${item.id}`)); setConfirmJoin(false); setConfirmCancel(false); })}><span className="online-badge">{statusName(item.status)}{item.joined ? " · Participando" : ""}</span><strong>{item.title}</strong><span>{metricName(item.metric)} · {item.creatures.length} criaturas</span><small><Target size={13} /> {item.target_kills ? `Meta: ${item.target_kills.toLocaleString("pt-BR")} kills por participante` : "Sem meta de kills"}</small><small>Até {date(item.ends_at)}</small><span className="challenge-list-cta"><Trophy size={15} /> Ver desafio e ranking</span></button>)}</div>
      {!busy && !visible.length && <div className="online-empty"><Swords size={28} /><h4>Nenhum desafio por aqui</h4><p>Crie o primeiro ou altere os filtros.</p></div>}
    </>}
  </section>;
}

function ChallengeContributions({ row }: { row: Participant }) {
  if (!row.creatures?.length) return null;
  return <details className="challenge-contributions"><summary>Ver contribuição por criatura</summary><ul>{row.creatures.map(creature => <li key={creature.id}><span>{creature.name}</span><strong>{creature.kills > 0 ? "+" : ""}{creature.kills.toLocaleString("pt-BR")}</strong></li>)}</ul><p>Saldo dos registros válidos neste desafio. Valores negativos representam correções; o placar final nunca fica abaixo de zero.</p></details>;
}
