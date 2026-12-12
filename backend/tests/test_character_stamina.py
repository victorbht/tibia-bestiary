import base64,os
from datetime import datetime,timezone,timedelta
import pytest
from sqlmodel import select
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Character,AccountDeletion
from app.models.stamina import CharacterStamina,PushDevice,StaminaDelivery,StaminaPushConfig
from app.services.character_stamina import estimate,recovery_minutes
from app.services import stamina_push
URL='/characters/1/stamina'
def body(**changes):return dict(dict(minutes=2340,logout_at=datetime.now(timezone.utc).isoformat(),target_minutes=2520,revision=0),**changes)
def session():return next(app.dependency_overrides[get_session]())
def device(client):
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization
    key=ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
    enc=lambda value:base64.urlsafe_b64encode(value).decode().rstrip('=')
    result=client.post('/online/push/devices',headers=headers(),json={'endpoint':'https://fcm.googleapis.com/wp/test-device','keys':{'p256dh':enc(key),'auth':enc(os.urandom(16))}})
    assert result.status_code==200,result.text
    with session()as s:config=stamina_push.ensure_config(s);config.scheduler_ready=True;s.add(config);s.commit()
    return result.json()['id']

def test_recovery_boundaries_wait_partial_minutes_and_cap():
    start=datetime(2026,12,12,tzinfo=timezone.utc)
    assert recovery_minutes(2340)==1090
    assert recovery_minutes(2280)==1270
    assert recovery_minutes(2520)==0
    assert estimate(2339,start,start+timedelta(minutes=12))==2339
    assert estimate(2339,start,start+timedelta(minutes=13))==2340
    assert estimate(2339,start,start+timedelta(minutes=19))==2341
    assert estimate(2519,start,start+timedelta(minutes=16))==2520
    assert estimate(0,start,start-timedelta(hours=1))==0
    assert estimate(0,start,start+timedelta(days=20))==2520
    with pytest.raises(ValueError):recovery_minutes(True)

def test_character_ownership_revision_and_login_pause(online):
    assert online.get(URL).status_code==401
    assert online.get(URL,headers=headers('bob')).status_code==404
    assert online.get(URL,headers=headers()).json()['recorded'] is False
    saved=online.put(URL,headers=headers(),json=body(logout_at=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()))
    assert saved.status_code==200,saved.text
    row=saved.json();assert row['offline'] and row['current_minutes']>=2348
    assert 'owner_id'not in row
    assert online.put(URL,headers=headers(),json=body()).status_code==409
    paused=online.post(URL+'/login',headers=headers(),json={'revision':row['revision']})
    assert paused.status_code==200 and paused.json()['offline'] is False
    assert online.post(URL+'/login',headers=headers('bob'),json={'revision':2}).status_code==404
    assert online.get(URL,headers=headers()).json()['current_minutes']==paused.json()['current_minutes']

@pytest.mark.parametrize('change',[{'minutes':2521},{'minutes':True},{'logout_at':'2099-01-01T00:00:00Z'},{'logout_at':'2026-01-01T00:00:00'},{'target_minutes':0},{'delay_minutes':-1}])
def test_invalid_records(online,change):assert online.put(URL,headers=headers(),json=body(**change)).status_code==422

def test_push_permissions_private_keys_and_no_ssrf(online):
    assert online.get('/online/push/config').status_code==401
    cfg=online.get('/online/push/config',headers=headers()).json()
    assert cfg['public_key'] and 'private_key'not in cfg and 'dispatch_token'not in cfg
    assert online.post('/internal/stamina/dispatch',json={}).status_code==401
    assert online.put(URL,headers=headers(),json=body(notifications_enabled=True)).status_code==422
    for url in ('http://localhost/','https://127.0.0.1/','https://fcm.googleapis.com.evil.test/','https://evil@fcm.googleapis.com/','https://fcm.googleapis.com:8443/'):
        assert online.post('/online/push/devices',headers=headers(),json={'endpoint':url,'keys':{'p256dh':'a'*87,'auth':'b'*22}}).status_code==422
    assert stamina_push.valid_endpoint('https://web.push.apple.com/test')
    assert not stamina_push.valid_endpoint('https://notify.windows.com.evil.test/a')
    did=device(online)
    assert online.delete('/online/push/devices/'+str(did),headers=headers('bob')).status_code==404
    assert did not in online.get('/online/push/config',headers=headers('bob')).json()['device_ids']

def test_due_delivery_once_cancel_stale_and_delete_cleanup(online,monkeypatch):
    device(online);captured=[];monkeypatch.setattr(stamina_push,'send_push',lambda device,config,payload:captured.append(payload))
    saved=online.put(URL,headers=headers(),json=body(minutes=2519,delay_minutes=0,logout_at=(datetime.now(timezone.utc)-timedelta(minutes=7)).isoformat(),notifications_enabled=True))
    assert saved.status_code==200,saved.text
    with session()as s:engine=s.bind
    assert stamina_push.dispatch(engine)==1
    assert stamina_push.dispatch(engine)==0
    assert captured[0]['character_id']==1 and 'Alice Char'in captured[0]['title']
    changed=online.put(URL,headers=headers(),json=body(minutes=2519,delay_minutes=0,logout_at=(datetime.now(timezone.utc)-timedelta(minutes=7)).isoformat(),notifications_enabled=True,revision=1))
    assert changed.status_code==200
    assert online.post(URL+'/login',headers=headers(),json={'revision':2}).status_code==200
    assert stamina_push.dispatch(engine)==0
    assert online.delete('/characters/1',headers=headers()).status_code==200
    with session()as s:
        assert s.exec(select(StaminaDelivery)).all()==[]
        assert s.exec(select(CharacterStamina)).all()==[]

def test_revoked_subscription_and_account_deletion(online,monkeypatch):
    from app.services.account_deletion import request_deletion
    did=device(online)
    assert online.put(URL,headers=headers(),json=body(minutes=2519,delay_minutes=0,logout_at=(datetime.now(timezone.utc)-timedelta(minutes=7)).isoformat(),notifications_enabled=True)).status_code==200
    with session()as s:request_deletion(s,'alice-id','alice@example.test');assert s.exec(select(PushDevice)).all()==[];assert s.exec(select(StaminaDelivery)).all()==[]

def test_delivery_retries_and_revokes_expired_devices(online,monkeypatch):
    from pywebpush import WebPushException
    import requests
    did=device(online)
    assert online.put(URL,headers=headers(),json=body(minutes=2519,delay_minutes=0,logout_at=(datetime.now(timezone.utc)-timedelta(minutes=7)).isoformat(),notifications_enabled=True)).status_code==200
    def fail(*args):
        response=requests.Response();response.status_code=503
        raise WebPushException('temporary',response=response)
    monkeypatch.setattr(stamina_push,'send_push',fail)
    with session()as s:engine=s.bind
    assert stamina_push.dispatch(engine)==0
    with session()as s:
        job=s.exec(select(StaminaDelivery)).one();assert job.status=='pending' and job.attempts==1
        job.next_attempt_at=datetime.now(timezone.utc)-timedelta(seconds=1);s.add(job);s.commit()
    def expired(*args):
        response=requests.Response();response.status_code=410
        raise WebPushException('expired',response=response)
    monkeypatch.setattr(stamina_push,'send_push',expired)
    assert stamina_push.dispatch(engine)==0
    with session()as s:assert s.get(PushDevice,did)is None and s.exec(select(StaminaDelivery)).all()==[]

def test_vapid_key_pair_is_valid_and_stable(online):
    from py_vapid import Vapid
    from cryptography.hazmat.primitives import serialization
    with session()as s:
        first=stamina_push.ensure_config(s);key=Vapid.from_string(first.private_key)
        encoded=base64.urlsafe_b64encode(key.public_key.public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)).decode().rstrip('=')
        assert encoded==first.public_key
        assert stamina_push.ensure_config(s).public_key==encoded
