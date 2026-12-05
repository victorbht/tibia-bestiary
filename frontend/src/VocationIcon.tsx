import { Crown, Crosshair, HandFist, Leaf, Swords, UserRound, WandSparkles } from "lucide-react";

const vocations = {
  knight: { family: "knight", name: "Knight", icon: Swords, promoted: false },
  "elite knight": { family: "knight", name: "Elite Knight", icon: Swords, promoted: true },
  paladin: { family: "paladin", name: "Paladin", icon: Crosshair, promoted: false },
  "royal paladin": { family: "paladin", name: "Royal Paladin", icon: Crosshair, promoted: true },
  sorcerer: { family: "sorcerer", name: "Sorcerer", icon: WandSparkles, promoted: false },
  "master sorcerer": { family: "sorcerer", name: "Master Sorcerer", icon: WandSparkles, promoted: true },
  druid: { family: "druid", name: "Druid", icon: Leaf, promoted: false },
  "elder druid": { family: "druid", name: "Elder Druid", icon: Leaf, promoted: true },
  monk: { family: "monk", name: "Monk", icon: HandFist, promoted: false },
  "exalted monk": { family: "monk", name: "Exalted Monk", icon: HandFist, promoted: true },
};

export function vocationIdentity(vocation?:string|null){
 const value=(vocation??'').trim().replace(/\s+/g,' ');
 const entry=vocations[value.toLowerCase() as keyof typeof vocations];
 return {icon:entry?.icon??UserRound,label:entry?.name||value||'Vocação não informada',promoted:entry?.promoted??false};
}

export default function VocationIcon({ vocation, size = "sm", showLabel = false }: { vocation?: string | null; size?: "sm" | "md"; showLabel?: boolean }) {
  const value = (vocation ?? "").trim().replace(/\s+/g, " ");
  const entry = vocations[value.toLowerCase() as keyof typeof vocations];
  const Icon = entry?.icon ?? UserRound;
  const label = entry?.name || value || "Vocação não informada";
  const description = entry ? `${label} · ${entry.promoted ? "promovido" : "sem promoção"}` : label;
  return <span className={`vocation-identity ${showLabel ? "with-label" : ""}`}><span className={`vocation-icon ${entry?.family ?? "unknown"} ${size} ${entry?.promoted ? "promoted" : ""}`} role="img" aria-label={description} title={description}><Icon size={size === "md" ? 24 : 17} aria-hidden="true" />{entry?.promoted && <span className="vocation-promotion" aria-hidden="true"><Crown size={10} /></span>}</span>{showLabel && <span className="vocation-label" aria-hidden="true">{label}</span>}</span>;
}
