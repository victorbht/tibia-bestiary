from datetime import datetime,timezone
from sqlmodel import select
from test_online import online,headers
from test_system_market import credential
from test_market_capture_api import body
from app.main import app
from app.database import get_session
from app.models import SystemMarketQuote,MarketObservation
from app.services.market_time import approximate,migrate_system_clocks


def test_system_times_are_coarse_on_write_public_history_latest_insights_and_receipts(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};payload=body()
    r=online.post('/market/captures',headers=auth,json=payload);assert r.status_code==200,r.text
    status=online.get('/market/collector',headers=auth);assert status.status_code==200
    assert status.json()['timestamp_precision_seconds']==600
    assert online.get('/market/collector',headers=headers()).status_code==401
    for path in ['/characters/2/market/observations?scope=community','/characters/2/market/latest?scope=community&name=Tibia%20Coin']:
        result=online.get(path,headers=headers('bob'));assert result.status_code==200,result.text
        for row in result.json()['items']:
            assert row['timestamp_precision']=='10_minutes' and row['recency_label']
            for field in ('observed_at','created_at'):
                stamp=datetime.fromisoformat(row[field]);assert stamp.minute%10==0 and stamp.second==0 and stamp.microsecond==0
            assert not {'source_file','source_sha256','collector_id','fingerprint','payload_hash'}&row.keys()
    # Private exact evidence still deduplicates after storage was rounded.
    assert online.post('/market/captures',headers=auth,json=payload).json()['duplicates']==3
    with next(app.dependency_overrides[get_session]())as session:
        for row in session.exec(select(SystemMarketQuote)):
            assert row.observed_at.minute%10==0 and row.observed_at.second==0


def test_manual_users_keep_exact_timestamps_and_migration_only_changes_system_table(online,monkeypatch):
    key=credential(online,monkeypatch);online.post('/market/captures',headers={'Authorization':'Bearer '+key['token']},json=body())
    exact=datetime(2026,12,12,12,17,42,654321,tzinfo=timezone.utc)
    result=online.post('/characters/1/market/observations',headers=headers(),json={'name':'Gold Token','world':'Deslumbra','buy_offer':50000,'sell_offer':60000,'observed_at':exact.isoformat(),'shared':True})
    assert result.status_code==200,result.text
    rowid=result.json()['id']
    with next(app.dependency_overrides[get_session]())as session:
        system=session.exec(select(SystemMarketQuote)).first();system.observed_at=exact;system.created_at=exact;session.add(system);session.commit()
        migrate_system_clocks(session.connection());session.commit();session.expire_all()
        assert session.exec(select(SystemMarketQuote)).first().observed_at.replace(tzinfo=timezone.utc)==approximate(exact)
        assert session.get(MarketObservation,rowid).observed_at.replace(tzinfo=timezone.utc)==exact
        migrate_system_clocks(session.connection());session.commit()
    public=online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['items']
    manual=next(row for row in public if row['source']=='community')
    assert datetime.fromisoformat(manual['observed_at'])==exact and 'timestamp_precision'not in manual
