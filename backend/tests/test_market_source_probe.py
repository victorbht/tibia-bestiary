from datetime import datetime, timezone, timedelta
import httpx
from app.services.market_source_probe import probe_world, ASSETS

NOW=datetime(2026,12,13,12,tzinfo=timezone.utc)
def run(rows,worlds=None):
    def reply(request):
        assert request.url.host=='api.tibiamarket.top'
        return httpx.Response(200,json=(worlds if worlds is not None else [{'name':'Yubra','last_update':'2026-08-31T17:29:47'}])if request.url.path=='/world_data'else rows)
    with httpx.Client(transport=httpx.MockTransport(reply))as client:
        return probe_world('Yubra',client=client,now=NOW)
def quote(id,age=1,**extra):
    return dict(dict(id=id,time=(NOW-timedelta(hours=age)).timestamp(),buy_offer=100,sell_offer=120),**extra)

def test_http_success_does_not_make_old_prices_current():
    data=run([quote(id,2000)for id in ASSETS])
    assert data['status']=='stale' and all(q['stale']for q in data['quotes'])
    assert data['checked_at']!=data['quotes'][0]['observed_at']
    assert data['source_last_scan']=='2026-08-31T17:29:47'

def test_recent_complete_partial_and_unsupported_are_distinct():
    assert run([quote(id)for id in ASSETS])['status']=='available'
    assert run([quote(22118)])['status']=='partial'
    assert run([],worlds=[])['status']=='unsupported'
    assert run([])['status']=='no_data'

def test_missing_prices_future_dates_crossed_offers_and_bad_ids_are_not_imported():
    data=run([quote(22118,sell_offer=-1),quote(22721,buy_offer=200,sell_offer=100),quote(22516,time=(NOW+timedelta(hours=1)).timestamp()),quote(99999)])
    assert data['status']=='partial' and data['quotes'][0]['sell_offer']is None
    assert data['rejected']==3
    assert not run([quote(22118,buy_offer=True)])['quotes']

def test_source_failure_is_not_a_zero_price():
    def reply(request):return httpx.Response(503,text='unavailable')
    with httpx.Client(transport=httpx.MockTransport(reply))as client:
        data=probe_world('Yubra',client=client,now=NOW)
    assert data['status']=='unavailable' and data['quotes']==[]
