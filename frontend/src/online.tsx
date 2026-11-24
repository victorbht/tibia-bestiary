import React, { useEffect, useState } from "react";
import { createClient, type SupabaseClient, type Session } from "@supabase/supabase-js";

let client: SupabaseClient | null = null;
export async function accessToken() {
  return client ? (await client.auth.getSession()).data.session?.access_token : undefined;
}

async function onlineApi(path: string, options: RequestInit = {}) {
  const token = await accessToken();
  const response = await fetch((import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000") + path, {
    ...options, headers: { "Content-Type": "application/json", Authorization: `Bearer ${token ?? ""}` },
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Dados inválidos. Confira o arquivo e os campos informados.");
  return data;
}

export function OnlineGate({ children }: { children: React.ReactNode }) {
  const [ready, setReady] = useState(false);
  const [enabled, setEnabled] = useState(false);
  const [session, setSession] = useState<Session | null>(null);
  const [passwordMode, setPasswordMode] = useState(/type=(invite|recovery)/.test(window.location.hash));
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [member, setMember] = useState<{ email: string; is_admin: boolean } | null>(null);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let stopped = false;
    let unsubscribe = () => {};
    void onlineApi("/online/config").then(async config => {
      if (stopped) return;
      setEnabled(config.enabled);
      if (config.enabled) {
        client = createClient(config.url, config.anon_key);
        const subscription = client.auth.onAuthStateChange((event, value) => {
          if (!stopped) { setSession(value); setMember(null); if (event === "PASSWORD_RECOVERY") setPasswordMode(true); }
        });
        unsubscribe = () => subscription.data.subscription.unsubscribe();
        const result = await client.auth.getSession();
        if (!stopped) setSession(result.data.session);
      }
      if (!stopped) setReady(true);
    }).catch(err => { if (!stopped) setError(err.message); });
    return () => { stopped = true; unsubscribe(); };
  }, []);
  useEffect(() => {
    if (!session) return;
    let stopped = false;
    void onlineApi("/online/me").then(value => { if (!stopped) setMember(value); })
      .catch(err => { if (!stopped) setError(err.message); });
    return () => { stopped = true; };
  }, [session]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!client || busy) return;
    const form = new FormData(event.currentTarget);
    setBusy(true); setError(""); setNotice("");
    try {
      const password = String(form.get("password") ?? "");
      const result = passwordMode
        ? await client.auth.updateUser({ password })
        : await client.auth.signInWithPassword({ email: String(form.get("email")), password });
      if (result.error) throw result.error;
      setPasswordMode(false);
      window.history.replaceState({}, "", window.location.pathname);
    } catch (err) { setError(err instanceof Error ? err.message : "Falha ao entrar"); }
    finally { setBusy(false); }
  }

  if (ready && !enabled) return <>{children}</>;
  if (session && member && !passwordMode) return <>
    <GuildAccount member={member} onImported={() => setRevision(value => value + 1)} />
    <React.Fragment key={`${session.user.id}:${revision}`}>{children}</React.Fragment>
  </>;
  return <main className="online-access"><h1>Tibia Bestiary · Guild</h1>
    {error && <p role="alert" className="form-error">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {!ready ? <p>Conectando ao serviço…</p> : <>
      <form className="dialog-stack" onSubmit={submit}>
        {!passwordMode && <label>E-mail<input name="email" type="email" required autoComplete="username" /></label>}
        <label>{passwordMode ? "Definir senha" : "Senha"}<input name="password" type="password" required minLength={passwordMode ? 12 : 1} autoComplete={passwordMode ? "new-password" : "current-password"} /></label>
        <button disabled={busy || (!!session && !member)}>{passwordMode ? "Salvar senha" : "Entrar"}</button>
      </form>
      {!passwordMode && <form className="dialog-stack" onSubmit={async event => {
        event.preventDefault(); if (!client || busy) return;
        const email = String(new FormData(event.currentTarget).get("email"));
        setBusy(true); setError("");
        const result = await client.auth.resetPasswordForEmail(email, { redirectTo: window.location.origin });
        if (result.error) setError(result.error.message); else setNotice("Se o e-mail estiver cadastrado, você receberá as instruções de recuperação.");
        setBusy(false);
      }}><label>Recuperar acesso<input name="email" type="email" required /></label><button disabled={busy}>Enviar recuperação</button></form>}
      {session && <button onClick={() => void client?.auth.signOut()}>Sair</button>}
    </>}
  </main>;
}

type GuildCharacter = { id: number; name: string; world: string | null; level: number; vocation: string | null; public: boolean; owned: boolean };
type ProgressRow = { name: string; kills: number; kills_required: number; echo_warden_completed?: boolean };
type ComparisonRow = { name: string; mine: number; theirs: number; required: number; difference: number; my_echo: boolean | null; their_echo: boolean | null };

function GuildDirectory() {
  const [characters, setCharacters] = useState<GuildCharacter[]>([]);
  const [profile, setProfile] = useState<{ character: GuildCharacter; bestiary: ProgressRow[]; bosstiary: ProgressRow[] } | null>(null);
  const [comparison, setComparison] = useState<{ mine: string; theirs: string; bestiary: ComparisonRow[]; bosstiary: ComparisonRow[];
    summaries: Record<"bestiary" | "bosstiary", { my_points: number; their_points: number; my_completed: number; their_completed: number }> } | null>(null);
  const [mine, setMine] = useState("");
  const [tab, setTab] = useState<"bestiary" | "bosstiary">("bestiary");
  const [filter, setFilter] = useState("progress");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function action(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true); setError("");
    try { await work(); } catch (err) { setError(err instanceof Error ? err.message : "Falha ao carregar perfil"); setProfile(null); setComparison(null); }
    finally { setBusy(false); }
  }
  const owned = characters.filter(row => row.owned);
  const rows = profile?.[tab].filter(row => filter === "all" || row.kills > 0) ?? [];
  const comparisons = comparison?.[tab].filter(row => filter === "all" || row.mine > 0 || row.theirs > 0) ?? [];
  return <section className="dialog-stack guild-directory">
    <h3>Personagens da guild</h3>
    <button disabled={busy} onClick={() => void action(async () => { setCharacters(await onlineApi("/online/characters")); setProfile(null); setComparison(null); })}>Atualizar personagens</button>
    {error && <p role="alert" className="form-error">{error}</p>}
    <div className="preview-list">{characters.map(row => <div className="preview-row" key={row.id}>
      <span><strong>{row.name}</strong><br />{row.world} · Nível {row.level} · {row.public ? "Público na guild" : "Privado"}</span>
      <div className="dialog-actions">
        {row.owned && <label><input type="checkbox" disabled={busy} checked={row.public} onChange={event => {
          const isPublic = event.target.checked;
          void action(async () => {
            await onlineApi(`/online/characters/${row.id}/visibility`, { method: "PATCH", body: JSON.stringify({ public: isPublic }) });
            setCharacters(await onlineApi("/online/characters"));
          });
        }} /> Visível para a guild</label>}
        <button disabled={busy} onClick={() => void action(async () => {
          setComparison(null); setProfile(await onlineApi(`/online/profiles/${row.id}`));
        })}>Ver progresso</button>
      </div>
    </div>)}</div>
    {profile && <>
      <h4>{profile.character.name}</h4>
      <div className="dialog-actions" role="tablist" aria-label="Catálogo do personagem">
        <button role="tab" aria-selected={tab === "bestiary"} onClick={() => setTab("bestiary")}>Bestiary</button>
        <button role="tab" aria-selected={tab === "bosstiary"} onClick={() => setTab("bosstiary")}>Bosstiary</button>
      </div>
      <div className="dialog-actions">
        <select aria-label="Meu personagem para comparar" value={mine} onChange={event => { setMine(event.target.value); setComparison(null); }}>
          <option value="">Comparar com meu personagem…</option>
          {owned.filter(row => row.id !== profile.character.id).map(row => <option value={row.id} key={row.id}>{row.name}</option>)}
        </select>
        <button disabled={busy || !mine} onClick={() => void action(async () => setComparison(await onlineApi(`/online/profiles/${profile.character.id}/compare?mine=${mine}`)))}>Comparar</button>
        <select aria-label="Filtrar progresso" value={filter} onChange={event => setFilter(event.target.value)}><option value="progress">Com progresso</option><option value="all">Todas as criaturas</option></select>
      </div>
      {comparison && <p>{comparison.mine}: {comparison[tab].filter(row => row.difference > 0).length} à frente · {comparison[tab].filter(row => row.difference < 0).length} atrás · {comparison[tab].filter(row => row.difference === 0).length} empatadas</p>}
      {comparison && <p>{tab === "bestiary" ? "Charm Points (com Echo)" : "Boss Points"}: {comparison.summaries[tab].my_points} / {comparison.summaries[tab].their_points} · Completos: {comparison.summaries[tab].my_completed} / {comparison.summaries[tab].their_completed}</p>}
      <div className="guild-progress-table"><table>
        <thead><tr><th>Criatura</th>{comparison ? <><th>{comparison.mine}</th><th>{comparison.theirs}</th><th>Diferença</th></> : <th>Kills / Meta</th>}<th>Echo Warden</th></tr></thead>
        <tbody>{comparison ? comparisons.map(row => <tr key={row.name} className={`bazaar-row ${row.difference > 0 ? "ahead" : row.difference < 0 ? "behind" : "equal"}`}>
          <td>{row.name}</td><td>{row.mine.toLocaleString("pt-BR")} / {row.required}</td><td>{row.theirs.toLocaleString("pt-BR")} / {row.required}</td><td>{row.difference > 0 ? "+" : ""}{row.difference}</td>
          <td>{tab === "bestiary" ? `${row.my_echo ? "Sim" : "Não"} / ${row.their_echo ? "Sim" : "Não"}` : "Não se aplica"}</td>
        </tr>) : rows.map(row => <tr key={row.name}><td>{row.name}</td><td>{row.kills.toLocaleString("pt-BR")} / {row.kills_required}</td><td>{tab === "bestiary" ? row.echo_warden_completed ? "Sim" : "Não" : "Não se aplica"}</td></tr>)}</tbody>
      </table></div>
    </>}
  </section>;
}

function GuildAccount({ member, onImported }: { member: { email: string; is_admin: boolean }; onImported: () => void }) {
  const [open, setOpen] = useState(false);
  const [snapshot, setSnapshot] = useState<unknown>(null);
  const [preview, setPreview] = useState<{ name: string; entries: number; valid_kills: number; unknown: { name: string }[] } | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [members, setMembers] = useState<{ id: number; email: string; active: boolean }[]>([]);
  async function perform(action: () => Promise<void>) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { await action(); } catch (err) { setError(err instanceof Error ? err.message : "Falha na operação"); }
    finally { setBusy(false); }
  }
  return <section className="guild-account">
    <span>{member.email}</span><button onClick={() => setOpen(!open)}>Minha conta / Guild</button>
    <button onClick={() => void client?.auth.signOut()}>Sair</button>
    {open && <div className="dialog-stack">
      {error && <p role="alert" className="form-error">{error}</p>}{notice && <p role="status">{notice}</p>}
      <h3>Importar progresso offline</h3>
      <GuildDirectory />
      <input disabled={busy} type="file" accept=".json,application/json" aria-label="Exportação do tracker" onChange={event => {
        const file = event.target.files?.[0]; setPreview(null); setSnapshot(null);
        if (file) void perform(async () => {
          if (file.size > 8_000_000) throw new Error("Arquivo muito grande (máximo 8 MB).");
          const value = JSON.parse(await file.text()); setSnapshot(value);
          setPreview(await onlineApi("/online/imports/preview", { method: "POST", body: JSON.stringify(value) }));
        });
      }} />
      {preview && <>
        <p>{preview.name} · {preview.entries} registros · {preview.valid_kills.toLocaleString("pt-BR")} kills válidas</p>
        <p>Este progresso será o ponto de partida, sem pontuação retroativa. Suas hunts offline não serão importadas.</p>
        {preview.unknown.length > 0 && <p className="form-error">Fora do catálogo: {preview.unknown.map(row => row.name).join(", ")}</p>}
        <button disabled={busy || preview.unknown.length > 0} onClick={() => void perform(async () => {
          await onlineApi("/online/imports/confirm", { method: "POST", body: JSON.stringify(snapshot) });
          setPreview(null); setSnapshot(null); setNotice("Personagem importado."); onImported();
        })}>Confirmar importação</button>
      </>}
      {member.is_admin && <>
        <h3>Membros da guild</h3>
        <form className="dialog-actions" onSubmit={event => {
          event.preventDefault(); const email = String(new FormData(event.currentTarget).get("email"));
          void perform(async () => { await onlineApi("/online/invites", { method: "POST", body: JSON.stringify({ email }) }); setNotice("Convite enviado por e-mail."); });
        }}><input name="email" type="email" required aria-label="E-mail do convidado" /><button disabled={busy}>Convidar</button></form>
        <button disabled={busy} onClick={() => void perform(async () => setMembers(await onlineApi("/online/members")))}>Carregar membros</button>
        {members.map(row => <div className="dialog-actions" key={row.id}><span>{row.email} · {row.active ? "Ativo" : "Suspenso"}</span>
          <button disabled={busy} onClick={() => void perform(async () => {
            await onlineApi(`/online/members/${row.id}`, { method: "PATCH", body: JSON.stringify({ active: !row.active }) });
            setMembers(await onlineApi("/online/members"));
          })}>{row.active ? "Suspender" : "Reativar"}</button></div>)}
      </>}
    </div>}
  </section>;
}
