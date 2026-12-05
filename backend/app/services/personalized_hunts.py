"""Read-only recommendations from the curated respawns and this character's objectives."""
import re

from sqlmodel import Session, select

from app.models import Character, HuntObjective, PawFurProgress, WeeklyHuntTarget
from app.services.hunt_planner import suggest_hunt_spots
from app.services.hunt_service import normalize_name
from app.services.paw_fur_service import PAW_FUR_TASKS


def personalized_hunt_plan(session: Session, character: Character, *, within_level=False,
                           vocation_only=False, include_seasonal=False, goal="bestiary", history_filter="all") -> dict:
    weekly = set(session.exec(select(WeeklyHuntTarget.creature_id).where(
        WeeklyHuntTarget.character_id == character.id)).all())
    favorites = set(session.exec(select(HuntObjective.creature_id).where(
        HuntObjective.character_id == character.id)).all())
    active = {row.task_slug: row for row in session.exec(select(PawFurProgress).where(
        PawFurProgress.character_id == character.id, PawFurProgress.active == True)).all()}
    tasks = [dict(slug=task.slug, name=task.name, remaining_kills=max(task.amount-active[task.slug].kills, 0),
                  names={normalize_name(name) for name in task.creatures})
             for task in PAW_FUR_TASKS if task.slug in active and active[task.slug].kills < task.amount]
    vocation = (character.vocation or '').strip().casefold()
    mage = vocation in {'druid', 'elder druid', 'sorcerer', 'master sorcerer'}
    known_vocation = mage or vocation in {'knight', 'elite knight', 'paladin', 'royal paladin', 'monk', 'exalted monk'}
    plan = suggest_hunt_spots(session, character.id, None)
    candidates = []
    coverage = set()
    for spot in plan['suggestions']:
        # A generic editorial label does not provide a traceable reference.
        if not spot['source'] or spot['source'].strip().casefold() == 'base curada beta':
            continue
        rows = spot['creatures']
        present_names = {normalize_name(row['name']) for row in rows}
        matched_tasks = [{k: v for k, v in task.items() if k != 'names'} for task in tasks if task['names'] & present_names]
        weekly_count = sum(row['creature_id'] in weekly for row in rows)
        favorite_count = sum(row['creature_id'] in favorites and row['useful'] for row in rows)
        if goal == "bestiary" and not (spot['useful_creatures_count'] or weekly_count or matched_tasks):
            continue
        seasonal = any(tag in spot['tags'] for tag in ('evento sazonal', 'lightbearer'))
        minimum_match = re.match(r'\s*(\d+)', spot['recommended_level'])
        minimum = int(minimum_match[1]) if minimum_match else None
        above = bool(character.level and minimum and character.level < minimum)
        fit = ('compatible' if mage else 'different') if 'mage' in spot['tags'] and known_vocation else 'unknown'
        team = any(tag in spot['tags'] for tag in ('team', 'duo')) or any(
            term in spot['recommended_level'].casefold() for term in ('equipe', 'duo'))
        parts = []
        if spot['useful_creatures_count']:
            parts.append(f"{spot['useful_creatures_count']} " + ("bestiário pendente" if spot["useful_creatures_count"] == 1 else "bestiários pendentes"))
        if weekly_count:
            parts.append(f'{weekly_count} ' + ('alvo da weekly' if weekly_count == 1 else 'alvos da weekly'))
        if matched_tasks:
            parts.append(f'{len(matched_tasks)} ' + ('task ativa da Paw and Fur' if len(matched_tasks) == 1 else 'tasks ativas da Paw and Fur'))
        if favorite_count:
            parts.append(f'{favorite_count} ' + ('criatura favorita pendente' if favorite_count == 1 else 'criaturas favoritas pendentes'))
        annotated = [{**row, 'is_weekly_target': row['creature_id'] in weekly,
                      'is_objective': row['creature_id'] in favorites and row['useful'],
                      'paw_tasks': [task['name'] for task in tasks if normalize_name(row['name']) in task['names']]}
                     for row in rows]
        coverage.update(row['creature_id'] for row in rows)
        candidates.append({**spot, 'creatures': annotated, 'weekly_targets_count': weekly_count,
            'favorite_count': favorite_count, 'paw_tasks': matched_tasks,
            'reason': ('Este local reúne ' + ', '.join(parts) + '.') if parts else 'Bestiários completos neste local; disponível para comparar XP e profit.',
            'estimated_min_level': minimum, 'above_level': above, 'vocation_fit': fit,
            'team_recommended': team, 'seasonal': seasonal,
            'started_count': sum(row['useful'] and row['kills'] > 0 for row in rows),
            'nearest_remaining': min((row['remaining_kills'] for row in rows if row['useful']), default=0)})
    from app.services.hunt_performance import personal_performance, MIN_RANKING_SESSIONS
    performance = personal_performance(session, character.id, {
        spot['slug']: {row['creature_id'] for row in spot['creatures'] if row['useful']} for spot in candidates})
    metric_key = {'bestiary': 'pending_valid_kills', 'xp': 'raw_xp_gain', 'profit': 'profit'}[goal]
    for spot in candidates:
        observed = performance.get(spot['slug'])
        metric = observed[metric_key] if observed else None
        spot['performance'] = observed
        spot['history_ranking_ready'] = bool(metric and metric['timed_sessions'] >= MIN_RANKING_SESSIONS and metric['per_hour'] is not None)
        spot['ranking_metric'] = metric_key
    filtered = [spot for spot in candidates if (include_seasonal or not spot['seasonal'])
                and not (within_level and spot['above_level'])
                and not (vocation_only and spot['vocation_fit'] == 'different')
                and (history_filter == 'all' or bool(spot['performance']) == (history_filter == 'tested'))]
    # Profile suitability still comes first. Unknown results never become zero rates.
    # Three timed sessions are required to use an observation for ordering.
    filtered.sort(key=lambda spot: (spot['above_level'], spot['vocation_fit'] == 'different',
        spot['seasonal'], not spot['history_ranking_ready'],
        -(spot['performance'][metric_key]['per_hour'] if spot['history_ranking_ready'] else 0),
        -(spot['weekly_targets_count'] + len(spot['paw_tasks']) + spot['favorite_count']),
        -spot['useful_creatures_count'], -spot['started_count'], spot['nearest_remaining'], spot['name']))
    return {'character': {'name': character.name, 'level': character.level, 'vocation': character.vocation},
        'goal': goal, 'history_filter': history_filter,
        'spots': filtered[:40],
        'summary': {'available_spots': len(candidates), 'filtered_spots': len(filtered),
                    'shown_spots': min(len(filtered), 40), 'weekly_targets': len(weekly),
                    'active_paw_tasks': len(tasks), 'seasonal_spots': sum(s['seasonal'] for s in candidates),
                    'tested_spots': sum(bool(spot['performance']) for spot in candidates),
                    'untested_spots': sum(not spot['performance'] for spot in candidates),
                    'weekly_without_spots': len(weekly - coverage)},
        'performance_notice': 'Até 10 últimas sessões importadas e associadas por você, somente deste personagem. Taxas ponderadas pela duração com dados disponíveis. A ordenação usa o indicador escolhido a partir de 3 sessões com duração válida. Para Bestiary, só contam as kills válidas históricas de espécies ainda pendentes e presentes na composição do spot. Resultados incluem percurso e pausas; não são previsão de rendimento nem prova de respawn. Equipamento e bônus podem variar entre sessões.',
        'notice': 'Sugestões beta com dados deste personagem e respawns referenciados da base. Prioridade: referência de nível e vocação, resultado pessoal do objetivo escolhido quando houver amostra, objetivos ativos reunidos e bestiários pendentes. Nível é uma estimativa; vocação só é avaliada quando há indicação explícita. Confira acesso, equipe e limitações. Densidade é relativa; não estimamos tempo de conclusão nem kills/h futuros. CP só são recebidos ao completar e podem se repetir entre locais alternativos.'}
