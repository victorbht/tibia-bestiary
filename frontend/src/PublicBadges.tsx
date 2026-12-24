import { useState } from "react";
import { Award, LockKeyhole } from "lucide-react";
import BadgeMedal from "./BadgeMedal";

type PublicBadge = { id: string; family: string; title: string; tier: string; level: number; label: string; target: number; secret?: boolean };
export type PublicBadgeSet = { shared: boolean; scope?:"account"; items?: PublicBadge[]; unlocked?: number; total?: number };

export function PublicBadges({ badges, name, highlight }: { badges?: PublicBadgeSet; name: string; highlight?: Set<string> }) {
  const [expanded, setExpanded] = useState(false);
  if (!badges?.shared) return <section className="public-badge-showcase"><h4><Award size={17} /> {name}</h4><p className="comparison-note"><LockKeyhole size={14} /> Não compartilha badges.</p></section>;
  const items = badges.items ?? [];
  const best = items.filter(item => item.secret || !items.some(other => other.family === item.family && other.level > item.level));
  return <section className="public-badge-showcase" aria-label={`Badges de ${name}`}><div className="public-badge-heading"><h4><Award size={17} /> Conquistas da conta · {name}</h4><strong>{items.length} / {badges.total ?? items.length}</strong></div>
    {!items.length ? <p className="comparison-note">Ainda não há badges desbloqueados nesta conta.</p> : <>
      <div className="public-badge-list">{(expanded ? items : best).map(badge => <article key={badge.id} className={highlight?.has(badge.id) ? "exclusive" : ""}><BadgeMedal badge={{ ...badge, unlocked: true }} /><div><strong>{badge.title}</strong><span>{badge.secret ? `Secreta revelada · ${badge.label}` : `${badge.tier} · ${badge.target.toLocaleString("pt-BR")} ${badge.label.toLocaleLowerCase("pt-BR")}`}</span>{highlight?.has(badge.id) && <small>Exclusivo neste comparativo</small>}</div></article>)}</div>
      {items.length > best.length && <button className="online-link" aria-expanded={expanded} onClick={() => setExpanded(value => !value)}>{expanded ? "Mostrar maior nível por categoria" : `Ver todos os ${items.length} badges`}</button>}
    </>}
  </section>;
}

export function BadgeComparison({ mine, theirs, mineName, theirName }: { mine?: PublicBadgeSet; theirs?: PublicBadgeSet; mineName: string; theirName: string }) {
  if(!mine?.shared&&!theirs?.shared)return <p className="comparison-note comparison-privacy-summary"><LockKeyhole size={14}/> Badges de conta não compartilhadas pelos usuários.</p>;
  const both = mine?.shared && theirs?.shared;
  const myIds = new Set(mine?.items?.map(item => item.id) ?? []);
  const theirIds = new Set(theirs?.items?.map(item => item.id) ?? []);
  const onlyMine = new Set([...myIds].filter(id => !theirIds.has(id)));
  const onlyTheirs = new Set([...theirIds].filter(id => !myIds.has(id)));
  const shared = [...myIds].filter(id => theirIds.has(id)).length;
  return <section className="public-badge-comparison" aria-label="Comparativo de badges"><h4><Award size={19} /> Conquistas dos usuários</h4><p className="comparison-note">As badges representam as contas dos usuários. Bestiary e Bosstiary continuam sendo comparados por personagem.</p>
    {both && <div className="public-badge-score"><span><strong>{shared}</strong> em comum</span><span><strong>{onlyMine.size}</strong> só {mineName}</span><span><strong>{onlyTheirs.size}</strong> só {theirName}</span></div>}
    <div className="public-badge-columns"><PublicBadges badges={mine} name={mineName} highlight={both ? onlyMine : undefined} /><PublicBadges badges={theirs} name={theirName} highlight={both ? onlyTheirs : undefined} /></div>
    {!both && <p className="comparison-note">A comparação de badges fica disponível quando os dois usuários compartilham as badges de suas contas.</p>}
  </section>;
}
