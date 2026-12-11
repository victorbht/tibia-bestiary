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

# Explicit stage observations are not inferred from native World Board phrases.
STAGES={
 'hive':{'name':'The Hive · Hive Born','location':'Quirefang / Gray Island','source_url':'https://www.tibiawiki.com.br/wiki/Hive_Born_World_Change','stages':{
  1:'Estágio inicial de tarefas para avançar a ofensiva contra a colmeia.',
  2:'Torre leste liberada; tarefas do estágio 2 contribuem para a próxima abertura.',
  3:'Maior abertura da Hive, incluindo torre oeste. Hive Gates ainda exigem liberação pessoal; Ladybug depende deste estágio.'}},
 'fiehonja':{'name':'Fiehonja · Deeplings','location':'Quirefang, abaixo de Gray Beach','source_url':'https://www.tibiawiki.com.br/wiki/Deeplings_World_Change','stages':{
  1:'Fase inicial de cooperação dos Deeplings; confira os guias e tarefas da região.',
  2:'Fase de entrega de corais. Drowned Library disponível neste estágio; progressão pessoal continua necessária.',
  3:'Área de Manta Rays e encontros com os guardians; elegibilidade pessoal e rota do boss ainda precisam ser conferidas.'}}
}
for change,definition in STAGES.items():
 for stage,description in definition['stages'].items():
  key=f'stage-{change}-{stage}'
  CATALOG[key]={'id':key,'name':f"{definition['name']} · estágio {stage}",'location':definition['location'],'description':description,'source_url':definition['source_url'],'change':change,'stage':stage}
DESCRIPTIONS={
 'fury-gates':'Portal temporário para Fury Hell; confirme a cidade antes de viajar.',
 'chakoya-iceberg':'Iceberg temporário com Chakoyas na costa de Tiquanda.',
 'poacher-wildlife':'Covil ocupado por animais; a composição difere das outras rotações.',
 'poacher-hunters':'Caçadores ocupam o covil. Esta não é a rotação dos lobos espectrais.',
 'poacher-hauntings':'Oportunidade de encontrar Gloom Wolf e Ghost Wolf no covil.',
 'hive-outpost':'Posto temporário de insetoides perto de Liberty Bay; não indica o estágio da Hive em Quirefang.',
 'jungle-camp':'Acampamento temporário em Tiquanda; confira ocupantes e localização.',
 'nightmare-coast':'Sandstorm indica acesso às Nightmare Isles pela costa norte de Darama.',
 'nightmare-river':'Sandstorm indica acesso às Nightmare Isles pelo rio perto de Drefia.',
 'nightmare-tarpits':'Sandstorm indica acesso às Nightmare Isles nos tar pits de Ankrahmun.',
 'grimvale':'Lua cheia altera a atividade de Grimvale; requisitos pessoais de bosses continuam valendo.',
 'stampede':'Elefantes assustados atravessam Tiquanda durante esta mudança.',
 'bank-robbery':'Um roubo afeta o banco indicado pelo jogo; o texto reconhecido não confirma a cidade.',
 'nomads':'Acampamento de Nomads no deserto. Confirme qual dos pontos está ocupado.',
 'thawing':'O degelo revela flora na região dos Mammoths de Svargrond.',
 'river-runs-deep':'Mudança no rio da Zao Steppe, associada à pesca de Sandfish.',
 'noodles':'Noodles deixou o castelo de Thais; confira a busca no jogo.',
 'oriental-trader':'Yasir pode comprar produtos de criaturas. A cidade precisa ser conferida separadamente.',
 'lumberjack':'Lenhadores atuam ao norte de Carlin; observe a área da mudança.',
 'fire-from-earth':'Atividade vulcânica em Goroma; a condição do mundo não substitui acessos pessoais.',
 'kingsday':'Comemorações em Thais; confira as atividades disponíveis no jogo.',
 'down-drain':'Alagamento perto de Outlaw Camp; a rota pode mudar.',
 'bored':'Wyda procura entretenimento em Green Claw Swamp.',
 'warpath':'Bibby Bloodbath e seu grupo estão em atividade; confirme o local.',
 'spider-nest':'Atividade de aranhas associada a Mamma Longlegs; verifique o respawn.',
 'devovorga':'Oportunidade ligada às essências de Devovorga em Vengoth.',
 'chyllfroest':'Acesso sazonal à ilha gelada; confira a ponte e os requisitos da área.',
 'spirit-darama':'Spirit Gate nas montanhas de Darama, com criaturas espectrais.',
 'spirit-ghostlands':'Spirit Gate em Ghostlands, com criaturas espectrais.',
 'spirit-vengoth':'Spirit Gate em Vengoth, com criaturas espectrais.'}
for key,description in DESCRIPTIONS.items():
 CATALOG[key].update(description=description,source_url=SOURCE)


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
            'report_kind':'stage'if any(key.startswith('stage-')for key in ids)else'board',
            'entries':[CATALOG[key] for key in ids if key in CATALOG], 'withdrawn':report.withdrawn,
            'moderation_reason':report.moderation_reason if report.withdrawn else '',
            'confirmation_count':len({c.owner_id for c in active}),
            'confirmed_by_me':bool(owner and any(c.owner_id==owner for c in active)),
            'own_report':bool(owner and report.owner_id==owner),
            'confirmations':[{'author_name':c.author_name,'observed_at':utc(c.observed_at).isoformat()} for c in active[:10]]}


def board_payload(session, world, now, admin=False, owner=None):
    records=session.exec(select(WorldBoardReport).where(WorldBoardReport.world==world)
        .order_by(WorldBoardReport.observed_at.desc(),WorldBoardReport.created_at.desc(),WorldBoardReport.id.desc()).limit(50)).all()
    history_records=list(records)
    # Explicit stage reports must never push the last native consultation out of the history window.
    native=session.exec(select(WorldBoardReport).where(WorldBoardReport.world==world,WorldBoardReport.withdrawn==False,~WorldBoardReport.entries_json.contains('"stage-')).order_by(WorldBoardReport.observed_at.desc(),WorldBoardReport.created_at.desc(),WorldBoardReport.id.desc()).limit(1)).first()
    stage_rows={}
    for change in STAGES:
        row=session.exec(select(WorldBoardReport).where(WorldBoardReport.world==world,WorldBoardReport.withdrawn==False,WorldBoardReport.entries_json.contains(f'"stage-{change}-')).order_by(WorldBoardReport.observed_at.desc(),WorldBoardReport.created_at.desc(),WorldBoardReport.id.desc()).limit(1)).first()
        if row:stage_rows[change]=row
    records=list({r.id:r for r in [*records,*([native]if native else []),*stage_rows.values()]}.values())
    confirmations=session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.report_id.in_([r.id for r in records]))).all() if records else []
    by_report={}
    for confirmation in confirmations:by_report.setdefault(confirmation.report_id,[]).append(confirmation)
    def view(report):return serialize(report,now,admin,by_report.get(report.id,()),owner)
    latest=native
    stage_reports={key:view(row)for key,row in stage_rows.items()}
    return {'world':world, 'latest':view(latest) if latest else None,'stage_reports':stage_reports,'stage_catalog':STAGES,
            'history':[view(r) for r in history_records], 'next_reset_at':period(now)[2].isoformat(),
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
