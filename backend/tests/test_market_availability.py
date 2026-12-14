import copy,json
from datetime import datetime,timezone,timedelta
from sqlmodel import select
from app.models import SystemMarketAvailability,SystemMarketQuote
from app.main import app
from app.database import get_session
from test_online import online,headers
from test_system_market import credential
from test_market_capture_api import body


def empty_body(empty=('buy_offer',),name='Rope Belt',digest='a'*64):
    data=body();capture=data['preview']['captures'][0];data['preview']['captures']=[capture]
    capture.update(name=name,status='no_offers',empty_sides=list(empty),source_sha256=digest)
    for side in empty:capture[side]=None;capture['evidence'].pop(side,None)
    return data


def test_absent_sides_are_shared_coarse_idempotent_and_not_zero_prices(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    for index,empty in enumerate([('buy_offer',),('sell_offer',),('buy_offer','sell_offer')]):
        data=empty_body(empty,digest=str(index+1)*64)
        result=online.post('/market/collector/availability',headers=auth,json=data)
        assert result.status_code==200,result.text
        assert result.json()['items'][0]['status']=='imported'
        assert online.post('/market/collector/availability',headers=auth,json=data).json()['items'][0]['status']=='duplicate'
    with next(app.dependency_overrides[get_session]())as session:
        rows=session.exec(select(SystemMarketAvailability)).all()
        assert len(rows)==3 and not session.exec(select(SystemMarketQuote)).all()
        assert all(r.observed_at.minute%10==r.created_at.minute%10==0 and r.observed_at.second==0 for r in rows)
        assert rows[-1].buy_offer is rows[-1].sell_offer is None
    view=online.get('/characters/2/market/insights?scope=community',headers=headers('bob')).json()
    signal=view['liquidity_signals'][0]
    assert signal['availability_state']=='no_offers'and signal['timestamp_precision']=='10_minutes'
    assert not view['opportunities']
    assert all(k not in json.dumps(signal)for k in ('source_sha256','collector_id','fingerprint','source_file'))


def test_invalid_absence_or_missing_evidence_cannot_be_submitted(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    assert online.post('/market/collector/availability',headers=headers(),json=empty_body()).status_code==401
    for change in [{'buy_offer':0},{'empty_sides':[]},{'empty_sides':['buy_offer','buy_offer']},{'empty_sides':['sell_offer']},{'evidence':{}},{'name':'Unknown Scroll'},{'source_file':'/private/file.png'},{'requires_confirmation':False}]:
        data=empty_body();data['preview']['captures'][0].update(change)
        assert online.post('/market/collector/availability',headers=auth,json=data).status_code==422
    data=empty_body();data['preview']['world']='Antica'
    assert online.post('/market/collector/availability',headers=auth,json=data).status_code==403
    with next(app.dependency_overrides[get_session]())as session:assert not session.exec(select(SystemMarketAvailability)).all()


def test_later_absence_invalidates_old_price_and_later_full_quote_restores_it(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    full=body();full['preview']['captures']=full['preview']['captures'][:1];capture=full['preview']['captures'][0];capture['name']='Basic Void Scroll';capture['source_sha256']='1'*64
    old=datetime.now(timezone.utc)-timedelta(hours=2);capture['observed_at']=old.isoformat()
    assert online.post('/market/captures',headers=auth,json=full).status_code==200
    empty=empty_body(('sell_offer',),name='Basic Void Scroll',digest='2'*64)
    assert online.post('/market/collector/availability',headers=auth,json=empty).status_code==200
    refs=online.get('/characters/2/market/imbuement-prices?world=Deslumbra',headers=headers('bob')).json()
    assert refs['items'][0]['sell_offer']==capture['sell_offer']and refs['items'][0]['latest_availability_state']=='no_sell'
    assert online.get('/characters/2/market/imbuement-prices?world=Antica',headers=headers('bob')).json()['items']==[]
    view=online.get('/characters/2/market/insights?scope=community',headers=headers('bob')).json()
    assert view['liquidity_signals'][0]['availability_state']=='no_sell'
    capture.update(source_sha256='3'*64,observed_at=datetime.now(timezone.utc).isoformat())
    assert online.post('/market/captures',headers=auth,json=full).status_code==200
    view=online.get('/characters/2/market/insights?scope=community',headers=headers('bob')).json()
    assert view['liquidity_signals']==[]
    refs=online.get('/characters/2/market/imbuement-prices?world=Deslumbra',headers=headers('bob')).json()
    assert refs['items'][0]['sell_offer']==capture['sell_offer']


def test_withdrawn_availability_is_not_restored_by_resending(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=empty_body()
    online.post('/market/collector/availability',headers=auth,json=data)
    with next(app.dependency_overrides[get_session]())as session:record=session.exec(select(SystemMarketAvailability)).one();rid=record.id
    assert online.delete(f'/admin/market/availability/{rid}',headers=headers('bob')).status_code==403
    assert online.delete(f'/admin/market/availability/{rid}',headers=headers()).status_code==200
    assert online.post('/market/collector/availability',headers=auth,json=data).json()['items'][0]['status']=='previously_deleted'
    assert online.get('/characters/2/market/insights?scope=community',headers=headers('bob')).json()['liquidity_signals']==[]


def test_availability_retry_is_durable_and_cannot_reuse_a_complete_quote_image(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    full=body();full['preview']['captures']=full['preview']['captures'][:1]
    assert online.post('/market/captures',headers=auth,json=full).status_code==200
    bad=empty_body(digest=full['preview']['captures'][0]['source_sha256'])
    assert online.post('/market/collector/availability',headers=auth,json=bad).status_code==409
    with next(app.dependency_overrides[get_session]())as session:
        assert len(session.exec(select(SystemMarketAvailability)).all())==1


def test_benchmarks_do_not_present_old_prices_when_new_order_book_is_empty(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    full=body();full['preview']['captures']=full['preview']['captures'][:1]
    full['preview']['captures'][0]['observed_at']=(datetime.now(timezone.utc)-timedelta(hours=2)).isoformat()
    assert online.post('/market/captures',headers=auth,json=full).status_code==200
    empty=empty_body(('buy_offer','sell_offer'),name='Tibia Coin',digest='f'*64)
    assert online.post('/market/collector/availability',headers=auth,json=empty).status_code==200
    row=online.get('/characters/2/market/benchmarks?scope=community',headers=headers('bob')).json()['assets'][0]['items'][0]
    assert row['buy_offer']is row['sell_offer']is None and row['availability_state']=='no_offers'


def test_already_recorded_absence_does_not_become_a_new_price_review_on_retry(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=empty_body()
    assert online.post('/market/collector/availability',headers=auth,json=data).status_code==200
    from app.services import market_quote_review
    monkeypatch.setattr(market_quote_review,'review_system_quote',lambda *a:(_ for _ in ()).throw(AssertionError('Duplicate must not be re-reviewed')))
    result=online.post('/market/collector/availability',headers=auth,json=data)
    assert result.status_code==200 and result.json()['items'][0]['status']=='duplicate'
