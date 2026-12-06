"""Personal opportunities from explicit World Board states and referenced respawns.
No inferred coordinates, city, faction, or activation from an absent message.
Sources are the existing spot references plus the per-state references below.
"""
import re
from datetime import datetime, timezone
from sqlmodel import select
from app.models import Creature, BestiaryProgress, WeeklyHuntTarget, HuntObjective
from app.services.hunt_service import normalize_name
from app.services.hunt_spots import available_spots
from app.services.world_map import map_point_for_spot

POACHER_SOURCE='https://www.tibiawiki.com.br/wiki/Poacher_Lair'
# Explicit allowlists matter: Poacher Lair's general spot contains all three rotations.
LINKS={
 'poacher-wildlife':{'spots':('poacher-lair',),'creatures':('Bear','Boar','War Wolf','Wolf'),'note':'Somente os animais da configuração informada. Outras configurações do covil não entram nesta sugestão.','source':POACHER_SOURCE},
 'poacher-hunters':{'spots':('poacher-lair',),'creatures':('Hunter','Poacher','Wolf'),'note':'Configuração de caçadores. Não inclui Boar, Gloom Wolf ou Ghost Wolf de outras rotações.','source':POACHER_SOURCE},
 'poacher-hauntings':{'spots':('poacher-lair',),'creatures':('Gloom Wolf','Ghost Wolf'),'note':'Configuração assombrada. Os animais e caçadores das outras rotações não entram nesta sugestão.','source':POACHER_SOURCE},
 'nomads':{'spots':('nomads-blue-shadow-tomb-camp','nomads-blue-tarpit-tomb-camp','nomads-blue-ancient-ruins-camp'),'creatures':('Nomad (Blue)',),'note':'Acampamentos alternativos: o quadro não identifica qual está presente. Confira o local antes de viajar; não assuma que os três estejam ativos. Não confundir com Nomad comum ou Nomad (Female).','source':'https://tibia.gg/en/wiki/nomads-mini-world-change'},
 'nightmare-coast':{'spots':('nightmare-isles-bestiary',),'note':'A mensagem aponta a costa norte de Darama. Os inimigos variam entre as ilhas e setores; o relato não confirma a fauna de cada piso.','source':'https://tibia.gg/en/wiki/nightmare-isles-mini-world-change'},
 'nightmare-river':{'spots':('nightmare-isles-bestiary',),'note':'A mensagem aponta o rio perto de Drefia. Os inimigos variam entre as ilhas e setores; o relato não confirma a fauna de cada piso.','source':'https://tibia.gg/en/wiki/nightmare-isles-mini-world-change'},
 'nightmare-tarpits':{'spots':('nightmare-isles-bestiary',),'note':'A mensagem aponta os tar pits de Ankrahmun. Os inimigos variam entre as ilhas e setores; o relato não confirma a fauna de cada piso.','source':'https://tibia.gg/en/wiki/nightmare-isles-mini-world-change'},
 'fury-gates':{'spots':('fury-hell-gates',),'exclude':('Dragonling',),'note':'A cidade com o portal não é informada pelo quadro. Dragonling, de aparição rara, não entra nos totais desta sugestão. Elementais invocados não contam para o Bestiary.','source':'https://www.tibiawiki.com.br/wiki/Fury_Hell'},
 'chyllfroest':{'spots':('chyllfroest-lost-world-deep',),'season_month':4,'note':'Sazonal, somente no período de abril cadastrado na referência. A sugestão se restringe aos andares -4 e -5 do local.','source':'https://www.tibiawiki.com.br/wiki/Chyllfroest_Lost_World'},
}


def opportunities(session, character, latest, now=None):
    from app.services.world_board import world_name,period,utc
    now=now or datetime.now(timezone.utc)
    base={'character_id':character.id,'character_name':character.name,'items':[],
          'summary':{'unique_creatures':0,'weekly_creatures':0,'remaining_valid_kills':0,'potential_base_charm':0,'spots':0},
          'mapped_changes':0,'reported_changes':len(latest['entries']) if latest else 0,
          'unmapped_changes':[], 'missing_creatures':[], 'report_id':latest['id'] if latest else None,
          'expires_at':latest['expires_at'] if latest else None,
          'notice':'Sugestões a partir de relato comunitário. Confirme disponibilidade, acesso e segurança no jogo. Totais de espécies e CP são únicos, mesmo quando há várias alternativas de local. CP base somente ao completar; Echo não está incluído.'}
    if not latest:return {**base,'status':'no_report'}
    if world_name(character.world)!=latest['world']:return {**base,'status':'different_world'}
    if not latest['current'] or datetime.fromisoformat(latest['expires_at'])<=utc(now):return {**base,'status':'expired'}
    spots={spot.slug:spot for spot in available_spots()}
    catalogue={normalize_name(c.name):c for c in session.exec(select(Creature)).all()}
    progress={p.creature_id:p.kills for p in session.exec(select(BestiaryProgress).where(BestiaryProgress.character_id==character.id)).all()}
    weekly=set(session.exec(select(WeeklyHuntTarget.creature_id).where(WeeklyHuntTarget.character_id==character.id)).all())
    objectives=set(session.exec(select(HuntObjective.creature_id).where(HuntObjective.character_id==character.id)).all())
    candidates=[];unique={};missing=set()
    game_month=int(period(now)[0][5:7])
    for event in latest['entries']:
        rule=LINKS.get(event['id'])
        if not rule or rule.get('season_month',game_month)!=game_month:
            base['unmapped_changes'].append({'id':event['id'],'name':event['name']});continue
        mapped=[spots[slug] for slug in rule['spots'] if slug in spots]
        if not mapped:
            base['unmapped_changes'].append({'id':event['id'],'name':event['name']});continue
        base['mapped_changes']+=1
        for spot in mapped:
            allowed={normalize_name(n) for n in rule.get('creatures',tuple(c.name for c in spot.creatures))}
            excluded={normalize_name(n) for n in rule.get('exclude',())}
            rows=[]
            for entry in spot.creatures:
                key=normalize_name(entry.name)
                if key not in allowed or key in excluded:continue
                creature=catalogue.get(key)
                if not creature:missing.add(entry.name);continue
                cap=max(0,creature.kills_required or 0);kills=max(0,progress.get(creature.id,0));remaining=max(0,cap-kills)
                if not remaining and creature.id not in weekly:continue
                row={'creature_id':creature.id,'name':creature.name,'image_url':creature.image_url,'kills':kills,'kills_required':cap,
                     'remaining_kills':remaining,'progress_percent':round(min(100,kills/cap*100),2) if cap else 0,
                     'charm_points':max(0,creature.charm_points or 0) if remaining else 0,
                     'is_weekly_target':creature.id in weekly,'is_objective':creature.id in objectives and remaining>0,'completed':cap>0 and kills>=cap}
                rows.append(row);unique[creature.id]=row
            if not rows:continue
            minimum=re.match(r'\s*(\d+)',spot.recommended_level)
            min_level=int(minimum[1]) if minimum else None
            rows.sort(key=lambda r:(not r['is_weekly_target'],not r['is_objective'],r['remaining_kills']==0,r['remaining_kills'],r['name']))
            candidates.append({'slug':spot.slug,'name':spot.name,'location':spot.location,'event':event,'source_url':rule['source'],
                'recommended_level':spot.recommended_level,'above_level':bool(min_level and character.level and character.level<min_level),
                'access_notes':spot.access_notes,'availability_note':rule['note'],'map_point':map_point_for_spot(spot.slug),
                'creatures':rows,'potential_base_charm':sum(r['charm_points'] for r in rows)})
    candidates.sort(key=lambda s:(-sum(r['is_weekly_target'] for r in s['creatures']),-sum(r['is_objective'] for r in s['creatures']),
                                  s['above_level'],-sum(r['remaining_kills']>0 for r in s['creatures']),s['name']))
    base['items']=candidates;base['missing_creatures']=sorted(missing)
    base['summary']={'unique_creatures':sum(r['remaining_kills']>0 for r in unique.values()),'weekly_creatures':sum(r['is_weekly_target'] for r in unique.values()),
                     'remaining_valid_kills':sum(r['remaining_kills'] for r in unique.values()),'potential_base_charm':sum(r['charm_points'] for r in unique.values()),'spots':len(candidates)}
    return {**base,'status':'current'}
