import { useEffect, useId, useRef, useState } from 'react';
import './huntTransfer.css';

type Character = { id: number; name: string; world?: string|null; vocation?: string|null };
type TaskKills = { name: string; kills: number };
type SessionReview = {
  id: number; intervals: [string,string][]; total_kills: number;
  creatures: {name:string;kills:number}[]; xp_gain: number|null; balance: number|null;
};
type Preview = {
  token: string;
  source: { id: number; name: string };
  destination: { id: number; name: string };
  creatures: {
    name: string; catalog: 'bestiary' | 'bosstiary'; removed_kills: number; added_kills: number;
    source_before: number; source_after: number; destination_before: number; destination_after: number;
  }[];
  source_paw_fur: TaskKills[];
  destination_paw_fur: TaskKills[];
  significant_kills: number;
  total_kills: number;
  created_at: string;
  overlap_mode: "difference"|"distinct";
  difference: {fully_covered:boolean;discounted_hunt_ids:number[];discounted_kills:number;transferred_kills:number;duration_seconds:number;xp_gain:number|null;balance:number|null;loot:number|null;supplies:number|null}|null;
  source_hunt: SessionReview;
  overlapping_hunts: SessionReview[];
};
export type HuntTransferPanelProps = {
  characterId: number;
  huntId: number;
  request: <T>(path: string, options?: RequestInit) => Promise<T>;
  onTransferred: (result: {transferred:true;hunt_id:number;source_character_id:number;destination_character_id:number}) => Promise<void>;
  onBusyChange?: (busy: boolean) => void;
};
const number = (value: number) => value.toLocaleString('pt-BR');
const message = (error: unknown, fallback: string) => error instanceof Error ? error.message : fallback;
function conflict(error: unknown) {
  if (typeof error !== 'object' || error === null) return false;
  const value = error as { status?: number; statusCode?: number; response?: { status?: number }; message?: string };
  return Number(value.status ?? value.statusCode ?? value.response?.status) === 409 || /\b409\b/.test(value.message ?? '');
}

// A new hunt gets its own lifetime, so late responses cannot populate another hunt.
export default function HuntTransferPanel(props: HuntTransferPanelProps) {
  return <TransferPanel key={`${props.characterId}:${props.huntId}`} {...props} />;
}
function TransferPanel({ characterId, huntId, request, onTransferred, onBusyChange }: HuntTransferPanelProps) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [retry, setRetry] = useState(0);
  const [loadError, setLoadError] = useState('');
  const [destination, setDestination] = useState('');
  const [includeTasks, setIncludeTasks] = useState(false);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [distinctSessions, setDistinctSessions] = useState(false);
  const [overlapMode, setOverlapMode] = useState<'difference'|'distinct'>('difference');
  const [fullyCovered, setFullyCovered] = useState(false);
  const [pending, setPending] = useState<'preview' | 'transfer' | null>(null);
  const [error, setError] = useState('');
  const [stale, setStale] = useState(false);
  const [transferred, setTransferred] = useState(false);
  const alive = useRef(false);
  const version = useRef(0);
  const lock = useRef(false);
  const busyCallback = useRef(onBusyChange);
  busyCallback.current = onBusyChange;
  const busy = loading || pending !== null;
  useEffect(() => {
    alive.current = true;
    return () => { alive.current = false; version.current++; };
  }, []);
  useEffect(() => {
    busyCallback.current?.(busy);
    return () => { if (busy) busyCallback.current?.(false); };
  }, [busy]);
  useEffect(() => {
    if (!open || loaded) return;
    let active = true;
    setLoading(true);
    setLoadError('');
    void (async () => {
      try {
        const rows = await request<Character[]>('/characters');
        if (active) { setCharacters(rows.filter(row => row.id !== characterId)); setLoaded(true); }
      } catch (err) {
        if (active) setLoadError(message(err, 'Não foi possível carregar seus personagens.'));
      } finally { if (active) setLoading(false); }
    })();
    return () => { active = false; };
  }, [open, loaded, retry, request, characterId]);

  function invalidate() {
    version.current++;
    setPreview(null);
    setError('');
    setStale(false);
    setDistinctSessions(false);
  }
  async function submit(confirm: boolean) {
    if (lock.current || loading || !destination || transferred || (confirm && (!preview || stale || (preview.overlap_mode === 'distinct' && !!preview.overlapping_hunts?.length && !distinctSessions)))) return;
    lock.current = true;
    const current = ++version.current;
    const valid = () => alive.current && version.current === current;
    const fields = { destination_character_id: Number(destination), include_paw_fur: includeTasks, overlap_mode: overlapMode };
    setPending(confirm ? 'transfer' : 'preview');
    setError('');
    if (!confirm) { setPreview(null); setStale(false); setDistinctSessions(false); }
    let committed = false;
    try {
      const path = `/characters/${characterId}/hunt-analyser/imports/${huntId}/transfer`;
      if (confirm) {
        const result = await request<{ transferred: true; hunt_id: number; source_character_id: number; destination_character_id: number; fully_covered?:boolean }>(path, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...fields, token: preview!.token, confirm_distinct_sessions: distinctSessions }),
        });
        committed = true;
        if (!valid()) return;
        setTransferred(true);
        setFullyCovered(!!result.fully_covered);
        setPreview(null);
        await onTransferred(result);
      } else {
        const result = await request<Preview>(`${path}/preview`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(fields),
        });
        if (valid()) {
          if (result.source.id !== characterId || result.destination.id !== fields.destination_character_id || result.overlap_mode !== fields.overlap_mode || !result.token) {
            throw new Error('A prévia não corresponde aos personagens selecionados. Gere uma nova prévia.');
          }
          setPreview(result);
        }
      }
    } catch (err) {
      if (valid()) {
        if (committed) setError('A transferência foi concluída, mas não foi possível atualizar a tela. Reabra os detalhes da hunt.');
        else {
          setPreview(null);
          setDistinctSessions(false);
          setStale(conflict(err));
          setError(message(err, 'Não foi possível concluir a solicitação. Atualize a prévia e tente novamente.'));
        }
      }
    } finally {
      lock.current = false;
      if (valid()) setPending(null);
    }
  }
  const sum = (key: 'removed_kills' | 'added_kills', catalog?: 'bestiary' | 'bosstiary') =>
    preview?.creatures.filter(row => !catalog || row.catalog === catalog).reduce((total, row) => total + row[key], 0) ?? 0;

  return <section className="hunt-transfer" aria-label="Transferência de hunt">
    <button type="button" className="secondary small-button" aria-expanded={open} aria-controls={id} disabled={busy} onClick={() => setOpen(value => !value)}>Transferir para outro personagem</button>
    {open && <div id={id} className="hunt-transfer-panel" aria-busy={busy}>
      <h3>Transferir hunt</h3>
      <p>A origem terá toda a contribuição desta hunt retirada. No destino, o cálculo padrão desconta o que já foi registrado e aplica apenas a diferença.</p>
      {loadError && <div role="alert"><p className="hunt-transfer-error">{loadError}</p><button type="button" className="secondary small-button" disabled={busy} onClick={() => setRetry(value => value + 1)}>Tentar carregar novamente</button></div>}
      {loading && <p role="status">Carregando seus personagens…</p>}
      {loaded && !characters.length && <p role="status">Você precisa de outro personagem próprio para transferir esta hunt.</p>}
      {loaded && characters.length > 0 && !transferred && <>
        <label className="hunt-transfer-target" htmlFor={`${id}-target`}>Personagem de destino
          <select id={`${id}-target`} value={destination} disabled={busy} onChange={event => { invalidate(); setDestination(event.target.value); }}>
            <option value="">Selecione um personagem</option>
            {characters.map(character => <option key={character.id} value={character.id}>{[character.name,character.world,character.vocation].filter(Boolean).join(' · ')}</option>)}
          </select>
        </label>
        <label className="hunt-transfer-target">Quando os horários coincidirem
          <select value={overlapMode} disabled={busy} onChange={event => { invalidate(); setOverlapMode(event.target.value as 'difference'|'distinct'); }}>
            <option value="difference">Descontar o já registrado (padrão)</option>
            <option value="distinct">São sessões diferentes: manter ambas</option>
          </select>
        </label>
        <label className="hunt-transfer-checkbox"><input type="checkbox" checked={includeTasks} disabled={busy} onChange={event => { invalidate(); setIncludeTasks(event.target.checked); }} /><span>Contabilizar também nas tasks ativas do destino</span></label>
        <p className="hunt-transfer-note">As contagens desta hunt serão removidas das tasks da origem. No destino, só serão adicionadas às tasks ativas se você marcar a opção acima e confirmar a transferência.</p>
        <button type="button" className="secondary small-button" disabled={busy || !destination} onClick={() => void submit(false)}>{pending === 'preview' ? 'Gerando prévia…' : stale ? 'Atualizar prévia' : 'Gerar prévia'}</button>
      </>}
      {error && <p role="alert" className="hunt-transfer-error">{error}</p>}
      {preview && !transferred && <div className="hunt-transfer-preview">
        {!!preview.overlapping_hunts?.length && <section className="hunt-transfer-overlap" aria-label="Conferir horários coincidentes">
          <h4>Há hunts com horários coincidentes</h4>
          <p>{preview.difference ? 'O que já está no destino foi descontado. Todas as kills desta hunt serão retiradas da origem.' : 'Compare os relatórios. Use este modo somente para sessões diferentes; ele não desconta o analyser acumulado.'}</p>
          <SessionComparison title="Hunt a transferir" session={preview.source_hunt} />
          <div className="hunt-transfer-conflicts">{preview.overlapping_hunts.map(session => <SessionComparison key={session.id} title="Já registrada no destino" session={session} />)}</div>
          {preview.overlap_mode === 'distinct' && <label className="hunt-transfer-checkbox"><input type="checkbox" checked={distinctSessions} disabled={busy} onChange={event => setDistinctSessions(event.target.checked)} /><span>Conferi os relatórios: são sessões diferentes e quero manter ambas.</span></label>}
        </section>}
        {preview.difference && <div className="hunt-transfer-difference" role="status">
          <strong>{preview.difference.fully_covered ? 'Esta sessão já está integralmente no destino' : 'Somente a diferença será registrada no destino'}</strong>
          <span>{number(preview.difference.discounted_kills)} kills já registradas · +{number(preview.difference.transferred_kills)} kills a adicionar</span>
          {preview.difference.fully_covered ? <p>A hunt errada será retirada da origem, sem criar outra cópia ou alterar os registros do destino. A correção ficará no histórico de alterações.</p> : <span>XP: {preview.difference.xp_gain == null ? 'Indisponível' : number(preview.difference.xp_gain)} · Profit: {preview.difference.balance == null ? 'Indisponível' : `${number(preview.difference.balance)} gp`} · Tempo: {Math.floor(preview.difference.duration_seconds / 60)} min</span>}
        </div>}
        <div className="hunt-transfer-route">
          <div><small>Origem · remover</small><strong>{preview.source.name}</strong><span>−{number(sum('removed_kills'))} kills</span><small>Bestiary: −{number(sum('removed_kills', 'bestiary'))} · Bosses: −{number(sum('removed_kills', 'bosstiary'))}</small></div>
          <span className="hunt-transfer-arrow" aria-label="para">→</span>
          <div><small>Destino · adicionar</small><strong>{preview.destination.name}</strong><span>+{number(sum('added_kills'))} kills</span><small>Bestiary: +{number(sum('added_kills', 'bestiary'))} · Bosses: +{number(sum('added_kills', 'bosstiary'))}</small></div>
        </div>
        <p>{number(preview.total_kills)} kills na sessão · {number(preview.significant_kills)} kills válidas no histórico do destino, mantendo a data original</p>
        <details><summary>Contagens por criatura e boss ({preview.creatures.length})</summary>
          <ul className="hunt-transfer-creatures">{preview.creatures.map((row, index) => <li key={`${row.catalog}:${row.name}:${index}`}>
            <strong>{row.name} <small>{row.catalog === 'bosstiary' ? 'Bosstiary · boss' : 'Bestiary'}</small></strong>
            <span>Origem: {number(row.source_before)} → {number(row.source_after)} (−{number(row.removed_kills)})</span>
            <span>Destino: {number(row.destination_before)} → {number(row.destination_after)} (+{number(row.added_kills)})</span>
          </li>)}</ul>
          {!preview.creatures.length && <p>Nenhuma alteração de bestiary ou bosstiary.</p>}
        </details>
        <div className="hunt-transfer-tasks">
          <TaskSummary title="Tasks da origem · remover" rows={preview.source_paw_fur} direction="−" />
          {includeTasks ? <TaskSummary title="Tasks ativas do destino · adicionar" rows={preview.destination_paw_fur} direction="+" /> : <p>Tasks do destino: nenhuma kill será adicionada.</p>}
        </div>
        <button type="button" disabled={busy || stale || (preview.overlap_mode === 'distinct' && !!preview.overlapping_hunts?.length && !distinctSessions)} onClick={() => void submit(true)}>{pending === 'transfer' ? 'Transferindo…' : 'Confirmar transferência'}</button>
      </div>}
      {transferred && <p role="status" className="hunt-transfer-success">{fullyCovered ? 'Origem corrigida. A sessão já estava no destino e não foi duplicada.' : 'Hunt transferida com sucesso.'}</p>}
    </div>}
  </section>;
}

function SessionComparison({title,session}:{title:string;session:SessionReview}) {
  const date = (value:string) => new Date(value).toLocaleString('pt-BR');
  return <article className="hunt-transfer-session">
    <strong>{title} · #{session.id}</strong>
    {session.intervals.map(([start,end],index) => <span key={index}>{date(start)} → {date(end)}</span>)}
    <span>{number(session.total_kills)} kills · XP: {session.xp_gain === null ? 'Não informada' : number(session.xp_gain)} · Profit: {session.balance === null ? 'Não informado' : `${number(session.balance)} gp`}</span>
    <details><summary>Ver criaturas ({session.creatures.length})</summary><ul>{session.creatures.map(row => <li key={row.name}>{number(row.kills)}× {row.name}</li>)}</ul></details>
  </article>;
}
function TaskSummary({ title, rows, direction }: { title: string; rows: TaskKills[]; direction: string }) {
  return <div><strong>{title}</strong>{rows.length ? <ul>{rows.map((row, index) => <li key={`${row.name}:${index}`}>{row.name}: {direction}{number(row.kills)}</li>)}</ul> : <p>Nenhuma contagem afetada.</p>}</div>;
}
