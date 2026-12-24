import {requestJson} from './httpRequest.mjs';
import SystemLoading from './SystemLoading';
import {genderLabel} from './characterProfile.mjs';
import CreatureLoading from "./CreatureLoading";
import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, CircleUserRound, Check, ChevronRight, Eye, EyeOff, FileJson, Gem, Ghost, LoaderCircle, LockKeyhole, LogOut, Mail, MapPin, RefreshCw, ShieldCheck, Sparkles, Trophy, Upload, Users, X, Settings } from "lucide-react";
import { createClient, type SupabaseClient, type Session } from "@supabase/supabase-js";
import VocationIcon from "./VocationIcon";
import { ThemeControl } from "./Theme";
import BadgeCelebration from "./BadgeCelebration";
import WeeklyTaskReminder from "./WeeklyTaskReminder";
import { weeklyReminderLoginKey } from "./weeklyReminderSession";
const CommunityChallenges = React.lazy(() => import("./CommunityChallenges"));
const CommunityLeaderboard = React.lazy(() => import("./CommunityLeaderboard"));
const AchievementsPanel = React.lazy(() => import("./Achievements").then(module => ({ default: module.AchievementsPanel })));

import MarketCollectors from './MarketCollectors';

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
  const data = await requestJson<any>((import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000") + path, {
    ...options, headers: { "Content-Type": "application/json", Authorization: `Bearer ${token ?? ""}` },
  });
  if (options.method && options.method.toUpperCase() !== "GET") window.dispatchEvent(new Event("tracker:progress-saved"));
  return data;
}

export function OnlineGate({ children }: { children: React.ReactNode }) {
  const [ready, setReady] = useState(false);
  const [appearanceOpen, setAppearanceOpen] = useState(false);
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

  useEffect(() => {
    const deleted = (event: Event) => {
      const detail = (event as CustomEvent<{status:string;message:string}>).detail;
      identity.current = undefined;
      setSession(null); setMember(null); setPasswordMode(false); setError("");
      setNotice(detail?.message || "A exclusão definitiva da conta foi solicitada.");
      void client?.auth.signOut({scope:"local"}).catch(() => {});
    };
    window.addEventListener("tracker:account-deleted", deleted);
    return () => window.removeEventListener("tracker:account-deleted", deleted);
  }, []);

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

  if (!ready) return <SystemLoading error={error}/>;
  if (ready && !enabled) return <>{children}</>;
  if (session && member && !passwordMode) return <OnlineContext.Provider value={true}><AdminContext.Provider value={member.is_admin}><div className="online-shell">
    <React.Suspense fallback={null}>{member.is_admin&&<MarketCollectors request={onlineApi}/>}</React.Suspense>
    <GuildAccount member={member} onImported={() => window.dispatchEvent(new Event("tracker:characters-changed"))} />
    <React.Fragment key={session.user.id}>{children}</React.Fragment>
    <WeeklyTaskReminder key={weeklyReminderLoginKey(session.user.id, session.access_token, session.user.last_sign_in_at)} loginKey={weeklyReminderLoginKey(session.user.id, session.access_token, session.user.last_sign_in_at)} api={onlineApi} renderDialog={(content, close, saving) => <AccountDialog label="Atualização semanal das Weekly Tasks" onClose={close} busy={saving}>{content}</AccountDialog>} />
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
    <div className="auth-access-intro"><span>TIBIA TRACKER</span></div>
    <section className="auth-form-panel" aria-label="Acesso à conta">
      <button type="button" className="icon-button auth-settings-trigger" aria-label="Configurações de aparência" onClick={() => setAppearanceOpen(true)}><Settings size={19}/></button>
      <div className="auth-heading"><span className="auth-symbol">{passwordMode ? <LockKeyhole size={22} /> : recovering ? <Mail size={22} /> : <Users size={22} />}</span>
        <h1>{waiting ? "Conectando à sua conta" : passwordMode ? "Defina sua senha" : recovering ? "Recuperar acesso" : "Entrar na sua conta"}</h1>
        <p>{passwordMode ? "Escolha uma senha com pelo menos 12 caracteres." : recovering ? "Informe o e-mail da sua conta." : "Acompanhe seus personagens, conquistas e hunts."}</p>
      </div>
      {error && <p role="alert" className="online-alert error">{error}</p>}
      {notice && <p role="status" className="online-alert success">{notice}</p>}
      {waiting ? <div className="auth-waiting">{!error && <CreatureLoading label="Validando acesso…" />}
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
    {appearanceOpen && <AccountDialog label="Configurações de aparência" busy={false} onClose={() => setAppearanceOpen(false)}><div className="account-dialog-content"><h3>Aparência</h3><p>Preferência salva neste dispositivo.</p><ThemeControl/><button className="small-button" onClick={() => setAppearanceOpen(false)}>Concluir</button></div></AccountDialog>}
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


type ImportPreview = {
  name: string; entries: number; valid_kills: number; exported_at: string;
  character: { name: string; world: string | null; level: number; vocation: string | null;gender?:string|null };
  summary: { creatures: number; creatures_started: number; completed: number; animus_masteries?: number; echo_wardens: number; charm_points: number; bosses: number; boss_points: number };
  unknown: { name: string }[];
};

function GuildAccount({ member, onImported }: { member: { email: string; is_admin: boolean }; onImported: () => void }) {
  const [open, setOpen] = useState(false);
  const [accountSlot,setAccountSlot]=useState<HTMLElement|null>(null);
  useEffect(()=>{const find=()=>setAccountSlot(document.getElementById('tracker-account-controls'));find();const observer=new MutationObserver(find);observer.observe(document.body,{childList:true,subtree:true});return()=>observer.disconnect()},[]);
  const [communityMode, setCommunityMode] = useState(false);
  const [challengesOpen, setChallengesOpen] = useState(false);
  const [achievementsOpen, setAchievementsOpen] = useState(false);
  const [leaderboardOpen, setLeaderboardOpen] = useState(false);
  const [initialProfileId, setInitialProfileId] = useState<number>();
  const [challengesBusy, setChallengesBusy] = useState(false);
  const [preferredId, setPreferredId] = useState<number>();
  const [snapshot, setSnapshot] = useState<unknown>(null);
  const [importPublic, setImportPublic] = useState(true);
  useEffect(()=>{const close=()=>setOpen(false);window.addEventListener('tracker:open-preferences',close);return()=>window.removeEventListener('tracker:open-preferences',close)},[]);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [members, setMembers] = useState<{ id: number; email: string; active: boolean }[]>([]);
  const [tab, setTab] = useState<"guild" | "import" | "members">("guild");
  const [filename, setFilename] = useState("");
  const [memberLoaded, setMemberLoaded] = useState(false);
  const [memberLoading,setMemberLoading]=useState(false);
  useEffect(() => {
    const openImport = () => { setCommunityMode(false); setTab("import"); setOpen(true); setError(""); setNotice(""); };
    window.addEventListener("tracker:open-import", openImport);
    return () => window.removeEventListener("tracker:open-import", openImport);
  }, []);
  useEffect(() => {
    const openCommunity = () => {setOpen(false)};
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
    const manageSharing = () => {setAchievementsOpen(false);window.dispatchEvent(new Event("tracker:open-preferences"));};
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
    setMemberLoading(true);
    void onlineApi("/online/members").then(value => { if (!stopped) { setMembers(value); setMemberLoaded(true); } })
      .catch(err => { if (!stopped) setError(err.message); }).finally(() => { if (!stopped) setMemberLoading(false); });
    return () => { stopped = true; };
  }, [open, tab, member.is_admin]);
  async function perform(action: () => Promise<void>) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { await action(); } catch (err) { setError(err instanceof Error ? err.message : "Falha na operação"); }
    finally { setBusy(false); }
  }
  return <>
    <BadgeCelebration api={onlineApi} />
    {accountSlot?createPortal(<div className="online-bar-actions"><span className="online-account-email" title={member.email}>{member.email}</span>{member.is_admin && <span className="online-badge admin">Admin</span>}
        {member.is_admin && <button className="online-secondary online-invite-shortcut" aria-label="Convidar usuários" title="Convidar usuários" onClick={() => { setCommunityMode(false); setTab("members"); setOpen(true); setError(""); setNotice(""); }}><Mail size={16} /><span className="online-invite-label">Convidar</span></button>}
        <button className="online-secondary" aria-label="Minha conta" title="Minha conta" onClick={() => { setInitialProfileId(undefined); setCommunityMode(false); setTab("guild"); setError(""); setNotice(""); setOpen(true); }}><CircleUserRound size={19} /><span>Minha conta</span></button>

      </div>,accountSlot):<div className="guild-account-bar"><div className="online-bar-brand"><ShieldCheck size={19}/><span>Tibia <b>Tracker</b></span></div><div className="online-bar-actions"><span className="online-account-email" title={member.email}>{member.email}</span>{member.is_admin && <span className="online-badge admin">Admin</span>}
        {member.is_admin && <button className="online-secondary online-invite-shortcut" aria-label="Convidar usuários" title="Convidar usuários" onClick={() => { setCommunityMode(false); setTab("members"); setOpen(true); setError(""); setNotice(""); }}><Mail size={16} /><span className="online-invite-label">Convidar</span></button>}
        <button className="online-secondary" aria-label="Minha conta" title="Minha conta" onClick={() => { setInitialProfileId(undefined); setCommunityMode(false); setTab("guild"); setError(""); setNotice(""); setOpen(true); }}><CircleUserRound size={19} /><span>Minha conta</span></button>

      </div></div>}
    {leaderboardOpen && <AccountDialog label="Ranking da comunidade" busy={false} onClose={() => setLeaderboardOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">COMUNIDADE · PERSONAGENS PÚBLICOS</span><h2>Ranking</h2><p>Encontre seu lugar e sua próxima conquista.</p></div><button className="online-icon" aria-label="Fechar ranking" onClick={() => setLeaderboardOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content"><React.Suspense fallback={<CreatureLoading label="Carregando ranking…" />}><CommunityLeaderboard api={onlineApi} onProfile={id => { setLeaderboardOpen(false); window.dispatchEvent(new CustomEvent("tracker:open-community",{detail:{profileId:id}})); }} /></React.Suspense></div>
    </AccountDialog>}
    {achievementsOpen && <AccountDialog label="Minhas conquistas" busy={false} onClose={() => setAchievementsOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">SUA JORNADA · BADGES</span><h2>Minhas conquistas</h2><p>Cada marco merece ser reconhecido.</p></div><button className="online-icon" aria-label="Fechar conquistas" onClick={() => setAchievementsOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content"><React.Suspense fallback={<CreatureLoading label="Carregando conquistas…" />}><AchievementsPanel api={onlineApi} /></React.Suspense></div>
    </AccountDialog>}
    {challengesOpen && <AccountDialog label="Desafios da comunidade" busy={challengesBusy} onClose={() => setChallengesOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">COMUNIDADE · BETA</span><h2>Desafios</h2><p>Cada criatura conta para uma nova conquista.</p></div><button className="online-icon" disabled={challengesBusy} aria-label="Fechar desafios" onClick={() => setChallengesOpen(false)}><X size={20} /></button></header>
      <div className="account-dialog-content"><React.Suspense fallback={<CreatureLoading label="Carregando desafios…" />}><CommunityChallenges api={onlineApi} preferredId={preferredId} onBusy={setChallengesBusy} /></React.Suspense></div>
    </AccountDialog>}
    {open && <AccountDialog label={communityMode ? "Perfis da comunidade" : "Minha conta"} busy={busy} onClose={() => setOpen(false)}>
      <header className="account-dialog-header"><div><span className="online-eyebrow">TIBIA TRACKER</span><h2>{communityMode ? "Perfis da comunidade" : "Minha conta"}</h2><p>{communityMode ? "Conheça os personagens e compare suas jornadas." : member.email}</p></div><button className="online-icon" disabled={busy} aria-label={communityMode ? "Fechar comunidade" : "Fechar minha conta"} title="Fechar" onClick={() => setOpen(false)}><X size={20} /></button></header>
      {!communityMode && <nav className="account-tabs" aria-label="Gestão da conta">
        <button aria-pressed={tab === "guild"} disabled={busy} onClick={() => { setTab("guild"); setError(""); setNotice(""); }}><Users size={17} /> Comunidade</button>
        <button aria-pressed={tab === "import"} disabled={busy} onClick={() => { setTab("import"); setError(""); setNotice(""); }}><Upload size={17} /> Importar progresso</button>
        {member.is_admin && <button aria-pressed={tab === "members"} disabled={busy} onClick={() => { setTab("members"); setError(""); setNotice(""); }}><ShieldCheck size={17} /> Usuários e convites</button>}
      </nav>}
      <div className="account-dialog-content">
      {error && <p role="alert" className="online-alert error">{error}</p>}{notice && <p role="status" className="online-alert success">{notice}</p>}
      {tab === "guild" && <section className="online-section"><h3>Perfis da comunidade</h3><p>Explore os personagens em uma página completa, com resumo, equipamentos e comparação.</p><button onClick={()=>window.dispatchEvent(new Event("tracker:open-community"))}><Users size={18}/> Abrir comunidade</button></section>}
      {tab==='guild'&&<footer className="account-session"><button className="online-secondary" onClick={()=>{setOpen(false);window.dispatchEvent(new Event('tracker:open-preferences'))}}><Settings size={17}/>Configurações</button><button className="online-secondary" onClick={()=>void client?.auth.signOut()}><LogOut size={17}/>Sair da conta</button></footer>}
      {tab === "import" && <section className="online-section"><div className="online-section-heading"><div><h3>Trazer meu progresso offline</h3><p>Selecione o JSON exportado pelo tracker.</p></div></div>
      <label className={`online-file-picker ${busy ? "is-busy" : ""}`}><FileJson size={32} strokeWidth={1.5} /><strong>{filename || "Selecionar exportação JSON"}</strong><span>{busy ? "Processando arquivo…" : "Arquivo .json · até 8 MB"}</span>
      <input disabled={busy} type="file" accept=".json,application/json" aria-label="Exportação do tracker" onChange={event => {
        const file = event.target.files?.[0]; setImportPublic(true); setPreview(null); setPreviewOpen(false); setSnapshot(null);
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
        <div className="online-section-heading"><div><h3>Convites e usuários</h3><p>{memberLoaded ? `${members.filter(row => row.active).length} usuários ativos` : <CreatureLoading compact label="Carregando usuários…" />}</p></div>
          <button className="online-icon" title="Atualizar membros" aria-label="Atualizar membros" disabled={busy||memberLoading} onClick={() => void perform(async () => { setMembers(await onlineApi("/online/members")); setMemberLoaded(true); })}><RefreshCw size={18} className={busy||memberLoading ? "online-spinner" : ""} /></button>
        </div>
        <form className="online-invite-form" onSubmit={event => {
          event.preventDefault();if(memberLoading)return;
          const form = event.currentTarget;
          const email = String(new FormData(form).get("email"));
          void perform(async () => {
            await onlineApi("/online/invites", { method: "POST", body: JSON.stringify({ email }) });
            setNotice("Convite enviado por e-mail."); form.reset();
            try { setMembers(await onlineApi("/online/members")); setMemberLoaded(true); }
            catch { setNotice("Convite enviado por e-mail. Atualize a lista para consultar o novo usuário."); }
          });
        }}><label htmlFor="guild-invite-email">Convidar usuário</label><div><input id="guild-invite-email" disabled={busy||memberLoading} name="email" type="email" required placeholder="usuario@exemplo.com" /><button disabled={busy||memberLoading}><Mail size={16} /> Enviar convite</button></div></form>
        {memberLoaded && members.length === 0 && <div className="online-empty"><Users size={28} /><h4>Nenhum convite enviado</h4><p>Os usuários convidados aparecerão aqui.</p></div>}
        <div className="guild-character-list">{members.map(row => <div className="guild-member-row" key={row.id}><span className="guild-member-email">{row.email}</span><span className={`online-badge ${row.active ? "active" : "suspended"}`}>{row.active ? "Ativo" : "Suspenso"}</span>
          <button className="online-secondary" disabled={busy||memberLoading} onClick={() => void perform(async () => {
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
        <div className="import-character"><VocationIcon vocation={preview.character.vocation} size="md" /><div><h3>{preview.character.name}</h3><p><MapPin size={13} /> {preview.character.world || "Mundo não informado"} <span>·</span> Nível {preview.character.level || "—"}</p><small>{preview.character.vocation || "Vocação não informada"} · {genderLabel(preview.character.gender)}</small></div><span className="online-badge">Novo personagem</span></div>
        <div className="import-preview-metrics">
          <div><ShieldCheck size={19} /><strong>{preview.summary.creatures_started.toLocaleString("pt-BR")}</strong><span>Criaturas com kills</span><small>{preview.summary.completed.toLocaleString("pt-BR")} completas</small></div>
          <div><Sparkles size={19} /><strong>{preview.summary.charm_points.toLocaleString("pt-BR")}</strong><span>Charm Points</span><small>Incluindo Echo Warden</small></div>
          <div><Ghost size={19} /><strong>{preview.summary.echo_wardens.toLocaleString("pt-BR")}</strong><span>Echo Wardens</span><small>Marcados no arquivo</small></div>
          <div><Gem size={19} /><strong>{(preview.summary.animus_masteries ?? 0).toLocaleString("pt-BR")}</strong><span>Animus Mastery</span><small>Marcados no arquivo</small></div>
          <div><Trophy size={19} /><strong>{preview.summary.boss_points.toLocaleString("pt-BR")}</strong><span>Boss Points</span><small>{preview.summary.bosses.toLocaleString("pt-BR")} bosses no arquivo</small></div>
        </div>
        <div className="import-valid-kills"><span>Kills válidas do Bestiary</span><strong>{preview.valid_kills.toLocaleString("pt-BR")}</strong><small>Excedentes ao total necessário de cada criatura são desconsiderados.</small></div>
        <p className="import-file-info"><FileJson size={16} /><span>{filename}<small>Exportado em {new Date(preview.exported_at).toLocaleString("pt-BR")}</small></span></p>
        <label className="visibility-choice"><span><input type="checkbox" checked={importPublic} disabled={busy} onChange={event=>setImportPublic(event.target.checked)}/> Personagem público na comunidade</span><small>Outros usuários poderão ver seu progresso e compará-lo. Desmarque para importar como privado. Essa preferência pode ser alterada em Configurações.</small></label>
        <p className="online-note">Este progresso será seu ponto de partida. O histórico de hunts offline não será importado e não contará retroativamente para os desafios.</p>
        {preview.unknown.length > 0 && <p className="online-alert error" role="alert">Não é possível importar: {preview.unknown.length} registros fora do catálogo. Atualize o catálogo e tente novamente.<br />{preview.unknown.slice(0, 15).map(row => row.name).join(", ")}{preview.unknown.length > 15 ? "…" : ""}</p>}
      </div>
      <footer className="import-preview-footer"><button className="online-secondary" disabled={busy} onClick={() => { setPreviewOpen(false); setError(""); }}><ArrowLeft size={16} /> Voltar</button>
        <button disabled={busy || preview.unknown.length > 0} onClick={() => void perform(async () => {
          await onlineApi("/online/imports/confirm", { method: "POST", body: JSON.stringify({...snapshot as Record<string,unknown>,guild_public:importPublic}) });
          setPreviewOpen(false); setPreview(null); setSnapshot(null); setFilename(""); setNotice("Personagem importado. Acesse Seus personagens para selecioná-lo."); onImported();
        })}>{busy ? <LoaderCircle size={16} className="online-spinner" /> : <Check size={16} />}{busy ? "Importando…" : "Confirmar importação"}</button>
      </footer>
    </AccountDialog>}
  </>;
}
