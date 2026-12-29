import CommunityCharacterProfile,{type CharacterProfile as Profile} from './CommunityCharacterProfile';
import AccountAppearancePicker,{UserFrame} from './CharacterFrame';
import CreatureLoading from "./CreatureLoading";
import { useEffect, useState } from "react";
import { ChevronRight, Eye, RefreshCw, Search, Users } from "lucide-react";
import VocationIcon from "./VocationIcon";
import {levelSyncEvent,type LevelSync} from './levelSyncClient';
import { PublicBadges, type PublicBadgeSet } from "./PublicBadges";
type Character = { id: number; name: string; world: string | null; level: number; vocation: string | null; owned: boolean; public: boolean; badges_public?: boolean; frame_id?: string|null; profile_key?: string; profile_name?: string };


type Api = (path: string, options?: RequestInit) => Promise<any>;
const key = (character: Character) => character.profile_key ?? `character:${character.id}`;

export default function CommunityDirectory({ api, preferredId, initialProfileId, initialCosmeticId, onProfileRoute }: { api: Api; preferredId?: number; initialProfileId?: number; initialCosmeticId?:string; onProfileRoute?:(id:number|null)=>void }) {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [account, setAccount] = useState<string | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(true);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [identity,setIdentity]=useState<{id:number;badges:PublicBadgeSet}|null>(null);
  const [identityError,setIdentityError]=useState(false);
  useEffect(()=>{
    const changed=(event:Event)=>{
      const value=(event as CustomEvent<LevelSync>).detail;
      setCharacters(items=>items.map(c=>c.id===value.character_id&&c.name===value.name?{...c,level:value.level}:c));
      setProfile(current=>current&&current.character.id===value.character_id&&current.character.name===value.name?{...current,character:{...current.character,level:value.level}}:current);
    };
    window.addEventListener(levelSyncEvent,changed);
    return()=>window.removeEventListener(levelSyncEvent,changed);
  },[]);
  useEffect(() => {
    let stopped = false;
    setBusy(true); setError("");setProfile(null);setAccount(null);
    void api("/online/characters").then(async (items: Character[]) => {
      if (stopped) return;
      setCharacters(items); setLoaded(true);
      if (initialProfileId) {
        const character = items.find(item => item.id === initialProfileId);
        if (!character) throw new Error("Este personagem está privado, foi removido ou não está disponível.");
        if (character) {
          setAccount(key(character));
          const result = await api(`/online/profiles/${character.id}`);
          if (!stopped) { setProfile(result); }
        }
      }
    }).catch(err => { if (!stopped) setError(err.message); }).finally(() => { if (!stopped) setBusy(false); });
    return () => { stopped = true; };
  }, [api, initialProfileId, preferredId]);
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
      setProfile(null);
      const result = await api(`/online/profiles/${character.id}`);
      onProfileRoute?.(character.id);
      setProfile(result);

    });
  }
  return <section className="community-browser" aria-label="Perfis da comunidade">
    <nav className="community-breadcrumbs" aria-label="Navegação dos perfis"><button disabled={busy || !account} onClick={() => { onProfileRoute?.(null);setAccount(null);setProfile(null); }}><Users size={15} /> Comunidade</button>{selected && <><ChevronRight size={14} /><button disabled={busy || !profile} onClick={() => { onProfileRoute?.(null);setProfile(null); }}>{selected.owned ? "Meu perfil" : selected.name}</button></>}{profile && <><ChevronRight size={14} /><span>{profile.character.name}</span></>}</nav>
    {error && <p role="alert" className="form-error">{error}</p>}{notice && <p role="status" className="online-alert success">{notice}</p>}
    {busy && <CreatureLoading label="Carregando comunidade…" />}
    {!account && <>
      <header className="community-browser-heading"><div><p className="eyebrow">ENCONTRE SUA COMUNIDADE</p><h3>Jornadas para conhecer</h3><p>Visite um perfil, explore seus personagens e compare quando quiser.</p></div><button className="online-icon" aria-label="Atualizar comunidade" disabled={busy} onClick={() => void action(async () => { setCharacters(await api("/online/characters")); setLoaded(true); })}><RefreshCw size={18} /></button></header>
      <label className="community-search"><Search size={18} /><input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Buscar perfil, personagem ou mundo" aria-label="Buscar na comunidade" /></label>
      <div className="community-profile-grid">{groups.filter(group => `${group.name} ${group.members.map(item => `${item.name} ${item.world ?? ""}`).join(" ")}`.toLocaleLowerCase("pt-BR").includes(search.toLocaleLowerCase("pt-BR"))).map(group => <button className="community-profile-card" key={group.id} disabled={busy} onClick={() => { setAccount(group.id); setProfile(null); setError(""); if(group.members.length===1)openCharacter(group.members[0]); }}>
        <UserFrame frame={group.members[0]?.frame_id} size={26}/><span className="community-profile-card-info"><small>{group.owned ? "SEU PERFIL" : "PERFIL DA COMUNIDADE"}</small><strong>{group.name}</strong><span>{group.members.length} {group.members.length === 1 ? (group.owned ? "personagem" : "personagem público") : (group.owned ? "personagens" : "personagens públicos")}</span><span>{Array.from(new Set(group.members.map(item => item.world).filter(Boolean))).join(" · ") || "Mundo não informado"}</span></span><ChevronRight size={18} />
      </button>)}</div>
      {loaded && !groups.length && <div className="online-empty"><Users size={30} /><h4>A comunidade começa aqui</h4><p>Crie ou importe um personagem para iniciar sua jornada.</p></div>}
      {!!groups.length && !groups.some(group => `${group.name} ${group.members.map(item => `${item.name} ${item.world ?? ""}`).join(" ")}`.toLocaleLowerCase("pt-BR").includes(search.toLocaleLowerCase("pt-BR"))) && <p className="online-empty">Nenhum perfil encontrado para esta busca.</p>}
      <p className="comparison-note"><Eye size={14} /> Os perfis são identificados por um personagem visível. E-mails e personagens privados de outros usuários não são exibidos.</p>
    </>}
    {selected&&!profile&&<section aria-label="Conquistas do usuário">{identity?.id===representative?.id&&identity&&<PublicBadges badges={identity.badges} name={selected.name}/>} {identityError&&<p role="status">Não foi possível carregar as conquistas desta conta. Abra o perfil novamente para tentar.</p>}</section>}
    {selected && !profile && <>
      <header className="community-member-header"><UserFrame frame={roster[0]?.frame_id}/><div><p className="eyebrow">{selected.owned ? "MEU PERFIL" : "PERFIL DA COMUNIDADE"}</p><h3>{selected.name}</h3><p>Escolha um personagem para conhecer sua jornada.</p></div></header>
      {selected.owned&&<AccountAppearancePicker api={api} onSaved={async()=>{setCharacters(await api("/online/characters"))}}/>}
      <div className="community-roster">{roster.map(character => <article key={character.id} className="community-character-card"><VocationIcon vocation={character.vocation} size="md"/><div><h4>{character.name}</h4><p>Nível {character.level || "—"} · {character.vocation || "Vocação não informada"}</p><p>{character.world || "Mundo não informado"} · {character.public ? "Público" : "Privado"}</p></div>
        <button disabled={busy} onClick={() => openCharacter(character)}>Ver perfil <ChevronRight size={16} /></button>
        {character.owned && <div className="community-sharing"><label className="online-checkbox"><input type="checkbox" checked={character.public} disabled={busy} onChange={event=>{const value=event.target.checked;void action(async()=>{await api(`/online/characters/${character.id}/visibility`,{method:'PATCH',body:JSON.stringify({public:value})});setCharacters(await api('/online/characters'))})}}/> Público</label></div>}
      </article>)}</div>
      <p className="comparison-note">{selected.owned ? "Você decide quais personagens aparecem. Badges e moldura representam sua conta." : "Somente os personagens que este usuário tornou públicos aparecem aqui."}</p>
    </>}
    {profile && <CommunityCharacterProfile key={profile.character.id} profile={profile} initialCosmeticId={profile.character.id===initialProfileId?initialCosmeticId:undefined} roster={roster} owned={owned} preferredId={preferredId} api={api} onOpenCharacter={openCharacter}/>}
  </section>;
}
