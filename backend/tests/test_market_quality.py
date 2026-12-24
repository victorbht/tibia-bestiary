from datetime import datetime,timezone,timedelta
import json
from sqlmodel import select
from app.main import app
from app.database import get_session
from app.models import MarketObservation,SharedMarketQuote,MarketQuoteModeration,MarketQuoteReport,SystemMarketAvailability
from app.services.account_deletion import request_deletion
from test_online import online,headers
from test_community_market import post,public,A,B
from test_system_market import credential


def shared(client,**extra):
    own=post(client,shared=True,**extra)
    return own,public(client)['items'][0]

def report(client,row,**extra):
    return client.post(B+'/reports',headers=headers('bob'),json={'quote_id':row['id'],'version':row['version'],'reason':'price',**extra})

def resolve(client,row,decision='exclude',**extra):
    return client.post(f"/admin/market/reports/{row['id']}/resolve",headers=headers(),json={'decision':decision,'revision':row['revision'],'note':'Preço conferido pela administração',**extra})


def test_reporting_is_idempotent_private_and_does_not_hide_quote(online):
    own,row=shared(online)
    assert online.post(B+'/reports',json={}).status_code==401
    assert online.post(A+'/reports',headers=headers('bob'),json={'quote_id':row['id'],'version':row['version'],'reason':'price'}).status_code==404
    result=report(online,row)
    assert result.status_code==200,result.text
    assert report(online,row).json()['id']==result.json()['id']
    assert not {'owner_id','author_name','character_id','source_sha256','collector_id'}&result.json()['quote'].keys()
    assert public(online)['total']==1
    assert online.get('/admin/market/reports',headers=headers('bob')).status_code==403
    assert online.post('/admin/market/reports/1/resolve',headers=headers('bob'),json={'decision':'exclude','revision':0,'note':'teste'}).status_code==403
    for bad in (0,True,-1_000_000_000_000,2**64):
        assert report(online,{**row,'id':bad}).status_code in (404,422)
    assert report(online,{**row,'version':'0'*64}).status_code==409


def test_exclusion_restore_and_correction_preserve_private_record(online,monkeypatch):
    monkeypatch.setenv('BESTIARY_ADMIN_EMAILS','alice@example.test')
    own,row=shared(online);r=report(online,row).json()
    done=resolve(online,r);assert done.status_code==200,done.text
    assert public(online)['total']==0
    assert online.get(B+'/latest?scope=community&name=Gold%20Token',headers=headers('bob')).json()['items']==[]
    assert online.get(A+'/observations',headers=headers()).json()['items'][0]['id']==own['id']
    assert resolve(online,r).status_code==409
    assert resolve(online,done.json(),'keep').status_code==200
    assert public(online)['total']==1
    latest=online.get('/admin/market/reports?status=all',headers=headers()).json()['items'][0]
    assert resolve(online,latest).status_code==200
    edited=online.put(A+f"/observations/{own['id']}",headers=headers(),json={'name':'Gold Token','world':'Antica','buy_offer':110,'sell_offer':160,'observed_at':datetime.now(timezone.utc).isoformat()})
    assert edited.status_code==200,edited.text
    corrected=public(online)['items'][0]
    assert corrected['version']!=row['version'] and corrected['buy_offer']==110
    stale=online.get('/admin/market/reports?status=all',headers=headers()).json()['items'][0]
    assert stale['changed']
    assert resolve(online,stale).status_code==409
    assert resolve(online,stale,'close').status_code==200
    assert public(online)['total']==1


def test_private_ids_and_removed_quotes_cannot_be_reported(online):
    own=post(online)
    assert report(online,{'id':own['id'],'version':'0'*64}).status_code==404
    _,row=shared(online)
    with next(app.dependency_overrides[get_session]())as s:
        record=s.exec(select(SharedMarketQuote)).first();s.delete(record);s.commit()
    assert report(online,row).status_code==404


def test_coverage_distinguishes_recent_stale_missing_and_unknown_sides(online):
    shared(online,name='Gold Token',buy_offer=None,sell_offer=150)
    shared(online,name='Silver Token',observed_at=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat())
    result=online.get(B+'/quality?world=Antica&group=anchors',headers=headers('bob'))
    assert result.status_code==200,result.text
    data=result.json();assert data['target_total']==3
    assert data['counts']=={'recent':1,'stale':1,'missing':1,'buy':0,'sell':1,'no_offers':0}
    gold=next(r for r in data['items']if r['name']=='Gold Token')['quote'];assert gold['buy_offer']is None and not gold.get('empty_buy')
    other=online.get(B+'/quality?world=Deslumbra&group=anchors',headers=headers('bob')).json();assert other['counts']['missing']==3
    missing=online.get(B+'/quality?world=Antica&group=anchors&state=missing',headers=headers('bob')).json();assert missing['total']==1 and missing['items'][0]['quote']is None


def test_system_availability_reports_keep_coarse_clocks_and_explicit_absence(online,monkeypatch):
    key=credential(online,monkeypatch)
    with next(app.dependency_overrides[get_session]())as s:
        stamp=datetime.now(timezone.utc).replace(second=37)
        r=SystemMarketAvailability(collector_id=key['id'],fingerprint='test',source_sha256='private',payload_hash='private',item_name='gold token',display_name='Gold Token',world='Deslumbra',empty_buy=True,empty_sell=True,observed_at=stamp,created_at=stamp)
        s.add(r);s.commit()
    data=online.get(B+'/quality?world=Deslumbra&group=anchors',headers=headers('bob')).json()
    assert data['counts']['recent']==1 and data['counts']['no_offers']==1
    row=next(r for r in data['items']if r['name']=='Gold Token')['quote']
    assert row['id']< -1_000_000_000_000 and datetime.fromisoformat(row['observed_at']).second==0
    assert 'private'not in json.dumps(row)
    r=report(online,row);assert r.status_code==200,r.text
    assert resolve(online,r.json()).status_code==200
    assert online.get(B+'/quality?world=Deslumbra&group=anchors',headers=headers('bob')).json()['counts']['missing']==3


def test_delete_reporter_keeps_independent_moderation(online,monkeypatch):
    monkeypatch.setenv('BESTIARY_ADMIN_EMAILS','alice@example.test')
    _,row=shared(online);r=report(online,row).json();assert resolve(online,r).status_code==200
    with next(app.dependency_overrides[get_session]())as s:
        request_deletion(s,'bob-id','bob@example.test')
        assert not s.exec(select(MarketQuoteReport)).all()
        assert s.exec(select(MarketQuoteModeration)).first().decision=='exclude'
    assert online.get(A+'/observations?scope=community',headers=headers()).json()['total']==0


def test_exclusion_falls_back_before_ranking_and_backfill_does_not_restore_bad_version(online,monkeypatch):
    monkeypatch.setenv('BESTIARY_ADMIN_EMAILS','alice@example.test')
    shared(online,buy_offer=90,sell_offer=140,observed_at=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat())
    _,row=shared(online)
    assert resolve(online,report(online,row).json()).status_code==200
    latest=online.get(B+'/latest?scope=community&name=Gold%20Token',headers=headers('bob')).json()['items']
    assert len(latest)==1 and latest[0]['buy_offer']==90
    monkeypatch.setenv('BESTIARY_MARKET_SHARED','1')
    from app.services.community_market import backfill_shared_quotes
    with next(app.dependency_overrides[get_session]())as s:
        backfill_shared_quotes(s);s.commit()
    assert public(online)['total']==1


def test_reports_quota_is_account_scoped_but_retries_remain_idempotent(online):
    _,row=shared(online)
    with next(app.dependency_overrides[get_session]())as s:
        for i in range(20):s.add(MarketQuoteReport(owner_id='bob-id',quote_id=100+i,quote_version='b'*64,snapshot_json='{}',reason='price'))
        s.commit()
    assert report(online,row).status_code==429
    with next(app.dependency_overrides[get_session]())as s:
        s.add(MarketQuoteReport(owner_id='bob-id',quote_id=row['id'],quote_version=row['version'],snapshot_json=json.dumps(row),reason='price'));s.commit()
    assert report(online,row).status_code==200


def test_system_price_exclusion_applies_to_public_history_and_references(online,monkeypatch):
    from test_market_capture_api import body
    key=credential(online,monkeypatch)
    capture=online.post('/market/captures',headers={'Authorization':'Bearer '+key['token']},json=body());assert capture.status_code==200,capture.text
    row=next(r for r in public(online)['items']if r['display_name']=='Gold Token')
    assert row['id']<0 and row['id']> -1_000_000_000_000
    assert resolve(online,report(online,row).json()).status_code==200
    assert row['id']not in [r['id']for r in public(online)['items']]
    latest=online.get(B+'/latest?scope=community&name=Gold%20Token',headers=headers('bob')).json()['items'];assert latest==[]
