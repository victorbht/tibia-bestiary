import copy,json
from datetime import datetime,timezone,timedelta
from sqlmodel import select
from app.models import CollectorRun
from app.main import app
from app.database import get_session
from test_online import online,headers
from test_system_market import credential
from test_market_capture_api import body


def run_body():return {'run_key':'run_test_12345','world':'Deslumbra','group':'imbuement','status':'running','sequence':1,'items':[{'name':'Rope Belt','state':'pending','issue':None}]}


def test_reports_are_collector_only_scoped_versioned_and_coarse(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=run_body()
    assert online.post('/market/collector/runs',headers=headers(),json=data).status_code==401
    bad=dict(data,world='Antica')
    assert online.post('/market/collector/runs',headers=auth,json=bad).status_code==403
    assert online.post('/market/collector/runs',headers=auth,json=data).status_code==200
    assert online.post('/market/collector/runs',headers=auth,json=data).json()['duplicate']
    changed=copy.deepcopy(data);changed['items'][0]['state']='sent'
    assert online.post('/market/collector/runs',headers=auth,json=changed).status_code==409
    changed.update(sequence=2,status='completed')
    assert online.post('/market/collector/runs',headers=auth,json=changed).status_code==200
    assert online.post('/market/collector/runs',headers=auth,json=data).json()['stale']
    changed.update(sequence=3,status='running')
    assert online.post('/market/collector/runs',headers=auth,json=changed).json()['stale']
    with next(app.dependency_overrides[get_session]())as session:
        row=session.exec(select(CollectorRun)).one()
        assert row.started_at.minute%10==row.updated_at.minute%10==0
        assert row.started_at.second==row.updated_at.second==0
        assert row.status=='completed'and row.sequence==2


def test_report_rejects_raw_errors_unknown_items_wrong_groups_and_false_completion(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    for change in ({'error':'/Users/private/file.log'},{'started_at':'2026-12-14T12:03:42Z'},{'sequence':True},{'status':'completed'}):
        assert online.post('/market/collector/runs',headers=auth,json={**run_body(),**change}).status_code==422
    for item in ({'name':'Unknown Material','state':'pending'},{'name':'Rope Belt','state':'failed','issue':'stacktrace'},{'name':'Tibia Coin','state':'pending'}):
        assert online.post('/market/collector/runs',headers=auth,json={**run_body(),'items':[item]}).status_code==422


def test_admin_monitor_reports_real_coverage_without_raw_identifiers(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    data=body();assert online.post('/market/captures',headers=auth,json=data).status_code==200
    report=run_body();report['items'][0].update(state='needs_review',issue='reading');report['status']='partial'
    assert online.post('/market/collector/runs',headers=auth,json=report).status_code==200
    path='/admin/market/collector-monitor'
    assert online.get(path,headers=headers('bob')).status_code==403
    assert online.get(path,headers=auth).status_code==401
    result=online.get(path,headers=headers());assert result.status_code==200,result.text
    view=result.json();coverage={r['group']:r for r in view['coverage']}
    assert coverage['all']['total']==577 and coverage['all']['fresh']==3
    assert coverage['anchors']['fresh']==3 and coverage['anchors']['missing']==0
    assert coverage['imbuement']['missing']==72
    assert view['runs'][0]['items'][0]['issue_label']=='Leitura precisa de revisão'
    text=json.dumps(view)
    assert all(name not in text for name in ('run_test_12345','collector_id','source_sha256','token_hash','local_order'))
    filtered=online.get(path+'?group=imbuement&state=missing&q=Rope',headers=headers()).json()
    assert filtered['items'][0]['name']=='Rope Belt'and filtered['total']==1
    assert online.get(path+'?world=Antica',headers=headers()).json()['runs']==[]


def test_coverage_separates_old_missing_and_does_not_count_withdrawn(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=body()
    old=datetime.now(timezone.utc)-timedelta(days=2)
    for row in data['preview']['captures']:row['observed_at']=old.isoformat()
    uploaded=online.post('/market/captures',headers=auth,json=data).json()
    oid=uploaded['items'][0]['observation_id']
    online.delete(f'/admin/market/system-quotes/{-oid}',headers=headers())
    view=online.get('/admin/market/collector-monitor?group=anchors&state=stale',headers=headers()).json()
    assert view['total']==2
    coverage=next(r for r in view['coverage']if r['group']=='anchors')
    assert coverage['stale']==2 and coverage['missing']==1 and coverage['fresh']==0


def test_monitor_routes_are_registered_before_static_frontend():
    from starlette.routing import Mount
    paths=[getattr(route,'path','')for route in app.routes]
    mounts=[index for index,route in enumerate(app.routes)if isinstance(route,Mount)and route.path=='']
    if mounts:assert paths.index('/market/collector/runs')<mounts[0]


def test_admin_discard_is_scoped_idempotent_and_acknowledged_by_own_collector(online,monkeypatch):
    from app.models import CollectorDiscard
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    report=run_body();report['status']='partial';report['items'][0].update(state='needs_review',issue='reading')
    assert online.post('/market/collector/runs',headers=auth,json=report).status_code==200
    view=online.get('/admin/market/collector-monitor',headers=headers()).json()
    rid=view['runs'][0]['id'];path=f'/admin/market/collector-monitor/runs/{rid}/discard'
    assert view['runs'][0]['items'][0]['can_discard']
    assert online.post(path,headers=headers('bob'),json={'names':['Rope Belt']}).status_code==403
    assert online.post(path,headers=auth,json={'names':['Rope Belt']}).status_code==401
    for _ in range(2):assert online.post(path,headers=headers(),json={'names':['Rope Belt']}).status_code==200
    updated=online.get('/admin/market/collector-monitor',headers=headers()).json()['runs'][0]
    assert updated['items'][0]['discard_status']=='requested'and not updated['items'][0]['can_discard']
    assert updated['counts']['needs_review']==1  # Request is not confirmation of deletion.
    command=online.get('/market/collector/discards?world=Deslumbra',headers=auth).json()['commands'][0]
    assert set(command)=={'id','run_key','name'}
    assert online.get('/market/collector/discards?world=Antica',headers=auth).status_code==403
    other=online.post('/admin/market/collectors',headers=headers(),json={'name':'Other machine','worlds':['Deslumbra']}).json()
    wrong={'Authorization':'Bearer '+other['token']}
    assert online.get('/market/collector/discards?world=Deslumbra',headers=wrong).json()['commands']==[]
    ack={'world':'Deslumbra','id':command['id'],'status':'applied'}
    assert online.post('/market/collector/discards',headers=wrong,json=ack).status_code==404
    assert online.post('/market/collector/discards',headers=auth,json={**ack,'path':'/private'}).status_code==422
    assert online.post('/market/collector/discards',headers=auth,json=ack).json()['saved']
    assert online.post('/market/collector/discards',headers=auth,json=ack).json()['duplicate']
    assert online.post('/market/collector/discards',headers=auth,json={**ack,'status':'already_sent'}).status_code==409
    # Late reports cannot resurrect an administrator's completed discard.
    report['sequence']=2
    assert online.post('/market/collector/runs',headers=auth,json=report).status_code==200
    view=online.get('/admin/market/collector-monitor',headers=headers()).json()
    assert view['runs'][0]['counts']['discarded']==1 and view['runs'][0]['status']=='resolved'
    assert view['runs'][0]['items'][0]['state']=='discarded'
    assert online.get('/market/collector/discards?world=Deslumbra',headers=auth).json()['commands']==[]
    with next(app.dependency_overrides[get_session]())as session:
        action=session.exec(select(CollectorDiscard)).one()
        assert action.created_at.minute%10==action.updated_at.minute%10==0
        assert action.created_at.second==action.updated_at.second==0


def test_discard_rejects_confirmed_uncollected_unknown_and_mixed_selection(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    data=run_body();data['items']=[{'name':'Rope Belt','state':'sent'},{'name':'Wyrm Scale','state':'needs_review'},{'name':'Battle Stone','state':'pending'}]
    online.post('/market/collector/runs',headers=auth,json=data)
    rid=online.get('/admin/market/collector-monitor',headers=headers()).json()['runs'][0]['id'];path=f'/admin/market/collector-monitor/runs/{rid}/discard'
    for names,code in [(['Rope Belt'],409),(['Battle Stone'],409),(['Unknown'],422),(['Wyrm Scale','Wyrm Scale'],422),(['Wyrm Scale','Rope Belt'],409),([],422)]:
        assert online.post(path,headers=headers(),json={'names':names}).status_code==code
    assert online.get('/market/collector/discards?world=Deslumbra',headers=auth).json()['commands']==[]
    assert online.post(path,headers=headers(),json={'names':['Wyrm Scale']}).status_code==200
    command=online.get('/market/collector/discards?world=Deslumbra',headers=auth).json()['commands'][0]
    assert online.post('/market/collector/discards',headers=auth,json={'world':'Deslumbra','id':command['id'],'status':'already_sent'}).status_code==200
    view=online.get('/admin/market/collector-monitor',headers=headers()).json()['runs'][0]
    assert view['items'][1]['state']=='sent'and view['counts']['sent']==2


def test_monitor_counts_empty_offers_separately_from_errors_and_sent_quotes(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    data=run_body();data.update(status='completed',items=[{'name':'Damselfly Wing','state':'no_offers','issue':None}])
    response=online.post('/market/collector/runs',headers=auth,json=data);assert response.status_code==200,response.text
    run=online.get('/admin/market/collector-monitor',headers=headers()).json()['runs'][0]
    assert run['counts']['no_offers']==1 and run['counts']['sent']==run['counts']['needs_review']==0
    assert run['items'][0]['state']=='no_offers'and run['items'][0]['issue_label']is None
