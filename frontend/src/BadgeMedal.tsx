import { TrendingUp, CalendarDays, Coins, Award, BookOpenCheck, Check, Compass, Crown, Flame, Gem, Ghost, KeyRound, Layers, LockKeyhole, ScrollText, ShieldCheck, Sparkles, Swords, Trophy } from "lucide-react";
const icons: Record<string, typeof Award> = { market_quotes: TrendingUp, market_days: CalendarDays, market_assets: Coins, community: Compass, valid_kills: Swords, completed: ShieldCheck, echo: Ghost, bosses: Trophy, hunts: ScrollText,
  explored: Compass, classes: Layers, charm: Gem, boss_points: Crown, streak: Flame, animus: Gem, accesses: KeyRound, quests: BookOpenCheck, secret: Sparkles };

export default function BadgeMedal({ badge }: { badge: { family: string; level: number; unlocked: boolean } }) {
  const Icon = icons[badge.family] || Award;
  return <span className={`achievement-medal level-${badge.level} ${badge.unlocked ? "unlocked" : "locked"}`}><Icon size={28} strokeWidth={1.7} />{badge.unlocked ? <Check className="achievement-state" size={14} /> : <LockKeyhole className="achievement-state" size={14} />}</span>;
}
