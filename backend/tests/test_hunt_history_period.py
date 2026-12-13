from datetime import datetime,timedelta,timezone
from test_online import online,headers
from test_weekly_performance import insert
from app.main import app
from app.database import get_session


def test_weekly_period_links_filter_history_aggregate_and_pagination(online):
    start=datetime(2026,12,7,3,tzinfo=timezone.utc)
    until=datetime(2026,12,9,3,tzinfo=timezone.utc)
    slug='darashia-minotaurs'
    with next(app.dependency_overrides[get_session]())as session:
        for i,at in enumerate([start-timedelta(seconds=1),start,until-timedelta(seconds=1),until]):
            insert(session,1,at,1,3600,100*(i+1),50*(i+1),previous=i,slug=slug)
        insert(session,2,start,1,3600,99999,99999,slug=slug)
        session.commit()
    weekly=online.get('/characters/1/hunt-performance/weekly?end=2026-12-08',headers=headers()).json()
    period=weekly['periods']['current']
    assert datetime.fromisoformat(period['start_at'])==start
    assert datetime.fromisoformat(period['end_at_exclusive'])==until
    query={'spot_slug':slug,'since':period['start_at'],'until':period['end_at_exclusive'],'page_size':1}
    path='/characters/1/hunt-analyser/history'
    result=online.get(path,params=query,headers=headers())
    assert result.status_code==200,result.text
    data=result.json()
    assert data['total']==2 and len(data['items'])==1
    assert data['items'][0]['summary']['raw_xp_gain']==300
    assert data['comparison']['sessions']==2 and data['comparison']['raw_xp_gain']['total']==500
    assert data['comparison']['raw_xp_gain']['per_hour']==250
    metric=weekly['items'][0]['current']['raw_xp_gain']
    assert metric['per_hour']==data['comparison']['raw_xp_gain']['per_hour']
    second=online.get(path,params={**query,'page':2},headers=headers()).json()
    assert second['items'][0]['summary']['raw_xp_gain']==200
    assert second['comparison']==data['comparison']
    assert online.get(path,params={'spot_slug':slug},headers=headers()).json()['total']==4
    assert online.get(path,params=query,headers=headers('bob')).status_code==404


def test_history_period_validation_and_missing_kill_baseline(online):
    path='/characters/1/hunt-analyser/history'
    for params in [{'since':'2026-12-07T00:00:00'}, {'until':'bad'},
                   {'since':'2026-12-09T00:00:00Z','until':'2026-12-07T00:00:00Z'},
                   {'since':'2026-12-09T00:00:00Z','until':'2026-12-09T00:00:00Z'}]:
        assert online.get(path,params=params,headers=headers()).status_code==422
    with next(app.dependency_overrides[get_session]())as session:
        insert(session,1,datetime(2026,12,8,12,tzinfo=timezone.utc),2,3600,100,0,previous=None,slug='darashia-minotaurs');session.commit()
    result=online.get(path,params={'since':'2026-12-08T00:00:00Z','until':'2026-12-09T00:00:00Z'},headers=headers()).json()
    assert result['total']==1 and result['items'][0]['summary']['significant_kills_known']is False
    empty=online.get(path,params={'since':'2026-12-10T00:00:00Z','spot_slug':'darashia-minotaurs'},headers=headers()).json()
    assert empty['total']==0 and empty['comparison']['sessions']==0
