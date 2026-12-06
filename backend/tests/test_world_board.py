from datetime import datetime, timezone, timedelta
import pytest
from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import Character, WorldBoardReport
from app.services.world_board import parse_board, period, prepare, board_payload

TEXT='''06:01 You see the world board.
This board will notify you of currently active mini world changes all over Tibia.
You read: Maintained by Charos (Do not touch the leaflets!)
06:01 Oriental ships sighted! A trader for exotic creature products may currently be visiting Carlin, Ankrahmun or Liberty Bay.
06:01 Poachers have slaughtered nearly all wild animals north of the Green Claw Swamp. But vengeful spirits show up there now!
06:01 Adventurers have told of a Spirit Gate in Vengoth. Fight the restless undead!'''

def setup_world(client):
    for session in app.dependency_overrides[get_session]():
        for cid in (1,2):
            char=session.get(Character,cid);char.world='Yubra';session.add(char)
        session.commit()

def payload(text=TEXT,when=None):
    return {'character_id':1,'text':text,'observed_at':(when or datetime.now(timezone.utc)).isoformat()}

def publish(client,**kwargs):
    return client.post('/online/world-board',headers=headers(),json={**payload(**kwargs),'world':'Yubra','share_author':True})

def test_parser_recognizes_timestamped_board_without_inventing_yasir_city():
    entries,unknown=parse_board(TEXT)
    assert {e['id'] for e in entries}=={'oriental-trader','poacher-hauntings','spirit-vengoth'}
    assert 'não confirmada' in next(e for e in entries if e['id']=='oriental-trader')['location']
    assert unknown==[]


def test_wrapped_lines_unknown_and_conflicting_rotations():
    entries,unknown=parse_board(TEXT.replace('Oriental ships sighted! A trader','Oriental ships sighted!\nA trader')+'\nThis is an unknown new event.')
    assert len(entries)==3 and unknown==['This is an unknown new event.']
    from fastapi import HTTPException
    with pytest.raises(HTTPException):parse_board(TEXT+'\nPoachers are ravaging the wildlife north of the Green Claw Swamp.')
    with pytest.raises(HTTPException):parse_board('Nothing related to this board.')

@pytest.mark.parametrize('stamp,day,reset',[
 ('2026-12-05T08:59:59+00:00','2026-12-04','2026-12-05T10:00:00+01:00'),
 ('2026-12-05T09:00:00+00:00','2026-12-05','2026-12-06T10:00:00+01:00'),
 ('2026-08-23T07:59:59+00:00','2026-08-22','2026-08-23T10:00:00+02:00'),
 ('2026-08-23T08:00:00+00:00','2026-08-23','2026-08-24T10:00:00+02:00'),
 ('2026-03-28T12:00:00+00:00','2026-03-28','2026-03-29T10:00:00+02:00'),
])
def test_server_save_uses_berlin_and_dst(stamp,day,reset):
    result=period(datetime.fromisoformat(stamp));assert result[0]==day;assert result[2].isoformat()==reset


def test_preview_shared_world_author_and_no_private_identifiers(online):
    setup_world(online)
    preview=online.post('/online/world-board/preview',headers=headers(),json=payload())
    assert preview.status_code==200 and preview.json()['world']=='Yubra'
    assert preview.json()['author_name']=='Alice Char'
    assert publish(online).status_code==200
    result=online.get('/online/world-board?world=yUbRa',headers=headers('bob')).json()
    assert result['latest']['author_name']=='Alice Char' and result['latest']['current'] is True
    assert len(result['latest']['entries'])==3
    assert all(k not in str(result) for k in ('alice-id','alice@example.test','owner_id','character_id','fingerprint','entries_json'))
    assert online.get('/online/world-board?world=Antica',headers=headers('bob')).json()['latest'] is None


def test_permissions_validation_and_consent(online):
    setup_world(online)
    assert online.get('/online/world-board?world=Yubra').status_code==401
    assert online.post('/online/world-board/preview',headers=headers('bob'),json=payload()).status_code==404
    assert online.post('/online/world-board',headers=headers(),json={**payload(),'share_author':False}).status_code==422
    assert online.post('/online/world-board',headers=headers(),json={**payload(),'share_author':'true'}).status_code==422
    assert online.post('/online/world-board/preview',headers=headers(),json=payload(when=datetime.now(timezone.utc)+timedelta(hours=1))).status_code==422
    data=payload();data['observed_at']='2026-12-05T10:00:00'
    assert online.post('/online/world-board/preview',headers=headers(),json=data).status_code==422
    assert online.get('/online/world-board?world=%3Cscript%3E',headers=headers()).status_code==422
    assert online.post('/online/world-board/preview',headers=headers(),json=payload(text='x'*20001)).status_code==422


def test_idempotency_keeps_timestamp_and_single_badge(online):
    setup_world(online)
    original=publish(online).json()
    again=publish(online,text=TEXT.replace('06:01','06:02')).json()
    assert again['duplicate'] and again['report_id']==original['report_id']
    result=online.get('/online/world-board?world=Yubra',headers=headers()).json()
    assert len(result['history'])==1
    badge=next(b for b in online.get('/online/achievements',headers=headers()).json()['items'] if b['id']=='world_board_first')
    assert badge['unlocked'] and badge['current']==1
    assert next(b for b in online.get('/online/achievements',headers=headers('bob')).json()['items'] if b['id']=='world_board_first')['unlocked'] is False
    assert publish(online,text='A fiery fury gate has opened.').status_code==429


def test_expired_reports_preserved_without_reward_and_no_false_current(online):
    setup_world(online)
    old=datetime.now(timezone.utc)-timedelta(days=2)
    assert publish(online,when=old).status_code==200
    data=online.get('/online/world-board?world=Yubra',headers=headers()).json()
    assert data['latest']['current'] is False and len(data['history'])==1
    badges=online.get('/online/achievements',headers=headers()).json()['items']
    assert next(b for b in badges if b['id']=='world_board_first')['unlocked'] is False


def test_new_day_invalidates_existing_and_moderation_falls_back_to_valid_record(online,monkeypatch):
    setup_world(online);report=publish(online).json()['report_id']
    assert online.post(f'/online/world-board/{report}/withdraw',headers=headers(),json={'reason':'Consulta incorreta'}).status_code==403
    from app.services import online_auth
    original=online_auth.provider_request
    def admin_provider(method,path,*,token=None,**kwargs):
        if token=='admin':return {'id':'admin-id','email':'admin@example.test','email_confirmed_at':'2026-01-01'}
        return original(method,path,token=token,**kwargs)
    monkeypatch.setattr(online_auth,'provider_request',admin_provider)
    for session in app.dependency_overrides[get_session]():
        assert board_payload(session,'Yubra',datetime.now(timezone.utc)+timedelta(days=1))['latest']['current'] is False
    assert online.post(f'/online/world-board/{report}/withdraw',headers=headers('admin'),json={'reason':'Consulta incorreta'}).status_code==200
    result=online.get('/online/world-board?world=Yubra',headers=headers('bob')).json()
    assert result['latest'] is None and result['history'][0]['withdrawn']
    assert result['history'][0]['moderation_reason']=='Consulta incorreta'
    assert not next(b for b in online.get('/online/achievements',headers=headers()).json()['items'] if b['id']=='world_board_first')['unlocked']
    assert publish(online).json()['withdrawn'] is True


def test_account_deletion_anonymizes_shared_history(online,monkeypatch):
    setup_world(online);publish(online)
    from app.services.account_deletion import request_deletion
    for session in app.dependency_overrides[get_session]():
        request_deletion(session,'alice-id','alice@example.test')
    data=online.get('/online/world-board?world=Yubra',headers=headers('bob')).json()
    assert data['latest']['author_name']=='Conta excluída'


def test_old_import_does_not_replace_newer_observation(online):
    setup_world(online);publish(online)
    bob={**payload(when=datetime.now(timezone.utc)-timedelta(hours=3)),'character_id':2,'world':'Yubra','share_author':True}
    assert online.post('/online/world-board',headers=headers('bob'),json=bob).status_code==200
    data=online.get('/online/world-board?world=Yubra',headers=headers()).json()
    assert data['latest']['author_name']=='Alice Char' and len(data['history'])==2


def test_publish_rejects_world_changed_after_preview(online):
    setup_world(online)
    preview=online.post('/online/world-board/preview',headers=headers(),json=payload()).json()
    assert preview['world']=='Yubra'
    for session in app.dependency_overrides[get_session]():
        char=session.get(Character,1);char.world='Antica';session.add(char);session.commit()
    assert publish(online).status_code==409
    assert online.get('/online/world-board?world=Antica',headers=headers()).json()['latest'] is None
