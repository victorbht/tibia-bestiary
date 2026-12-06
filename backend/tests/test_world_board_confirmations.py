from datetime import datetime, timezone, timedelta
from test_online import online, headers
from test_world_board import setup_world, publish
from app.main import app
from app.database import get_session
from app.models import WorldBoardReport, WorldBoardConfirmation, Character
from app.services.world_board import contribution_progress
from sqlmodel import select


def vote(client,rid,who='bob',cid=2,when=None,share=True):
    return client.post(f'/online/world-board/{rid}/confirmation',headers=headers(who),json={'character_id':cid,'observed_at':(when or datetime.now(timezone.utc)).isoformat(),'share_author':share})

def board(client,who='alice'):
    return client.get('/online/world-board?world=Yubra',headers=headers(who)).json()


def test_identified_idempotent_reversible_confirmations(online):
    setup_world(online);rid=publish(online).json()['report_id'];before=board(online)['latest']
    assert vote(online,rid).status_code==200
    first=board(online,'bob')['latest']
    assert first['confirmation_count']==1 and first['confirmed_by_me'] and not first['own_report']
    assert first['confirmations'][0]['author_name']=='Bob Char'
    assert vote(online,rid).json()['duplicate']
    second=board(online)['latest']
    assert second['confirmation_count']==1 and second['own_report'] and not second['confirmed_by_me']
    assert second['confirmations']==first['confirmations']
    assert second['expires_at']==before['expires_at'] and second['observed_at']==before['observed_at']
    assert all(k not in str(second) for k in ('bob-id','bob@example.test','owner_id','character_id','fingerprint'))
    assert online.delete(f'/online/world-board/{rid}/confirmation',headers=headers()).status_code==404
    assert online.delete(f'/online/world-board/{rid}/confirmation',headers=headers('bob')).status_code==200
    assert board(online)['latest']['confirmation_count']==0
    assert vote(online,rid).status_code==200 and board(online)['latest']['confirmation_count']==1


def test_self_confirmation_other_characters_world_consent_and_auth(online):
    setup_world(online);rid=publish(online).json()['report_id']
    assert vote(online,rid,who='alice',cid=1).status_code==409
    extra=online.post('/characters',headers=headers(),json={'name':'Other Alice','world':'Yubra'}).json()['id']
    assert vote(online,rid,who='alice',cid=extra).status_code==409
    assert vote(online,rid,cid=1).status_code==404
    assert vote(online,rid,share=False).status_code==422
    for session in app.dependency_overrides[get_session]():
        char=session.get(Character,2);char.world='Antica';session.add(char);session.commit()
    assert vote(online,rid).status_code==404
    assert online.delete(f'/online/world-board/{rid}/confirmation').status_code==401


def test_expired_withdrawn_superseded_and_invalid_observation_rejected(online):
    setup_world(online);rid=publish(online).json()['report_id'];original=board(online)['latest']
    for when in (datetime.now(timezone.utc)+timedelta(hours=1),datetime.now(timezone.utc)-timedelta(hours=1),datetime.now()):
        assert vote(online,rid,when=when).status_code==422
    for session in app.dependency_overrides[get_session]():
        row=session.get(WorldBoardReport,rid);row.withdrawn=True;session.add(row);session.commit()
    assert vote(online,rid).status_code==409
    for session in app.dependency_overrides[get_session]():
        row=session.get(WorldBoardReport,rid);row.withdrawn=False;row.game_date='2000-01-01';session.add(row);session.commit()
    assert vote(online,rid).status_code==409
    for session in app.dependency_overrides[get_session]():
        row=session.get(WorldBoardReport,rid);row.game_date=original['game_date'];session.add(row)
        session.add(WorldBoardReport(world='Yubra',owner_id='someone',author_name='New Observer',observed_at=datetime.now(timezone.utc),game_date=original['game_date'],entries_json='[]',fingerprint='newer',reward_eligible=True));session.commit()
    assert vote(online,rid).status_code==409


def seed_history(session):
    for day in range(7):
        for world in ('Yubra','Antica'):
            row=WorldBoardReport(world=world,owner_id='alice-id',character_id=1,author_name='Alice',observed_at=datetime(2026,11,day+1,12,tzinfo=timezone.utc),game_date=f'2026-11-{day+1:02}',entries_json='[]',fingerprint=f'history-{day}-{world}',reward_eligible=True)
            session.add(row);session.flush()
            if world=='Yubra' and day<3:
                for owner in ('bob-id','carol-id'):
                    session.add(WorldBoardConfirmation(report_id=row.id,owner_id=owner,author_name='Observer',observed_at=datetime(2026,11,day+1,13,tzinfo=timezone.utc),fingerprint=f'vote-{day}-{owner}'))
    session.commit()


def test_badges_count_distinct_days_and_revoke_credit(online):
    setup_world(online)
    for session in app.dependency_overrides[get_session]():seed_history(session)
    data=online.get('/online/achievements',headers=headers()).json();badges={b['id']:b for b in data['items']}
    assert data['total']==70
    assert badges['world_board_sentinel']['unlocked'] and badges['world_board_sentinel']['current']==7
    assert badges['world_board_trusted']['unlocked'] and badges['world_board_trusted']['current']==3
    for session in app.dependency_overrides[get_session]():
        assert contribution_progress(session,'alice-id',2)['days']==0
        assert contribution_progress(session,'bob-id')['days']==0
        row=session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.owner_id=='bob-id')).first();row.revoked=True;session.add(row);session.commit()
    assert next(b for b in online.get('/online/achievements',headers=headers()).json()['items'] if b['id']=='world_board_trusted')['current']==2


def test_account_deletion_and_moderation_remove_badge_credit(online):
    setup_world(online)
    for session in app.dependency_overrides[get_session]():
        seed_history(session)
        from app.services.account_deletion import request_deletion
        request_deletion(session,'bob-id','bob@example.test')
    badges={b['id']:b for b in online.get('/online/achievements',headers=headers()).json()['items']}
    assert not badges['world_board_trusted']['unlocked'] and badges['world_board_sentinel']['unlocked']
    for session in app.dependency_overrides[get_session]():
        for row in session.exec(select(WorldBoardReport).where(WorldBoardReport.owner_id=='alice-id')).all():
            row.withdrawn=True;session.add(row)
        session.commit();assert contribution_progress(session,'alice-id')['days']==0
        assert all(c.author_name=='Conta excluída' and c.revoked for c in session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.owner_id==None)).all())


def test_single_votes_on_different_reports_never_combine(online):
    setup_world(online)
    for session in app.dependency_overrides[get_session]():
        for i,owner in enumerate(('bob-id','carol-id')):
            row=WorldBoardReport(world='Yubra',owner_id='alice-id',character_id=1,author_name='Alice',observed_at=datetime.now(timezone.utc),game_date='2026-12-01',entries_json='[]',fingerprint=f'split-{i}',reward_eligible=True)
            session.add(row);session.flush();session.add(WorldBoardConfirmation(report_id=row.id,owner_id=owner,author_name='Other',observed_at=datetime.now(timezone.utc),fingerprint=f'split-vote-{i}'))
        session.commit();assert contribution_progress(session,'alice-id')['confirmed_days']==0
