import AccountAppearancePicker,{UserFrame} from './CharacterFrame';
import CreatureLoading from "./CreatureLoading";
import React, { useEffect, useState } from "react";
import { ArrowLeft, ChevronRight, Eye, Gem, Ghost, RefreshCw, Search, ShieldCheck, Sparkles, Swords, Trophy, Users } from "lucide-react";
import VocationIcon from "./VocationIcon";
import { PublicBadges, type PublicBadgeSet } from "./PublicBadges";
import type { CommunityComparisonData } from "./CommunityComparison";
const CommunityComparison = React.lazy(() => import("./CommunityComparison"));
type Character = { id: number; name: string; world: string | null; level: number; vocation: string | null; owned: boolean; public: boolean; badges_public?: boolean; frame_id?: string|null; profile_key?: string; profile_name?: string };
type Row = { name: string; kills: number; kills_required: number; completed: boolean; image_url?: string; animus_mastery?: boolean; animus_xp_bonus?: number; echo_warden_completed?: boolean; total_charm_points_earned?: number; boss_points_earned?: number };
type Profile = { character: Character; bestiary: Row[]; bosstiary: Row[]; badges?: PublicBadgeSet };
type Api = (path: string, options?: RequestInit) => Promise<any>;
const key = (character: Character) => character.profile_key ?? `character:${character.id}`;
const number = (value: number) => value.toLocaleString("pt-BR");

export default function CommunityDirectory({ api, preferredId, initialProfileId }: { api: Api; preferredId?: number; initialProfileId?: number }) {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [account, setAccount] = useState<string | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [comparison, setComparison] = useState<CommunityComparisonData | null>(null);
  const [mine, setMine] = useState("");
  const [tab, setTab] = useState<"bestiary" | "bosstiary">("bestiary");
  const [search, setSearch] = useState("");
  const [creatureSearch, setCreatureSearch] = useState("");
  const [filter, setFilter] = useState("progress");
  const [page, setPage] = useState(1);
  const [busy, setBusy] = useState(true);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [identity,setIdentity]=useState<{id:number;badges:PublicBadgeSet}|null>(null);
  const [identityError,setIdentityError]=useState(false);
  useEffect(() => {
    let stopped = false;
    setBusy(true); setError("");
    void api("/online/characters").then(async (items: Character[]) => {
      if (stopped) return;
      setCharacters(items); setLoaded(true);
      if (initialProfileId) {
        const character = items.find(item => item.id === initialProfileId);
        if (character) {
          setAccount(key(character));
          const result = await api(`/online/profiles/${character.id}`);
          if (!stopped) { setProfile(result); setMine(String(items.find(item => item.owned && item.id === preferredId && item.id !== character.id)?.id ?? "")); }
        }
      }
    }).catch(err => { if (!stopped) setError(err.message); }).finally(() => { if (!stopped) setBusy(false); });
    return () => { stopped = true; };
  }, [api, initialProfileId, preferredId]);
  useEffect(() => { if (tab === "bosstiary" && (filter === "echo" || filter === "animus")) setFilter("progress"); }, [tab, filter]);
  useEffect(() => setPage(1), [tab, filter, creatureSearch, profile?.character.id]);
  async function action(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true); setError(""); setNotice("");
    try { await work(); } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível carregar este perfil."); }
    finally { setBusy(false); }
  }
  const owned = characters.filter(item => item.owned);
  const groups = Array.from(new Set(characters.map(key))).map(id => {
    const members = characters.filter(item => key(item) === id);
    return { id, members, name: members[0].profile_name ?? members[0].name, owned: members[0].owned };
  }).sort((a, b) => Number(b.owned) - Number(a.owned) || a.name.localeCompare(b.name, "pt-BR"));
  const selected = groups.find(group => group.id === account);
  const roster = selected?.members ?? [];
  const representative=roster[0];
  useEffect(()=>{let live=true;setIdentity(null);setIdentityError(false);if(representative)api(`/online/profiles/${representative.id}/identity`).then(value=>{if(live)setIdentity({id:representative.id,badges:value.badges})}).catch(()=>{if(live)setIdentityError(true)});return()=>{live=false}},[api,representative?.id,representative?.badges_public]);

  function openCharacter(character: Character) {
    void action(async () => {
      const result = await api(`/online/profiles/${character.id}`);
      setProfile(result); setComparison(null); setCreatureSearch(""); setFilter("progress"); setTab("bestiary");
      setMine(String(owned.find(item => item.id === preferredId && item.id !== character.id)?.id ?? (owned.filter(item => item.id !== character.id).length === 1 ? owned.find(item => item.id !== character.id)!.id : "")));
    });
  }
  const mineIsPublic = characters.some(item => item.owned && String(item.id) === mine && item.public);
  const targetIsPublic = characters.some(item => item.id === profile?.character.id && item.public);
  const canCompare = !!mine && mineIsPublic && targetIsPublic;
  const source = profile?.[tab] ?? [];
  const rows = source.filter(row => row.name.toLocaleLowerCase("pt-BR").includes(creatureSearch.toLocaleLowerCase("pt-BR")) && (filter === "all" || filter === "progress" && (row.kills > 0 || row.echo_warden_completed || row.animus_mastery) || filter === "complete" && row.completed || filter === "pending" && !row.completed || filter === "echo" && row.echo_warden_completed || filter === "animus" && row.animus_mastery));
  const pages = Math.max(1, Math.ceil(rows.length / 25));
  const currentPage = Math.min(page, pages);
  const valid = source.reduce((sum, row) => sum + Math.min(Math.max(row.kills, 0), row.kills_required), 0);
  const total = source.reduce((sum, row) => sum + row.kills_required, 0);
  const complete = source.filter(row => row.completed).length;
  const points = source.reduce((sum, row) => sum + (tab === "bestiary" ? row.total_charm_points_earned ?? 0 : row.boss_points_earned ?? 0), 0);
  return <section className="community-browser" aria-label="Perfis da comunidade">
    <nav className="community-breadcrumbs" aria-label="Navegação dos perfis"><button disabled={busy || !account} onClick={() => { setAccount(null); setProfile(null); setComparison(null); }}><Users size={15} /> Comunidade</button>{selected && <><ChevronRight size={14} /><button disabled={busy || !profile} onClick={() => { setProfile(null); setComparison(null); }}>{selected.owned ? "Meu perfil" : selected.name}</button></>}{profile && <><ChevronRight size={14} /><span>{profile.character.name}</span></>}</nav>
    {error && <p role="alert" className="form-error">{error}</p>}{notice && <p role="status" className="online-alert success">{notice}</p>}
    {busy && <CreatureLoading label="Carregando comunidade…" />}
    {!account && <>
      <header className="community-browser-heading"><div><p className="eyebrow">ENCONTRE SUA COMUNIDADE</p><h3>Jornadas para conhecer</h3><p>Visite um perfil, explore seus personagens e compare quando quiser.</p></div><button className="online-icon" aria-label="Atualizar comunidade" disabled={busy} onClick={() => void action(async () => { setCharacters(await api("/online/characters")); setLoaded(true); })}><RefreshCw size={18} /></button></header>
      <label className="community-search"><Search size={18} /><input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Buscar perfil, personagem ou mundo" aria-label="Buscar na comunidade" /></label>
      <div className="community-profile-grid">{groups.filter(group => `${group.name} ${group.members.map(item => `${item.name} ${item.world ?? ""}`).join(" ")}`.toLocaleLowerCase("pt-BR").includes(search.toLocaleLowerCase("pt-BR"))).map(group => <button className="community-profile-card" key={group.id} disabled={busy} onClick={() => { setAccount(group.id); setProfile(null); setComparison(null); setError(""); }}>
        <UserFrame frame={group.members[0]?.frame_id} size={26}/><span className="community-profile-card-info"><small>{group.owned ? "SEU PERFIL" : "PERFIL DA COMUNIDADE"}</small><strong>{group.name}</strong><span>{group.members.length} {group.members.length === 1 ? (group.owned ? "personagem" : "personagem público") : (group.owned ? "personagens" : "personagens públicos")}</span><span>{Array.from(new Set(group.members.map(item => item.world).filter(Boolean))).join(" · ") || "Mundo não informado"}</span></span><ChevronRight size={18} />
      </button>)}</div>
      {loaded && !groups.length && <div className="online-empty"><Users size={30} /><h4>A comunidade começa aqui</h4><p>Crie ou importe um personagem para iniciar sua jornada.</p></div>}
      {!!groups.length && !groups.some(group => `${group.name} ${group.members.map(item => `${item.name} ${item.world ?? ""}`).join(" ")}`.toLocaleLowerCase("pt-BR").includes(search.toLocaleLowerCase("pt-BR"))) && <p className="online-empty">Nenhum perfil encontrado para esta busca.</p>}
      <p className="comparison-note"><Eye size={14} /> Os perfis são identificados por um personagem visível. E-mails e personagens privados de outros usuários não são exibidos.</p>
    </>}
    {selected&&<section aria-label="Conquistas do usuário">{identity?.id===representative?.id&&identity&&<PublicBadges badges={identity.badges} name={selected.name}/>} {identityError&&<p role="status">Não foi possível carregar as conquistas desta conta. Abra o perfil novamente para tentar.</p>}</section>}
    {selected && !profile && <>
      <header className="community-member-header"><UserFrame frame={roster[0]?.frame_id}/><div><p className="eyebrow">{selected.owned ? "MEU PERFIL" : "PERFIL DA COMUNIDADE"}</p><h3>{selected.name}</h3><p>Escolha um personagem para conhecer sua jornada.</p></div></header>
      {selected.owned&&<AccountAppearancePicker api={api} onSaved={async()=>{setCharacters(await api("/online/characters"))}}/>}
      <div className="community-roster">{roster.map(character => <article key={character.id} className="community-character-card"><VocationIcon vocation={character.vocation} size="md"/><div><h4>{character.name}</h4><p>Nível {character.level || "—"} · {character.vocation || "Vocação não informada"}</p><p>{character.world || "Mundo não informado"} · {character.public ? "Público" : "Privado"}</p></div>
        <button disabled={busy} onClick={() => openCharacter(character)}>Explorar progresso <ChevronRight size={16} /></button>
        {character.owned && <div className="community-sharing"><label className="online-checkbox"><input type="checkbox" checked={character.public} disabled={busy} onChange={event=>{const value=event.target.checked;void action(async()=>{await api(`/online/characters/${character.id}/visibility`,{method:'PATCH',body:JSON.stringify({public:value})});setCharacters(await api('/online/characters'))})}}/> Público</label></div>}
      </article>)}</div>
      <p className="comparison-note">{selected.owned ? "Você decide quais personagens aparecem. Badges e moldura representam sua conta." : "Somente os personagens que este usuário tornou públicos aparecem aqui."}</p>
    </>}
    {profile && <>
      <header className="community-character-header"><VocationIcon vocation={profile.character.vocation} size="md"/><div><p className="eyebrow">JORNADA DO PERSONAGEM</p><h3>{profile.character.name}</h3><p>{profile.character.world || "Mundo não informado"} · Nível {profile.character.level || "—"} · {profile.character.vocation || "Vocação não informada"}</p></div><label>Personagem deste perfil<select disabled={busy} value={profile.character.id} onChange={event => { const next = roster.find(item => item.id === Number(event.target.value)); if (next) openCharacter(next); }}>{roster.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label></header>
      <div className="online-segments" role="tablist" aria-label="Catálogo do personagem"><button role="tab" aria-selected={tab === "bestiary"} onClick={() => setTab("bestiary")}><ShieldCheck size={16} /> Bestiary</button><button role="tab" aria-selected={tab === "bosstiary"} onClick={() => setTab("bosstiary")}><Trophy size={16} /> Bosstiary</button></div>
      {!comparison && <>
        <div className="community-progress-stats">{[{ icon: ShieldCheck, value: `${complete} / ${source.length}`, label: "Completos" },{ icon: Sparkles, value: number(points), label: tab === "bestiary" ? "Charm Points" : "Boss Points" },{ icon: Swords, value: number(valid), label: "Kills válidas" },{ icon: Ghost, value: number(source.filter(row => row.echo_warden_completed).length), label: "Echo Wardens" },{ icon: Gem, value: number(source.filter(row => row.animus_mastery).length), label: "Animus Mastery" }].filter(item => tab === "bestiary" || (item.label !== "Echo Wardens" && item.label !== "Animus Mastery")).map(item => <div key={item.label}><item.icon size={19} /><strong>{item.value}</strong><span>{item.label}</span></div>)}</div>
        <div className="community-overall-progress"><span>Progresso por kills<strong>{total ? (valid / total * 100).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) : "0"}%</strong></span><progress max={Math.max(total, 1)} value={valid} aria-label="Progresso por kills válidas" /></div>

      </>}
      <div className="community-compare-bar"><div><strong>{comparison ? "Comparativo entre personagens" : "Como está sua jornada em relação a esta?"}</strong><small>{comparison ? "Volte ao catálogo para explorar este personagem." : "A comparação exige dois personagens públicos."}</small></div><select aria-label="Meu personagem para comparar" disabled={busy} value={mine} onChange={event => { setMine(event.target.value); setComparison(null); }}><option value="">Selecione seu personagem</option>{owned.filter(item => item.id !== profile.character.id).map(item => <option value={item.id} key={item.id} disabled={!item.public}>{item.name}{!item.public ? " · Privado" : ""}</option>)}</select><button disabled={busy || !canCompare} onClick={() => void action(async () => setComparison(await api(`/online/profiles/${profile.character.id}/compare?mine=${mine}`)))}>Comparar <ChevronRight size={16} /></button>{comparison && <button className="online-secondary" disabled={busy} onClick={() => setComparison(null)}><ArrowLeft size={15} /> Ver catálogo</button>}</div>
      {(!targetIsPublic || !owned.some(item => item.public && item.id !== profile.character.id) || !!mine && !mineIsPublic) && <div className="comparison-privacy-note" role="status"><ShieldCheck size={20}/><div><strong>Personagem público para comparar</strong><p>Você pode explorar os perfis públicos. Para gerar um comparativo, seu personagem e o personagem comparado precisam estar públicos.</p><button className="online-secondary" disabled={busy} onClick={()=>window.dispatchEvent(new Event('tracker:open-preferences'))}>Configurar privacidade</button></div></div>}
      {comparison ? <React.Suspense fallback={<CreatureLoading label="Carregando comparativo…" />}><CommunityComparison key={`${mine}:${profile.character.id}:${tab}`} data={comparison} tab={tab} /></React.Suspense> : <>
        <div className="community-catalog-tools"><label className="community-search"><Search size={17} /><input type="search" value={creatureSearch} onChange={event => setCreatureSearch(event.target.value)} placeholder={tab === "bestiary" ? "Buscar criatura" : "Buscar boss"} aria-label="Buscar no catálogo público" /></label><select value={filter} aria-label="Filtrar progresso público" onChange={event => setFilter(event.target.value)}><option value="progress">Com progresso</option><option value="all">Todo o catálogo</option><option value="complete">Completos</option><option value="pending">A completar</option>{tab === "bestiary" && <><option value="echo">Echo Warden conquistado</option><option value="animus">Animus conquistado</option></>}</select></div>
        <div className="guild-progress-table community-catalog"><table><thead><tr><th>{tab === "bestiary" ? "Criatura" : "Boss"}</th><th>Progresso</th><th>Status</th>{tab === "bestiary" && <><th>Echo Warden</th><th>Animus Mastery</th></>}</tr></thead><tbody>{rows.slice((currentPage - 1) * 25, currentPage * 25).map(row => <tr key={row.name}><td><span className="community-creature-name">{row.image_url && <img src={row.image_url} alt="" loading="lazy" onError={event => { event.currentTarget.style.visibility = "hidden"; }} />}<strong>{row.name}</strong></span></td><td><progress max={Math.max(1, row.kills_required)} value={Math.min(row.kills, row.kills_required)} aria-label={`Progresso de ${row.name}`} /><small>{number(row.kills)} / {number(row.kills_required)}</small></td><td><span className={`community-status ${row.completed ? "complete" : ""}`}>{row.completed ? "Completo" : row.kills ? "Em andamento" : "Não iniciado"}</span></td>{tab === "bestiary" && <td>{row.echo_warden_completed ? <span className="community-echo"><Ghost size={15} /> Conquistado</span> : <span className="community-muted">Pendente</span>}</td>}{tab === "bestiary" && <td><span className={`animus-pill ${row.animus_mastery ? "done" : ""}`}><Gem size={14}/>{row.animus_mastery ? `+${number(row.animus_xp_bonus ?? 2)}% XP` : "Pendente"}</span></td>}</tr>)}</tbody></table>{!rows.length && <p className="online-empty">Nenhum resultado com estes filtros.</p>}</div>
        <div className="community-pagination"><span>{number(rows.length)} {rows.length === 1 ? "resultado" : "resultados"}</span><button className="online-secondary" disabled={currentPage <= 1} onClick={() => setPage(currentPage - 1)}>Anterior</button><span>{currentPage} / {pages}</span><button className="online-secondary" disabled={currentPage >= pages} onClick={() => setPage(currentPage + 1)}>Próxima</button></div>
      </>}
    </>}
  </section>;
}
