import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, Check, ChevronRight, Eye, EyeOff, FileJson, Ghost, LoaderCircle, LockKeyhole, LogOut, Mail, MapPin, RefreshCw, ShieldCheck, Sparkles, Trophy, Upload, Users, X } from "lucide-react";
import { createClient, type SupabaseClient, type Session } from "@supabase/supabase-js";
import type { CommunityComparisonData } from "./CommunityComparison";
import { PublicBadges, type PublicBadgeSet } from "./PublicBadges";
import VocationIcon from "./VocationIcon";
import BadgeCelebration from "./BadgeCelebration";
const CommunityChallenges = React.lazy(() => import("./CommunityChallenges"));
const CommunityComparison = React.lazy(() => import("./CommunityComparison"));
const CommunityLeaderboard = React.lazy(() => import("./CommunityLeaderboard"));
const AchievementsPanel = React.lazy(() => import("./Achievements").then(module => ({ default: module.AchievementsPanel })));

let client: SupabaseClient | null = null;
const OnlineContext = createContext(false);
const AdminContext = createContext(false);
export function useOnline() { return useContext(OnlineContext); }
export function useAdmin() { return useContext(AdminContext); }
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
  if (options.method && options.method.toUpperCase() !== "GET") window.dispatchEvent(new Event("tracker:progress-saved"));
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
  const [recovering, setRecovering] = useState(false);
  const [email, setEmail] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const identity = useRef<string | undefined>(undefined);
  useEffect(() => {
    let stopped = false;
    let unsubscribe = () => {};
    void onlineApi("/online/config").then(async config => {
      if (stopped) return;
      setEnabled(config.enabled);
      if (config.enabled) {
        client = createClient(config.url, config.anon_key);
        const subscription = client.auth.onAuthStateChange((event, value) => {
          if (!stopped) {
            if (identity.current !== value?.user.id) { setMember(null); identity.current = value?.user.id; }
            setSession(value);
            if (event === "PASSWORD_RECOVERY") setPasswordMode(true);
          }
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
      .catch(err => { if (!stopped) { setMember(null); setError(err.message); } });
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
  if (session && member && !passwordMode) return <OnlineContext.Provider value={true}><AdminContext.Provider value={member.is_admin}><div className="online-shell">
    <GuildAccount member={member} onImported={() => window.dispatchEvent(new Event("tracker:characters-changed"))} />
    <React.Fragment key={session.user.id}>{children}</React.Fragment>
  </div></AdminContext.Provider></OnlineContext.Provider>;
  const waiting = !ready || (!!session && !member && !passwordMode);
  return <main className="auth-shell">
    <aside className="auth-journal">
    <div className="auth-brand"><ShieldCheck size={32} strokeWidth={1.7} /><div><strong>Tibia Tracker</strong><span>Sua evolução em cada hunt</span></div></div>
    <div className="auth-editorial"><span className="auth-kicker">BESTIARY · BOSSTIARY · HUNTS</span><h2>Seu diário<br />de caça.</h2><p>Do primeiro Cave Rat ao próximo boss.<br />Um lugar para acompanhar cada conquista.</p></div>
    <LoginSpecimen />
    <p className="auth-journal-foot">Planeje. Explore. Complete.</p>
    </aside>
    <div className="auth-access">
    <div className="auth-access-intro"><span>TIBIA TRACKER</span><span>ACESSO PESSOAL</span></div>
    <section className="auth-form-panel" aria-label="Acesso à conta">
      <div className="auth-heading"><span className="auth-symbol">{passwordMode ? <LockKeyhole size={22} /> : recovering ? <Mail size={22} /> : <Users size={22} />}</span>
        <h1>{waiting ? "Conectando à sua conta" : passwordMode ? "Defina sua senha" : recovering ? "Recuperar acesso" : "Entrar na sua conta"}</h1>
        <p>{passwordMode ? "Escolha uma senha com pelo menos 12 caracteres." : recovering ? "Informe o e-mail da sua conta." : "Acompanhe seus personagens, conquistas e hunts."}</p>
      </div>
      {error && <p role="alert" className="online-alert error">{error}</p>}
      {notice && <p role="status" className="online-alert success">{notice}</p>}
      {waiting ? <div className="auth-waiting">{!error && <><LoaderCircle className="online-spinner" size={22} /><span>Validando acesso…</span></>}
        {error && <button type="button" className="online-secondary" onClick={() => session ? void client?.auth.signOut() : window.location.reload()}>Tentar novamente</button>}
      </div> : recovering ? <form className="auth-form" onSubmit={async event => {
        event.preventDefault(); if (!client || busy) return;
        const email = String(new FormData(event.currentTarget).get("email"));
        setBusy(true); setError(""); setNotice("");
        try {
          const result = await client.auth.resetPasswordForEmail(email, { redirectTo: window.location.origin });
          if (result.error) throw result.error;
          setNotice("Se o e-mail estiver cadastrado, você receberá as instruções de recuperação.");
        } catch (err) { setError(err instanceof Error ? err.message : "Falha ao enviar recuperação"); }
        finally { setBusy(false); }
      }}>
        <label htmlFor="recovery-email">E-mail</label><input id="recovery-email" name="email" type="email" required autoComplete="email" value={email} onChange={event => setEmail(event.target.value)} placeholder="voce@exemplo.com" />
        <button className="auth-submit" disabled={busy}>{busy ? <LoaderCircle size={17} className="online-spinner" /> : <Mail size={17} />} Enviar recuperação</button>
      </form> : <form className="auth-form" onSubmit={submit}>
        {!passwordMode && <><label htmlFor="login-email">E-mail</label><input id="login-email" name="email" type="email" required autoComplete="username" value={email} onChange={event => setEmail(event.target.value)} placeholder="voce@exemplo.com" /></>}
        <div className="auth-password-label"><label htmlFor="login-password">{passwordMode ? "Nova senha" : "Senha"}</label>
          {!passwordMode && <button type="button" className="online-link" onClick={() => { setRecovering(true); setError(""); setNotice(""); }}>Esqueci minha senha</button>}
        </div>
        <div className="auth-password"><input id="login-password" name="password" type={showPassword ? "text" : "password"} required minLength={passwordMode ? 12 : 1} autoComplete={passwordMode ? "new-password" : "current-password"} />
          <button type="button" className="online-icon" aria-label={showPassword ? "Ocultar senha" : "Mostrar senha"} title={showPassword ? "Ocultar senha" : "Mostrar senha"} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button>
        </div>
        <button className="auth-submit" disabled={busy}>{busy ? <LoaderCircle size={17} className="online-spinner" /> : passwordMode ? <Check size={17} /> : <ChevronRight size={17} />}{busy ? "Aguarde…" : passwordMode ? "Salvar senha" : "Entrar"}</button>
      </form>}
      {recovering && <button className="online-link auth-back" disabled={busy} onClick={() => { setRecovering(false); setError(""); setNotice(""); }}><ArrowLeft size={15} /> Voltar para o login</button>}
      {session && <button className="online-link auth-back" onClick={() => void client?.auth.signOut()}><LogOut size={15} /> Sair da conta</button>}
    </section>
    <p className="auth-footer"><LockKeyhole size={13} /> Acesso por convite durante a fase de testes.</p>
    </div>
  </main>;
}

function LoginSpecimen() {
  const entries = [
    { name: "Dragon", family: "Dragon", sprite: "dragon" },
    { name: "Giant Spider", family: "Vermin", sprite: "giantspider" },
    { name: "Demon", family: "Demon", sprite: "demon" },
  ];
  const [index, setIndex] = useState(0);
  const item = entries[index];
  return <section className="auth-specimen" aria-label="Criaturas de Tibia">
    <div className="auth-specimen-heading"><span>REGISTRO DE CAMPO</span><span>Nº {String(index + 1).padStart(2, "0")}</span></div>
    <div className="auth-specimen-art" key={item.sprite}><span className="auth-specimen-crosshair" /><img src={`https://static.tibia.com/images/library/${item.sprite}.gif`} alt="" onError={event => { event.currentTarget.hidden = true; }} /><ShieldCheck className="auth-specimen-fallback" size={64} /></div>
    <div className="auth-specimen-caption"><div><small>{item.family}</small><strong>{item.name}</strong></div><button type="button" aria-label="Próxima criatura" title="Próxima criatura" onClick={() => setIndex(value => (value + 1) % entries.length)}><ChevronRight size={20} /></button></div>
    <div className="auth-specimen-tabs" aria-label="Escolher criatura">{entries.map((entry, i) => <button key={entry.sprite} type="button" aria-label={entry.name} aria-pressed={index === i} onClick={() => setIndex(i)} />)}</div>
  </section>;
}

function AccountDialog({ children, onClose, busy, label = "Minha conta" }: { children: React.ReactNode; onClose: () => void; busy: boolean; label?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); return () => ref.current?.close(); }, []);
  return createPortal(<dialog ref={ref} className="account-dialog" aria-label={label} onCancel={event => { event.preventDefault(); if (!busy) onClose(); }}>
    {children}
  </dialog>, document.body);
}

type GuildCharacter = { id: number; name: string; world: string | null; level: number; vocation: string | null; public: boolean; owned: boolean; badges_public?: boolean };
type ProgressRow = { name: string; kills: number; kills_required: number; echo_warden_completed?: boolean };

function GuildDirectory({ preferredId, initialProfileId }: { preferredId?: number; initialProfileId?: number }) {
  const profileHeading = useRef<HTMLDivElement>(null);
  const [characters, setCharacters] = useState<GuildCharacter[]>([]);
  const [profile, setProfile] = useState<{ character: GuildCharacter; bestiary: ProgressRow[]; bosstiary: ProgressRow[]; badges?: PublicBadgeSet } | null>(null);
  const [comparison, setComparison] = useState<CommunityComparisonData | null>(null);
  const [mine, setMine] = useState("");
  const [tab, setTab] = useState<"bestiary" | "bosstiary">("bestiary");
  const [filter, setFilter] = useState("progress");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [sharingNotice, setSharingNotice] = useState("");
  useEffect(() => { if (profile) profileHeading.current?.scrollIntoView({ block: "start" }); }, [profile?.character.id, comparison]);
  useEffect(() => {
    let stopped = false;
    setBusy(true); setError(""); setProfile(null); setComparison(null);
    void onlineApi("/online/characters").then(async (value: GuildCharacter[]) => {
      if (stopped) return;
      setCharacters(value); setLoaded(true);
      if (initialProfileId) {
        const result = await onlineApi(`/online/profiles/${initialProfileId}`);
        if (stopped) return;
        setProfile(result);
        const own = value.filter(row => row.owned && row.id !== initialProfileId);
        const isOwnProfile = value.some(row => row.id === initialProfileId && row.owned);
        const selected = isOwnProfile ? undefined : own.find(row => row.id === preferredId) ?? (own.length === 1 ? own[0] : undefined);
        setMine(selected ? String(selected.id) : "");
        if (selected) {
          const compared = await onlineApi(`/online/profiles/${initialProfileId}/compare?mine=${selected.id}`);
          if (!stopped) setComparison(compared);
        }
      }
    })
      .catch(err => { if (!stopped) setError(err.message); }).finally(() => { if (!stopped) setBusy(false); });
    return () => { stopped = true; };
  }, [preferredId, initialProfileId]);
  async function action(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true); setError(""); setSharingNotice("");
    try { await work(); } catch (err) { setError(err instanceof Error ? err.message : "Falha ao carregar perfil"); setProfile(null); setComparison(null); }
    finally { setBusy(false); }
  }
  const owned = characters.filter(row => row.owned);
  const rows = profile?.[tab].filter(row => filter === "all" || row.kills > 0) ?? [];
  return <section className="guild-directory online-section">
    <div className="online-section-heading"><div><h3>Compare sua próxima conquista</h3><p>Escolha um personagem para comparar Bestiary, Bosstiary e Echo Wardens.</p><p>{characters.length} personagens disponíveis · apenas perfis públicos e seus personagens</p></div>
      <button className="online-icon" title="Atualizar personagens" aria-label="Atualizar personagens" disabled={busy} onClick={() => void action(async () => { setCharacters(await onlineApi("/online/characters")); setLoaded(true); setProfile(null); setComparison(null); })}><RefreshCw size={18} className={busy ? "online-spinner" : ""} /></button>
    </div>
    <input className="online-search" type="search" value={search} onChange={event => setSearch(event.target.value)} aria-label="Buscar personagem da comunidade" placeholder="Buscar personagem ou mundo" />
    {!!owned.length && <p className="comparison-note" id="badge-sharing-help">Ative Exibir badges para compartilhar as conquistas daquele personagem no perfil e nos comparativos. Ao torná-lo privado, a exibição é desativada.</p>}
    {error && <p role="alert" className="form-error">{error}</p>}
    {sharingNotice && <p role="status" className="online-alert success">{sharingNotice}</p>}
    {!loaded && busy && <div className="online-empty"><LoaderCircle size={22} className="online-spinner" /><p>Carregando personagens…</p></div>}
    {loaded && characters.length === 0 && <div className="online-empty"><Users size={28} /><h4>Nenhum personagem por aqui</h4><p>Crie seu personagem no tracker ou importe um progresso offline.</p></div>}
    <div className="guild-character-list">{characters.filter(row => `${row.name} ${row.world ?? ""}`.toLocaleLowerCase("pt-BR").includes(search.toLocaleLowerCase("pt-BR"))).map(row => <div className="guild-character-row" key={row.id}>
      <VocationIcon vocation={row.vocation} size="md" />
      <div className="guild-character-info"><strong>{row.name} {row.owned && <small className="online-badge">Seu personagem</small>}</strong><span>{row.world || "Mundo não informado"} · Nível {row.level || "—"} · {row.vocation || "Vocação não informada"} · {row.public ? "Público na comunidade" : "Privado"}</span></div>
      <div className="guild-character-actions">
        {!row.owned && <button disabled={busy || !owned.length} onClick={() => void action(async () => {
          setComparison(null);
          const own = owned.find(item => item.id === preferredId) ?? (owned.length === 1 ? owned[0] : undefined);
          setMine(own ? String(own.id) : "");
          setProfile(await onlineApi(`/online/profiles/${row.id}`));
          if (own) setComparison(await onlineApi(`/online/profiles/${row.id}/compare?mine=${own.id}`));
        })}>Comparar <ChevronRight size={15} /></button>}
        {row.owned && <label className="online-checkbox"><input type="checkbox" disabled={busy} checked={row.public} onChange={event => {
          const isPublic = event.target.checked;
          void action(async () => {
            await onlineApi(`/online/characters/${row.id}/visibility`, { method: "PATCH", body: JSON.stringify({ public: isPublic }) });
            setCharacters(await onlineApi("/online/characters"));
            setProfile(null); setComparison(null);
          });
        }} /> Público</label>}
        {row.owned && <label className="online-checkbox"><input type="checkbox" aria-describedby="badge-sharing-help" disabled={busy || !row.public} checked={!!row.badges_public} onChange={event => {
          const shared = event.target.checked;
          void action(async () => {
            await onlineApi(`/online/characters/${row.id}/badges-visibility`, { method: "PATCH", body: JSON.stringify({ public: shared }) });
            setCharacters(await onlineApi("/online/characters")); setProfile(null); setComparison(null);
            setSharingNotice(shared ? `Os badges de ${row.name} agora aparecem no perfil público e nos comparativos.` : `A exibição pública dos badges de ${row.name} foi desativada.`);
          });
        }} /> Exibir badges</label>}
        <button className="online-secondary" disabled={busy} onClick={() => void action(async () => {
          setComparison(null); setMine(""); setProfile(await onlineApi(`/online/profiles/${row.id}`));
        })}>Ver progresso <ChevronRight size={15} /></button>
      </div>
    </div>)}</div>
    {profile && <>
      <div ref={profileHeading} className="online-profile-heading"><h4 className="character-heading"><VocationIcon vocation={profile.character.vocation} />{profile.character.name}</h4><button className="online-link" disabled={busy} onClick={() => { setProfile(null); setComparison(null); }}>Fechar progresso</button></div>
      {!comparison && profile.badges && <PublicBadges key={profile.character.id} badges={profile.badges} name={profile.character.name} />}
      <div className="online-segments" role="tablist" aria-label="Catálogo do personagem">
        <button role="tab" aria-selected={tab === "bestiary"} onClick={() => setTab("bestiary")}>Bestiary</button>
        <button role="tab" aria-selected={tab === "bosstiary"} onClick={() => setTab("bosstiary")}>Bosstiary</button>
      </div>
      <div className="dialog-actions">
        <select aria-label="Meu personagem para comparar" disabled={busy} value={mine} onChange={event => { setMine(event.target.value); setComparison(null); }}>
          <option value="">Comparar com meu personagem…</option>
          {owned.filter(row => row.id !== profile.character.id).map(row => <option value={row.id} key={row.id}>{row.name}</option>)}
        </select>
        <button disabled={busy || !mine} onClick={() => void action(async () => setComparison(await onlineApi(`/online/profiles/${profile.character.id}/compare?mine=${mine}`)))}>Comparar</button>
        {!comparison && <select aria-label="Filtrar progresso" value={filter} onChange={event => setFilter(event.target.value)}><option value="progress">Com progresso</option><option value="all">Todas as criaturas</option></select>}
      </div>
      {comparison ? <React.Suspense fallback={<p role="status">Carregando comparativo…</p>}><CommunityComparison key={`${mine}:${profile.character.id}:${tab}`} data={comparison} tab={tab} /></React.Suspense> : <div className="guild-progress-table"><table>
        <thead><tr><th>Criatura</th><th>Kills / Meta</th>{tab === "bestiary" && <th>Echo Warden</th>}</tr></thead>
        <tbody>{rows.map(row => <tr key={row.name}><td>{row.name}</td><td>{row.kills.toLocaleString("pt-BR")} / {row.kills_required}</td>{tab === "bestiary" && <td>{row.echo_warden_completed ? "Sim" : "Não"}</td>}</tr>)}</tbody>
      </table></div>}
    </>}
  </section>;
}

type ImportPreview = {
  name: string; entries: number; valid_kills: number; exported_at: string;
  character: { name: string; world: string | null; level: number; vocation: string | null };
  summary: { creatures: number; creatures_started: number; completed: number; echo_wardens: number; charm_points: number; bosses: number; boss_points: number };
  unknown: { name: string }[];
};

function GuildAccount({ member, onImported }: { member: { email: string; is_admin: boolean }; onImported: () => void }) {
  const [open, setOpen] = useState(false);
  const [communityMode, setCommunityMode] = useState(false);
  const [challengesOpen, setChallengesOpen] = useState(false);
  const [achievementsOpen, setAchievementsOpen] = useState(false);
  const [leaderboardOpen, setLeaderboardOpen] = useState(false);
  const [initialProfileId, setInitialProfileId] = useState<number>();
  const [challengesBusy, setChallengesBusy] = useState(false);
  const [preferredId, setPreferredId] = useState<number>();
  const [snapshot, setSnapshot] = useState<unknown>(null);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [members, setMembers] = useState<{ id: number; email: string; active: boolean }[]>([]);
  const [tab, setTab] = useState<"guild" | "import" | "members">("guild");
  const [filename, setFilename] = useState("");
  const [memberLoaded, setMemberLoaded] = useState(false);
  useEffect(() => {
    const openImport = () => { setCommunityMode(false); setTab("import"); setOpen(true); setError(""); setNotice(""); };
    window.addEventListener("tracker:open-import", openImport);
    return () => window.removeEventListener("tracker:open-import", openImport);
  }, []);
  useEffect(() => {
    const openCommunity = (event: Event) => {
      setPreferredId((event as CustomEvent<{ characterId?: number }>).detail?.characterId);
      setInitialProfileId(undefined);
      setCommunityMode(true); setTab("guild"); setOpen(true); setError(""); setNotice("");
    };
    window.addEventListener("tracker:open-community", openCommunity);
    return () => window.removeEventListener("tracker:open-community", openCommunity);
  }, []);
  useEffect(() => {
    const showRanking = (event: Event) => { setPreferredId((event as CustomEvent<{ characterId?: number }>).detail?.characterId); setLeaderboardOpen(true); };
    window.addEventListener("tracker:open-leaderboard", showRanking);
    return () => window.removeEventListener("tracker:open-leaderboard", showRanking);
  }, []);
  useEffect(() => {
    const openChallenges = (event: Event) => {
      setPreferredId((event as CustomEvent<{ characterId?: number }>).detail?.characterId);
      setChallengesOpen(true);
    };
    window.addEventListener("tracker:open-challenges", openChallenges);
    return () => window.removeEventListener("tracker:open-challenges", openChallenges);
  }, []);
  useEffect(() => {
    const showAchievements = () => setAchievementsOpen(true);
    const manageSharing = () => { setAchievementsOpen(false); setInitialProfileId(undefined); setCommunityMode(true); setTab("guild"); setOpen(true); setError(""); setNotice(""); };
    window.addEventListener("tracker:open-achievements", showAchievements);
    window.addEventListener("tracker:manage-badge-sharing", manageSharing);
    return () => { window.removeEventListener("tracker:open-achievements", showAchievements); window.removeEventListener("tracker:manage-badge-sharing", manageSharing); };
  }, []);
  useEffect(() => {
    const openInvites = () => {
      if (!member.is_admin) return;
      setCommunityMode(false); setTab("members"); setOpen(true); setError(""); setNotice("");
    };
    window.addEventListener("tracker:open-invites", openInvites);
    return () => window.removeEventListener("tracker:open-invites", openInvites);
  }, [member.is_admin]);
  useEffect(() => {
    if (!open || tab !== "members" || !member.is_admin) return;
    let stopped = false;
    setBusy(true);
    void onlineApi("/online/members").then(value => { if (!stopped) { setMembers(value); setMemberLoaded(true); } })
      .catch(err => { if (!stopped) setError(err.message); }).finally(() => { if (!stopped) setBusy(false); });
    return () => { stopped = true; };
  }, [open, tab, member.is_admin]);
  async function perform(action: () => Promise<void>) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { await action(); } catch (err) { setError(err instanceof Error ? err.message : "Falha na operação"); }
    finally { setBusy(false); }
  }
  return <>
    <BadgeCelebration api={onlineApi} />
    <div className="guild-account-bar">
      <div className="online-bar-brand"><ShieldCheck size={19} /><span>Tibia <b>Tracker</b></span></div>
      <div className="online-bar-actions"><span className="online-account-email" title={member.email}>{member.email}</span>{member.is_admin && <span className="online-badge admin">Admin</span>}
        {member.is_admin && <button className="online-secondary online-invite-shortcut" aria-label="Convidar usuários" title="Convidar usuários" onClick={() => { setCommunityMode(false); setTab("members"); setOpen(true); setError(""); setNotice(""); }}><Mail size={16} /><span className="online-invite-label">Convidar</span></button>}
        <button className="online-secondary" onClick={() => { setInitialProfileId(undefined); setCommunityMode(false); setOpen(true); }}><Users size={16} /> Minha conta</button>
        <button className="online-icon" title="Sair da conta" aria-label="Sair da conta" onClick={() => void client?.auth.signOut()}><LogOut size={17} /></button>
      </div>
    </div>
    {leaderboardOpen && <AccountDialog label="Ranking da comunidade" busy={false} onClose={() => setLeaderboardOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">COMUNIDADE · PERSONAGENS PÚBLICOS</span><h2>Ranking</h2><p>Encontre seu lugar e sua próxima conquista.</p></div><button className="online-icon" aria-label="Fechar ranking" onClick={() => setLeaderboardOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content"><React.Suspense fallback={<p role="status">Carregando ranking…</p>}><CommunityLeaderboard api={onlineApi} onProfile={id => { setLeaderboardOpen(false); setInitialProfileId(id); setCommunityMode(true); setTab("guild"); setOpen(true); setError(""); setNotice(""); }} /></React.Suspense></div>
    </AccountDialog>}
    {achievementsOpen && <AccountDialog label="Minhas conquistas" busy={false} onClose={() => setAchievementsOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">SUA JORNADA · BADGES</span><h2>Minhas conquistas</h2><p>Cada marco merece ser reconhecido.</p></div><button className="online-icon" aria-label="Fechar conquistas" onClick={() => setAchievementsOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content"><React.Suspense fallback={<p role="status">Carregando conquistas…</p>}><AchievementsPanel api={onlineApi} /></React.Suspense></div>
    </AccountDialog>}
    {challengesOpen && <AccountDialog label="Desafios da comunidade" busy={challengesBusy} onClose={() => setChallengesOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">COMUNIDADE · BETA</span><h2>Desafios</h2><p>Cada criatura conta para uma nova conquista.</p></div><button className="online-icon" disabled={challengesBusy} aria-label="Fechar desafios" onClick={() => setChallengesOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content"><React.Suspense fallback={<p role="status">Carregando desafios…</p>}><CommunityChallenges api={onlineApi} preferredId={preferredId} onBusy={setChallengesBusy} /></React.Suspense></div>
    </AccountDialog>}
    {open && <AccountDialog label={communityMode ? "Comparar personagens" : "Minha conta"} busy={busy} onClose={() => setOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">TIBIA TRACKER</span><h2>{communityMode ? "Comparar personagens" : "Minha conta"}</h2><p>{communityMode ? "Sua evolução ganha uma nova perspectiva." : member.email}</p></div><button className="online-icon" disabled={busy} aria-label={communityMode ? "Fechar comparação" : "Fechar minha conta"} title="Fechar" onClick={() => setOpen(false)}><X size={20} /></button></header>
      {!communityMode && <nav className="account-tabs" aria-label="Gestão da conta">
        <button aria-pressed={tab === "guild"} disabled={busy} onClick={() => { setTab("guild"); setError(""); setNotice(""); }}><Users size={17} /> Comunidade</button>
        <button aria-pressed={tab === "import"} disabled={busy} onClick={() => { setTab("import"); setError(""); setNotice(""); }}><Upload size={17} /> Importar progresso</button>
        {member.is_admin && <button aria-pressed={tab === "members"} disabled={busy} onClick={() => { setTab("members"); setError(""); setNotice(""); }}><ShieldCheck size={17} /> Usuários e convites</button>}
      </nav>}
      <div className="account-dialog-content">
      {error && <p role="alert" className="online-alert error">{error}</p>}{notice && <p role="status" className="online-alert success">{notice}</p>}
      {tab === "guild" && <GuildDirectory preferredId={preferredId} initialProfileId={initialProfileId} />}
      {tab === "import" && <section className="online-section"><div className="online-section-heading"><div><h3>Trazer meu progresso offline</h3><p>Selecione o JSON exportado pelo tracker.</p></div></div>
      <label className={`online-file-picker ${busy ? "is-busy" : ""}`}><FileJson size={32} strokeWidth={1.5} /><strong>{filename || "Selecionar exportação JSON"}</strong><span>{busy ? "Processando arquivo…" : "Arquivo .json · até 8 MB"}</span>
      <input disabled={busy} type="file" accept=".json,application/json" aria-label="Exportação do tracker" onChange={event => {
        const file = event.target.files?.[0]; setPreview(null); setPreviewOpen(false); setSnapshot(null);
        event.target.value = "";
        setFilename(file?.name ?? "");
        if (file) void perform(async () => {
          if (file.size > 8_000_000) throw new Error("Arquivo muito grande (máximo 8 MB).");
          const value = JSON.parse(await file.text()); setSnapshot(value);
          setPreview(await onlineApi("/online/imports/preview", { method: "POST", body: JSON.stringify(value) }));
          setPreviewOpen(true);
        });
      }} /></label>
      {preview && <>
        <div className="online-import-summary"><strong>{preview.name}</strong><span>{preview.entries} registros encontrados</span><button className="online-secondary" disabled={busy} onClick={() => setPreviewOpen(true)}><Eye size={16} /> Revisar prévia</button></div>
      </>}
      </section>}
      {tab === "members" && member.is_admin && <section className="online-section">
        <div className="online-section-heading"><div><h3>Convites e usuários</h3><p>{memberLoaded ? `${members.filter(row => row.active).length} usuários ativos` : "Carregando usuários…"}</p></div>
          <button className="online-icon" title="Atualizar membros" aria-label="Atualizar membros" disabled={busy} onClick={() => void perform(async () => { setMembers(await onlineApi("/online/members")); setMemberLoaded(true); })}><RefreshCw size={18} className={busy ? "online-spinner" : ""} /></button>
        </div>
        <form className="online-invite-form" onSubmit={event => {
          event.preventDefault();
          const form = event.currentTarget;
          const email = String(new FormData(form).get("email"));
          void perform(async () => {
            await onlineApi("/online/invites", { method: "POST", body: JSON.stringify({ email }) });
            setNotice("Convite enviado por e-mail."); form.reset();
            try { setMembers(await onlineApi("/online/members")); setMemberLoaded(true); }
            catch { setNotice("Convite enviado por e-mail. Atualize a lista para consultar o novo usuário."); }
          });
        }}><label htmlFor="guild-invite-email">Convidar usuário</label><div><input id="guild-invite-email" name="email" type="email" required placeholder="usuario@exemplo.com" /><button disabled={busy}><Mail size={16} /> Enviar convite</button></div></form>
        {memberLoaded && members.length === 0 && <div className="online-empty"><Users size={28} /><h4>Nenhum convite enviado</h4><p>Os usuários convidados aparecerão aqui.</p></div>}
        <div className="guild-character-list">{members.map(row => <div className="guild-member-row" key={row.id}><span className="guild-member-email">{row.email}</span><span className={`online-badge ${row.active ? "active" : "suspended"}`}>{row.active ? "Ativo" : "Suspenso"}</span>
          <button className="online-secondary" disabled={busy} onClick={() => void perform(async () => {
            await onlineApi(`/online/members/${row.id}`, { method: "PATCH", body: JSON.stringify({ active: !row.active }) });
            setMembers(await onlineApi("/online/members"));
          })}>{row.active ? "Suspender" : "Reativar"}</button></div>)}</div>
      </section>}
      </div>
    </AccountDialog>}
    {previewOpen && preview && <AccountDialog label="Prévia da importação" busy={busy} onClose={() => setPreviewOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">IMPORTAÇÃO OFFLINE</span><h2>Confira seu personagem</h2><p>Nada foi importado ainda.</p></div><button className="online-icon" aria-label="Fechar prévia da importação" disabled={busy} onClick={() => setPreviewOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content import-preview-content">
        {error && <p role="alert" className="online-alert error">{error}</p>}
        <div className="import-character"><VocationIcon vocation={preview.character.vocation} size="md" /><div><h3>{preview.character.name}</h3><p><MapPin size={13} /> {preview.character.world || "Mundo não informado"} <span>·</span> Nível {preview.character.level || "—"}</p><small>{preview.character.vocation || "Vocação não informada"}</small></div><span className="online-badge">Novo personagem</span></div>
        <div className="import-preview-metrics">
          <div><ShieldCheck size={19} /><strong>{preview.summary.creatures_started.toLocaleString("pt-BR")}</strong><span>Criaturas com kills</span><small>{preview.summary.completed.toLocaleString("pt-BR")} completas</small></div>
          <div><Sparkles size={19} /><strong>{preview.summary.charm_points.toLocaleString("pt-BR")}</strong><span>Charm Points</span><small>Incluindo Echo Warden</small></div>
          <div><Ghost size={19} /><strong>{preview.summary.echo_wardens.toLocaleString("pt-BR")}</strong><span>Echo Wardens</span><small>Marcados no arquivo</small></div>
          <div><Trophy size={19} /><strong>{preview.summary.boss_points.toLocaleString("pt-BR")}</strong><span>Boss Points</span><small>{preview.summary.bosses.toLocaleString("pt-BR")} bosses no arquivo</small></div>
        </div>
        <div className="import-valid-kills"><span>Kills válidas do Bestiary</span><strong>{preview.valid_kills.toLocaleString("pt-BR")}</strong><small>Excedentes ao total necessário de cada criatura são desconsiderados.</small></div>
        <p className="import-file-info"><FileJson size={16} /><span>{filename}<small>Exportado em {new Date(preview.exported_at).toLocaleString("pt-BR")}</small></span></p>
        <p className="online-note">Este progresso será seu ponto de partida. O histórico de hunts offline não será importado e não contará retroativamente para os desafios.</p>
        {preview.unknown.length > 0 && <p className="online-alert error" role="alert">Não é possível importar: {preview.unknown.length} registros fora do catálogo. Atualize o catálogo e tente novamente.<br />{preview.unknown.slice(0, 15).map(row => row.name).join(", ")}{preview.unknown.length > 15 ? "…" : ""}</p>}
      </div>
      <footer className="import-preview-footer"><button className="online-secondary" disabled={busy} onClick={() => { setPreviewOpen(false); setError(""); }}><ArrowLeft size={16} /> Voltar</button>
        <button disabled={busy || preview.unknown.length > 0} onClick={() => void perform(async () => {
          await onlineApi("/online/imports/confirm", { method: "POST", body: JSON.stringify(snapshot) });
          setPreviewOpen(false); setPreview(null); setSnapshot(null); setFilename(""); setNotice("Personagem importado. Acesse Seus personagens para selecioná-lo."); onImported();
        })}>{busy ? <LoaderCircle size={16} className="online-spinner" /> : <Check size={16} />}{busy ? "Importando…" : "Confirmar importação"}</button>
      </footer>
    </AccountDialog>}
  </>;
}
