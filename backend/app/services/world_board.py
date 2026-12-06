"""Conservative World Board recognition. No live game polling or inferred inactivity.
Reference: https://tibia.fandom.com/wiki/The_World_Board
Only distinctive fragments identify messages; unknown text is never published.
"""
import hashlib
import html
import json
import re
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlmodel import select
from app.models.world_board import WorldBoardReport, WorldBoardConfirmation

SOURCE = 'https://tibia.fandom.com/wiki/The_World_Board'
# id, name, location, distinctive terms, mutually exclusive rotation (if any)
RULES = [
 ('fury-gates','Fury Gates','Cidade não informada pelo quadro',('fiery fury','gate'),None),
 ('chakoya-iceberg','Chakoya Iceberg','Norte de Port Hope',('iceberg','furballs'),None),
 ('poacher-wildlife','Poacher Caves · animais','Green Claw Swamp',('wild animals north','dominate'), 'poacher'),
 ('poacher-hunters','Poacher Caves · caçadores','Green Claw Swamp',('poachers','ravaging'), 'poacher'),
 ('poacher-hauntings','Poacher Caves · espíritos','Green Claw Swamp',('poachers','vengeful spirits'), 'poacher'),
 ('hive-outpost','Hive Outpost','Sudoeste de Liberty Bay',('hive infestation','buzzing'),None),
 ('jungle-camp','Jungle Camp','Trapwood, Tiquanda · facção não informada',('trapwood','dworcs'),None),
 ('nightmare-coast','Nightmare Isles · costa','Costa norte de Darama',('sandstorm','northernmost coast'),'nightmare'),
 ('nightmare-river','Nightmare Isles · rio','Rio próximo a Drefia',('sandstorm','river near drefia'),'nightmare'),
 ('nightmare-tarpits','Nightmare Isles · pântanos','Tar pits de Ankrahmun',('sandstorm','tar pits'),'nightmare'),
 ('grimvale','Grimvale','Grimvale',('full moon','grimvale'),None),
 ('stampede','Stampede','Tiquanda',('stampede','ape god'),None),
 ('bank-robbery','Bank Robbery','Cidade não informada pelo quadro',('banks','robbed'),None),
 ('nomads','Nomads','Deserto de Ankrahmun',('nomads','eternal sands'),None),
 ('thawing','Thawing','Norte de Svargrond',('mammoths','flora'),None),
 ('river-runs-deep','River Runs Deep','Zao Steppe',('zao steppe','fish'),None),
 ('noodles','Noodles is Gone','Thais',('noodles','castle'),None),
 ('oriental-trader','Oriental Trader · Yasir','Carlin, Ankrahmun ou Liberty Bay · cidade não confirmada',('oriental ships','exotic creature'),None),
 ('lumberjack','Lumberjack','Norte de Carlin',('royal trees','lumberjacks'),None),
 ('fire-from-earth','Fire from the Earth','Goroma',('volcano','goroma'),None),
 ('kingsday','Kingsday','Thais',('kingsday','thais'),None),
 ('down-drain','Down the Drain','Sul de Outlaw Camp',('outlaw camp','flooding'),None),
 ('bored','Bored Witch','Green Claw Swamp',('wyda','bored'),None),
 ('warpath','Warpath','Local não informado pelo quadro',('bibby bloodbath','crew'),None),
 ('spider-nest','Spider Nest','Local não informado pelo quadro',('spiders','mamma longlegs'),None),
 ('devovorga','Devovorga’s Essence','Vengoth',('devovorga','tentacle pieces'),None),
 ('chyllfroest','Chyllfroest','Ilha próxima a Svargrond',('ice bridge','frozen creature'),None),
 ('spirit-darama','Spirit Grounds · Darama','Montanhas de Darama',('spirit gate','daramian mountains'),'spirit'),
 ('spirit-ghostlands','Spirit Grounds · Ghostlands','Ghostlands',('spirit gate','ghostlands'),'spirit'),
 ('spirit-vengoth','Spirit Grounds · Vengoth','Vengoth',('spirit gate','vengoth'),'spirit'),
]
CATALOG = {r[0]: {'id':r[0], 'name':r[1], 'location':r[2]} for r in RULES}


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def period(now):
    local = utc(now).astimezone(ZoneInfo('Europe/Berlin'))
    start = local.replace(hour=10, minute=0, second=0, microsecond=0)
    if local < start:
        start -= timedelta(days=1)
    return start.date().isoformat(), start, start + timedelta(days=1)


def world_name(value):
    name = value.strip()
    if not re.fullmatch(r'[A-Za-z][A-Za-z -]{1,39}', name):
        raise HTTPException(422, 'Informe um mundo válido do personagem.')
    return name.lower().title()


def parse_board(text):
    normalized = html.unescape(text).replace('\u00a0',' ').replace('’',"'")
    lines = [re.sub(r'^\s*(?:\[?\d{1,2}:\d{2}(?::\d{2})?\]?\s*)?', '', line).strip() for line in normalized.splitlines()]
    # Joining also recognizes wrapped clipboard lines; individual unknown lines remain visible in preview.
    body = re.sub(r'\s+', ' ', ' '.join(lines)).casefold()
    found = [r for r in RULES if all(term in body for term in r[3])]
    groups = [r[4] for r in found if r[4]]
    if len(groups) != len(set(groups)):
        raise HTTPException(422, 'O texto mistura estados diferentes da mesma mudança. Cole somente uma consulta ao World Board.')
    if not found:
        raise HTTPException(422, 'Nenhuma mensagem do World Board foi reconhecida. Copie as mensagens do Server Log após usar o quadro.')
    unknown = []
    for line in lines:
        clean = line.casefold()
        if not clean or any(term in clean for term in ('world board','this board will notify','maintained by charos','do not touch','you read:')):
            continue
        if not any(any(term in clean for term in rule[3]) for rule in found):
            unknown.append(line[:180])
    return [CATALOG[r[0]] for r in found], unknown[:20]


def prepare(text, observed, now):
    if observed.tzinfo is None:
        raise HTTPException(422, 'A data da verificação precisa conter o fuso horário.')
    if observed > now + timedelta(minutes=1) or observed < now - timedelta(days=7):
        raise HTTPException(422, 'Use o horário real da consulta, nos últimos sete dias e sem data futura.')
    entries, unknown = parse_board(text)
    day, start, end = period(observed)
    return {'entries':entries, 'unknown_lines':unknown, 'game_date':day, 'observed_at':observed.isoformat(),
            'expires_at':end.isoformat(), 'current':day == period(now)[0],
            'notice':'Somente as mudanças reconhecidas serão publicadas. Ausência na lista não confirma que uma mudança esteja inativa.'}


def serialize(report, now, admin=False, confirmations=(), owner=None):
    ids = json.loads(report.entries_json)
    active=[c for c in confirmations if c.owner_id and not c.revoked and c.owner_id!=report.owner_id]
    active.sort(key=lambda c:utc(c.observed_at),reverse=True)
    return {'id':report.id, 'world':report.world, 'author_name':report.author_name,
            'observed_at':utc(report.observed_at).isoformat(), 'created_at':utc(report.created_at).isoformat(),
            'game_date':report.game_date, 'expires_at':period(utc(report.observed_at))[2].isoformat(),
            'current':report.game_date == period(now)[0] and not report.withdrawn,
            'entries':[CATALOG[key] for key in ids if key in CATALOG], 'withdrawn':report.withdrawn,
            'moderation_reason':report.moderation_reason if report.withdrawn else '',
            'confirmation_count':len({c.owner_id for c in active}),
            'confirmed_by_me':bool(owner and any(c.owner_id==owner for c in active)),
            'own_report':bool(owner and report.owner_id==owner),
            'confirmations':[{'author_name':c.author_name,'observed_at':utc(c.observed_at).isoformat()} for c in active[:10]]}


def board_payload(session, world, now, admin=False, owner=None):
    records=session.exec(select(WorldBoardReport).where(WorldBoardReport.world==world)
        .order_by(WorldBoardReport.observed_at.desc(),WorldBoardReport.created_at.desc(),WorldBoardReport.id.desc()).limit(50)).all()
    confirmations=session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.report_id.in_([r.id for r in records]))).all() if records else []
    by_report={}
    for confirmation in confirmations:by_report.setdefault(confirmation.report_id,[]).append(confirmation)
    def view(report):return serialize(report,now,admin,by_report.get(report.id,()),owner)
    visible=[r for r in records if not r.withdrawn]
    latest=visible[0] if visible else None
    return {'world':world, 'latest':view(latest) if latest else None,
            'history':[view(r) for r in records], 'next_reset_at':period(now)[2].isoformat(),
            'can_moderate':admin, 'source_url':SOURCE, 'community':True,
            'contribution_progress':contribution_progress(session,owner) if owner else None}


def fingerprint(owner, world, day, entries):
    return hashlib.sha256(json.dumps([owner,world,day,sorted(e['id'] for e in entries)]).encode()).hexdigest()


def contribution_progress(session, owner, character_id=None):
    query=select(WorldBoardReport).where(WorldBoardReport.owner_id==owner,WorldBoardReport.withdrawn==False,WorldBoardReport.reward_eligible==True)
    if character_id is not None:query=query.where(WorldBoardReport.character_id==character_id)
    reports=session.exec(query).all()
    votes=session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.report_id.in_([r.id for r in reports]),WorldBoardConfirmation.revoked==False,WorldBoardConfirmation.owner_id!=None,WorldBoardConfirmation.owner_id!=owner)).all() if reports else []
    by_report={}
    for vote in votes:by_report.setdefault(vote.report_id,set()).add(vote.owner_id)
    return {'days':len({r.game_date for r in reports}),
            'confirmed_days':len({r.game_date for r in reports if len(by_report.get(r.id,set()))>=2}),
            'reports':len(reports)}
