import copy
import fcntl
import json
import sys
from pathlib import Path
import pytest
from app.services.market_capture_targets import capture_items,resolve_item
from app.services.market_capture import parse_capture
from app.services.delivery_tasks import DELIVERY_TASKS
from app.services.item_relevance import _IMBUEMENT_GROUPS
from test_market_capture import FIXTURES
from test_market_capture_api import body
from test_online import online,headers
from test_system_market import credential

HERE=Path(__file__).resolve().parents[2]/'scripts/market_capture'
sys.path.insert(0,str(HERE))
import material_workflow as workflow
import delivery_runner
from sender import Sender
from test_market_sender import connection,put,info


def test_closed_catalog_covers_materials_and_normalizes_without_guessing():
    names=set(DELIVERY_TASKS)|{n for group in _IMBUEMENT_GROUPS.values()for n in group}
    assert len(names)==574
    assert all(resolve_item(name)==name for name in names)
    assert resolve_item('  rope   belt ' )=='Rope Belt'
    assert resolve_item('Tibia Coins')=='Tibia Coin'
    assert resolve_item('Rope BeIt')is None
    assert len(set(capture_items().values()))==583


@pytest.mark.parametrize('name',['Wyrm Scale','Rope Belt','Afflicted Strider Head'])
def test_material_selection_uses_item_list_and_first_price_cells(name):
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    for line in ocr['lines']:
        if line['text']=='Tibia Coins':line['text']=name
    result=parse_capture(ocr)
    assert result['name']==name and result['status']=='read'
    assert (result['buy_offer'],result['sell_offer'])==(47290,49300)
    ocr['lines']=[line for line in ocr['lines']if line['text']!=name]
    ocr['lines'].append({'text':name,'confidence':1,'box':{'x':.19,'y':.66,'width':.05,'height':.01}})
    assert parse_capture(ocr)['name']is None


def test_material_capture_api_and_coarse_system_clock(online,monkeypatch):
    key=credential(online,monkeypatch)
    auth={'Authorization':'Bearer '+key['token']}
    metadata=online.get('/market/collector',headers=auth).json()
    assert metadata['capture_catalog_version']==3
    data=body();data['preview']['captures']=data['preview']['captures'][:1]
    data['preview']['captures'][0]['name']='rope belt'
    response=online.post('/market/captures',headers=auth,json=data)
    assert response.status_code==200,response.text
    rows=online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['items']
    assert rows[0]['display_name']=='Rope Belt' and rows[0]['timestamp_precision']=='10_minutes'
    data['preview']['captures'][0]['name']='Unknown Material'
    assert online.post('/market/captures',headers=auth,json=data).status_code==422


@pytest.mark.parametrize('version',[1,2])
def test_sender_negotiates_material_catalog_without_discarding_pending(version):
    db=connection();row=body()['preview']['captures'][0];row['name']='Rope Belt';put(db,row)
    posts=[]
    def transport(api,path,token,data=None):
        if data is None:return {**info(),'capture_catalog_version':version}
        posts.append(data);return {'items':[{'status':'imported'}]}
    sender=Sender('https://example.test','test-token','Deslumbra','America/Sao_Paulo',transport)
    sender.process(db)
    assert len(posts)==(version==2)
    assert sender.summary(db)['pending']==(version==1)
    assert sender.disabled==(version==1)


def test_balanced_round_resumes_pending_and_next_round_rotates(tmp_path):
    db=workflow.queue.connect(tmp_path/'q.db')
    with db:rid=workflow.open_round(db,'deslumbra','all',10)
    rows=workflow.pending(db,rid,10)
    catalog={r['key']:r for r in workflow.queue.targets()}
    assert len({r['item_key']for r in rows})==10
    assert all(('imbuement'if index%2==0 else'weekly_task')in catalog[row['item_key']]['tags']for index,row in enumerate(rows))
    with db:workflow.record_report(db,'deslumbra',rid,{'items':[{'name':r['name'],'status':'captured','elapsed_seconds':8}for r in rows[:3]]})
    assert workflow.open_round(db,'deslumbra','all',10)==rid
    assert len(workflow.pending(db,rid,10))==7
    with db:other_id=workflow.open_round(db,'deslumbra','imbuement',10)
    assert other_id!=rid
    with db:assert workflow.open_round(db,'deslumbra','all',10)==rid
    with db:workflow.record_report(db,'deslumbra',rid,{'items':[{'name':r['name'],'status':'captured','elapsed_seconds':8}for r in rows]})
    with db:next_id=workflow.open_round(db,'deslumbra','all',10)
    assert next_id!=rid
    assert not {r['item_key']for r in rows}&{r['item_key']for r in workflow.pending(db,next_id,10)}


def test_reader_sharing_requires_updated_parser_and_delivery_settings(tmp_path):
    output=tmp_path/'reader';output.mkdir();lock=(output/'watch.lock').open('a')
    assert not delivery_runner.active_reader('https://example.test','Deslumbra',output)
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    try:
        with pytest.raises(ValueError,match='Reinicie'):delivery_runner.active_reader('https://example.test','Deslumbra',output)
        runtime={'discard_commands_version':delivery_runner.DISCARD_COMMANDS_VERSION,'parser_version':delivery_runner.PARSER_VERSION,'automatic_upload':True,'api':'https://example.test','world':'Deslumbra'}
        (output/'reader-runtime.json').write_text(json.dumps(runtime))
        assert delivery_runner.active_reader('https://example.test','Deslumbra',output)
        with pytest.raises(ValueError):delivery_runner.active_reader('https://example.test','Antica',output)
    finally:lock.close()


def test_plan_does_not_start_round_or_control_client(tmp_path,monkeypatch,capsys):
    path=tmp_path/'q.db'
    monkeypatch.setattr(sys,'argv',['material_workflow.py','--db',str(path),'--plan','--limit','10'])
    monkeypatch.setattr(workflow.subprocess,'run',lambda *a,**k:pytest.fail('Must not control client'))
    assert workflow.main()==0
    assert len(json.loads(capsys.readouterr().out)['items'])==10
    db=workflow.queue.connect(path)
    assert db.execute('SELECT count(*) FROM rounds').fetchone()[0]==0


def test_partial_round_records_captures_delivers_and_resumes_without_repeating(tmp_path,monkeypatch):
    import subprocess
    monkeypatch.setattr(workflow,'ensure_space',lambda *a,**k:None)
    config=tmp_path/'config.json';config.write_text(json.dumps({'api':'https://example.test','world':'Deslumbra','automatic_upload':True}))
    monkeypatch.setattr(workflow,'CONFIG',config);monkeypatch.setattr(workflow,'ROUNDS',tmp_path/'reports')
    monkeypatch.setattr(workflow,'load_token',lambda api:'test-only-token')
    monkeypatch.setattr(workflow,'request_json',lambda *a:{**info(),'capture_catalog_version':3})
    monkeypatch.setattr(workflow,'active_reader',lambda *a:False)
    delivered=[];monkeypatch.setattr(workflow,'deliver',lambda *a:delivered.append(a)or 0)
    queried=[]
    def run(args):
        targets=json.loads(Path(args[args.index('--items')+1]).read_text())['items'];queried.append(targets)
        report=Path(args[args.index('--report')+1])
        report.write_text(json.dumps({'items':[{'name':targets[0],'status':'captured','elapsed_seconds':8}]}))
        return subprocess.CompletedProcess(args,2)
    monkeypatch.setattr(workflow.subprocess,'run',run)
    monkeypatch.setattr(sys,'argv',['material_workflow.py','--db',str(tmp_path/'q.db'),'--group','all','--limit','3'])
    assert workflow.main()==2
    assert workflow.main()==2
    assert len(delivered)==2
    assert len(queried[0])==3 and queried[1]==queried[0][1:]


def test_lower_result_never_supplies_selected_material_name():
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    first=next(row for row in ocr['lines']if row['text']=='Tibia Coins')
    first['text']='unreadable selected name'
    ocr['lines'].append({**first,'text':'Rope Belt','box':{**first['box'],'y':first['box']['y']+.025}})
    result=parse_capture(ocr)
    assert result['name']is None and result['status']=='needs_review'


def test_mixed_round_records_review_then_success_and_has_no_leftover_pending(tmp_path):
    import importlib.util
    root=Path(__file__).resolve().parents[2]/'scripts/market_capture'
    spec=importlib.util.spec_from_file_location('continue_material_workflow',root/'material_workflow.py')
    workflow=importlib.util.module_from_spec(spec);spec.loader.exec_module(workflow)
    db=workflow.queue.connect(tmp_path/'queue.db')
    with db:rid=workflow.open_round(db,'deslumbra','imbuement',3)
    items=workflow.pending(db,rid,3)
    report={'status':'partial','items':[{'name':r['name'],'status':'needs_review'if i==1 else'captured','elapsed_seconds':2}for i,r in enumerate(items)]}
    with db:workflow.record_report(db,'deslumbra',rid,report)
    states=[r[0]for r in db.execute('SELECT status FROM attempts WHERE round_id=? ORDER BY position',(rid,))]
    assert states==['success','review','success']
    assert not workflow.pending(db,rid,3)
    assert db.execute('SELECT ended FROM rounds WHERE id=?',(rid,)).fetchone()[0]is not None
    db.close()


def test_six_requested_scrolls_are_collectable_in_their_own_group(tmp_path):
    from app.services.market_capture_targets import SCROLLS
    assert set(SCROLLS)=={f'{tier} {name} Scroll'for tier in ('Basic','Powerful')for name in ('Void','Vampirism','Strike')}
    assert all(resolve_item(n)==n for n in SCROLLS)
    rows=workflow.queue.targets();scrolls=[r for r in rows if'scrolls'in r['tags']]
    assert len(scrolls)==6 and all('imbuement'in r['tags']for r in scrolls)
    db=workflow.queue.connect(tmp_path/'scrolls.db')
    with db:rid=workflow.open_round(db,'deslumbra','scrolls',6)
    assert {r['name']for r in workflow.pending(db,rid,6)}==set(SCROLLS)
    assert workflow.queue.overview(db,'deslumbra')['overlap']==1
    db.close()


@pytest.mark.parametrize('version',[2,3])
def test_scroll_upload_waits_for_catalog_three(online,monkeypatch,version):
    db=connection();row=body()['preview']['captures'][0];row['name']='Basic Void Scroll';put(db,row)
    posts=[]
    def transport(api,path,token,data=None):
        if data is None:return {**info(),'capture_catalog_version':version}
        posts.append(data);return {'items':[{'status':'imported'}]}
    sender=Sender('https://example.test','test-token','Deslumbra','America/Sao_Paulo',transport)
    sender.process(db)
    assert len(posts)==int(version==3)and sender.disabled==(version==2)
