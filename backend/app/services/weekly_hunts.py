import re

from sqlmodel import Session, select

from app.models import BestiaryProgress, Character, Creature, WeeklyHuntTarget
from app.services.bestiary_service import build_bestiary_rows
from app.services.hunt_planner import suggest_hunt_spots


def weekly_hunt_plan(session: Session, character: Character, *, within_level: bool = False,
                     vocation_only: bool = False) -> dict:
    catalogue = build_bestiary_rows(session, character.id)
    ids = set(session.exec(select(WeeklyHuntTarget.creature_id).where(
        WeeklyHuntTarget.character_id == character.id)).all())
    creatures = session.exec(select(Creature)).all()
    progress = session.exec(select(BestiaryProgress).where(BestiaryProgress.character_id == character.id)).all()
    vocation = (character.vocation or "").strip().casefold()
    mage = vocation in {"druid", "elder druid", "sorcerer", "master sorcerer"}
    known_vocation = mage or vocation in {"knight", "elite knight", "paladin", "royal paladin", "monk", "exalted monk"}
    spots = {}
    coverage = set()
    for creature_id in sorted(ids):
        plan = suggest_hunt_spots(session, character.id, creature_id, creatures_data=creatures, progress_data=progress)
        for spot in plan["suggestions"] if plan else []:
            if spot["slug"] in spots:
                continue
            targets = [row for row in spot["creatures"] if row["creature_id"] in ids]
            coverage.update(row["creature_id"] for row in targets)
            level_match = re.match(r"\s*(\d+)", spot["recommended_level"])
            minimum = int(level_match[1]) if level_match else None
            above_level = bool(character.level and minimum and character.level < minimum)
            # Only explicit specialisation is used; general spots remain unclassified.
            vocation_fit = ("compatible" if mage else "different") if "mage" in spot["tags"] and known_vocation else "unknown"
            team = "team" in spot["tags"] or "duo" in spot["tags"] or any(s in spot["recommended_level"].casefold() for s in ("equipe", "duo"))
            target_label = "alvo" if len(targets) == 1 else "alvos"
            useful_count = spot["useful_creatures_count"]
            progress_label = f"permite avançar {useful_count} " + ("bestiário" if useful_count == 1 else "bestiários") if useful_count else "não acrescenta avanço no bestiário"
            spots[spot["slug"]] = {**spot,
                "creatures": [{**row, "is_weekly_target": row["creature_id"] in ids} for row in spot["creatures"]],
                "weekly_targets_count": len(targets),
                "weekly_density_score": sum(row["density_weight"] for row in targets),
                "weekly_bestiary_count": sum(row["useful"] for row in targets),
                "estimated_min_level": minimum, "above_level": above_level,
                "vocation_fit": vocation_fit, "team_recommended": team,
                "reason": f"Atende {len(targets)} {target_label} da weekly e {progress_label}.",
            }
    ranked = [spot for spot in spots.values()
              if not (within_level and spot["above_level"])
              and not (vocation_only and spot["vocation_fit"] == "different")]
    ranked.sort(key=lambda row: (-row["weekly_targets_count"], -row["useful_creatures_count"],
        row["above_level"], row["vocation_fit"] == "different", -row["weekly_density_score"], row["name"]))
    return {"character": {"name": character.name, "level": character.level, "vocation": character.vocation},
        "selected_ids": sorted(ids), "catalogue": catalogue, "spots": ranked[:40],
        "summary": {"selected": len(ids), "without_spots": len(ids - coverage), "available_spots": len(spots),
                    "filtered_spots": len(ranked), "shown_spots": min(len(ranked), 40)},
        "notice": "Seleção manual por personagem; atualize os alvos quando sua weekly mudar. Níveis são referências, não garantia de segurança. Filtro de vocação exclui apenas especializações explícitas; locais gerais permanecem visíveis."}
