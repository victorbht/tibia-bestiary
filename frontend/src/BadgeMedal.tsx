import { Award, Check, Ghost, LockKeyhole, ScrollText, ShieldCheck, Swords, Trophy } from "lucide-react";
const icons: Record<string, typeof Award> = { valid_kills: Swords, completed: ShieldCheck, echo: Ghost, bosses: Trophy, hunts: ScrollText };

export default function BadgeMedal({ badge }: { badge: { family: string; level: number; unlocked: boolean } }) {
  const Icon = icons[badge.family] || Award;
  return <span className={`achievement-medal level-${badge.level} ${badge.unlocked ? "unlocked" : "locked"}`}><Icon size={28} strokeWidth={1.7} />{badge.unlocked ? <Check className="achievement-state" size={14} /> : <LockKeyhole className="achievement-state" size={14} />}</span>;
}
