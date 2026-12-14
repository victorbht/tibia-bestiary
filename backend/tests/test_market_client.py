"""No game input: use an injected client and OCR evidence fixtures."""
import importlib.util
import json
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('market_client',ROOT/'scripts/market_capture/client.py')
client=importlib.util.module_from_spec(spec);spec.loader.exec_module(client)
FIXTURES=json.loads((Path(__file__).parent/'fixtures/market_capture_anchors.json').read_text())


def config():
    image=FIXTURES[0]['ocr'];row=next(r for r in image['lines']if r['text']=='Tibia Coins')['box']
    return {'version':1,'bundle':'test.tibia','bounds':[0,0,1920,1080],'search':[380,950],
            'result':[380,(row['y']+row['height']/2)*1080]}


class FakeClient:
    def __init__(self,lost_at=None,wrong_item=False):self.actions=[];self.checks=0;self.lost_at=lost_at;self.wrong_item=wrong_item;self.name='Tibia Coin'
    def state(self):
        self.checks+=1
        return {'pid':1 if self.checks!=self.lost_at else 2,'bundle':'test.tibia','x':0,'y':0,'width':1920,'height':1080}
    def action(self,command,pid,point,name=None,expected_bounds=None):
        self.actions.append((command,name))
        if name:self.name=name
    def snapshot(self,path,box):path.write_bytes(b'synthetic image')
    def read(self,path):return next(row['ocr']for row in FIXTURES if row['expected']['name']==('Tibia Coin'if self.wrong_item else self.name))


def run(fake,tmp_path,**kwargs):return client.run(fake,config(),['Tibia Coin','Gold Token'],tmp_path,'Deslumbra','America/Sao_Paulo',sleep=lambda _:None,**kwargs)


def test_plan_limits_validates_and_deduplicates_without_executing(tmp_path):
    path=tmp_path/'targets.json';path.write_text(json.dumps({'items':[{'name':'Gold Token'},{'name':'gold token'},{'name':'Silver Token'}]}))
    assert client.targets(path,1)==['Gold Token']
    path.write_text(json.dumps(['Gold Token\nother command']))
    with pytest.raises(ValueError):client.targets(path,3)
    with pytest.raises(ValueError):client.targets(None,101)


def test_exact_window_and_calibration_regions():
    cfg=config();client.validate_config(cfg);client.verify_regions(FIXTURES[0]['ocr'],cfg)
    current=FakeClient().state();client.check_state(cfg,current,1)
    with pytest.raises(ValueError):client.check_state(cfg,{**current,'x':1},1)
    with pytest.raises(ValueError):client.check_state(cfg,{**current,'bundle':'other.app'},1)
    with pytest.raises(ValueError):client.verify_regions(FIXTURES[0]['ocr'],{**cfg,'search':[1200,500]})
    with pytest.raises(ValueError):client.validate_config({**cfg,'result':[float('nan'),300]})


def test_item_must_be_the_clicked_list_row_not_search_or_another_result():
    cfg=config();image=FIXTURES[0]['ocr'];client.verify_item(image,'Tibia Coin',cfg)
    with pytest.raises(ValueError):client.verify_item(image,'Gold Token',cfg)
    moved=json.loads(json.dumps(image))
    for row in moved['lines']:
        if row['text']=='Tibia Coins':row['box']['y']+=.04
    with pytest.raises(ValueError):client.verify_item(moved,'Tibia Coin',cfg)
    # Search text under the Items list is not selected-item evidence.
    for row in moved['lines']:
        if row['text']=='Tibia Coins':row['box']['y']=.9
    with pytest.raises(ValueError):client.verify_item(moved,'Tibia Coin',cfg)


def test_run_saves_complete_files_and_timestamped_audit_without_publishing(tmp_path):
    fake=FakeClient();report=run(fake,tmp_path)
    assert report['status']=='completed' and report['publishes_prices']is False
    assert len(list(tmp_path.glob('*.png')))==2
    assert all(r['status']=='captured' and len(r['source_sha256'])==64 for r in report['items'])
    assert [a[0]for a in fake.actions]==['search','click','search','click']
    assert json.loads((tmp_path/'client-run.json').read_text())==report


def test_focus_loss_stops_before_selection_or_capture(tmp_path):
    fake=FakeClient(lost_at=4);report=run(fake,tmp_path)
    assert report['status']=='stopped' and fake.actions==[('search','Tibia Coin')]
    assert not list(tmp_path.glob('*.png'))
    assert report['items'][0]['status']=='needs_review'


def test_wrong_selection_is_reviewed_without_publishing_its_file(tmp_path):
    fake=FakeClient(wrong_item=True);report=run(fake,tmp_path)
    assert report['status']=='partial'
    assert len(list(tmp_path.glob('*.png')))==1
    assert fake.actions[-1]==('search','Gold Token')
    assert report['items'][-1]['name']=='Gold Token' and report['items'][-1]['status']=='needs_review'


def test_stop_marker_and_duration_limit_prevent_input(tmp_path):
    (tmp_path/'STOP').touch();fake=FakeClient();assert run(fake,tmp_path)['status']=='stopped';assert not fake.actions
    (tmp_path/'STOP').unlink();clock=iter([0,2,2]);fake=FakeClient()
    report=run(fake,tmp_path,monotonic=lambda:next(clock),max_seconds=1)
    assert report['status']=='stopped' and not fake.actions


def test_world_context_cannot_change_silently(tmp_path):
    (tmp_path/'.market-client-context.json').write_text(json.dumps({'world':'antica','timezone':'America/Sao_Paulo'}))
    fake=FakeClient();report=run(fake,tmp_path)
    assert report['status']=='stopped' and not fake.actions and not list(tmp_path.glob('*.png'))


@pytest.mark.parametrize('minimum,maximum',[(5,3),(-1,2),(0,61),(float('nan'),3),(1,float('inf'))])
def test_interval_validation_rejects_invalid_ranges(minimum,maximum):
    with pytest.raises(ValueError):client.validate_intervals(minimum,maximum)


def test_random_interval_is_between_items_only_and_recorded(tmp_path):
    draws=[];waits=[]
    def choose(lo,hi):draws.append((lo,hi));return 1.5
    report=client.run(FakeClient(),config(),['Tibia Coin','Gold Token'],tmp_path,'Deslumbra','America/Sao_Paulo',sleep=waits.append,interval_min=1,interval_max=2,choose=choose)
    assert report['status']=='completed' and draws==[(1,2)]
    assert report['intervals']==[{'before_item':'Gold Token','seconds':1.5,'completed':True}]
    assert sum(waits)==9.5  # Four 2-second settling waits plus one interval.


def test_focus_loss_during_interval_stops_before_next_search(tmp_path):
    fake=FakeClient(lost_at=8)
    report=run(fake,tmp_path,interval_min=1,interval_max=2,choose=lambda *_:1)
    assert report['status']=='stopped' and fake.actions==[('search','Tibia Coin'),('click',None)]
    assert len(report['items'])==1 and report['intervals'][0]['completed']is False


def test_duration_limit_remains_active_during_interval(tmp_path):
    elapsed=[0]
    def sleep(seconds):elapsed[0]+=seconds
    report=client.run(FakeClient(),config(),['Tibia Coin','Gold Token'],tmp_path,'Deslumbra','America/Sao_Paulo',sleep=sleep,monotonic=lambda:elapsed[0],max_seconds=5,interval_min=4,interval_max=4)
    assert report['status']=='stopped' and elapsed[0]==5
    assert len(report['items'])==1 and report['items'][0]['status']=='captured'
    assert report['intervals'][0]['completed']is False


def test_duplicate_heading_readings_merge_but_distinct_panels_remain_ambiguous():
    image=json.loads(json.dumps(FIXTURES[0]['ocr']))
    label=next(r for r in image['lines']if client.canonical(r['text'])=='selloffers')
    image['lines'].append({**label,'confidence':.99,'box':{**label['box'],'y':label['box']['y']+.001}})
    assert len(client.market_headers(image))==3
    image['lines'].append({**label,'box':{**label['box'],'y':label['box']['y']+.2}})
    with pytest.raises(ValueError,match='mais de uma posição'):client.market_headers(image)


def test_missing_header_error_names_the_heading():
    image=json.loads(json.dumps(FIXTURES[0]['ocr']))
    image['lines']=[r for r in image['lines']if client.canonical(r['text'])!='createoffer']
    with pytest.raises(ValueError,match='Create Offer'):client.market_headers(image)


def test_calibration_failure_preserves_local_capture_and_ocr_without_input(tmp_path):
    class Unreadable(FakeClient):
        def read(self,path):return {'width':1920,'height':1080,'lines':[]}
    fake=Unreadable();output=tmp_path/'diagnostics'
    with pytest.raises(ValueError,match='Diagnóstico salvo neste Mac'):
        client.validate_calibration(fake,config(),output)
    assert not fake.actions
    assert (output/'capture.png').read_bytes()==b'synthetic image'
    assert json.loads((output/'report.json').read_text())['error']
    assert (output/'ocr.json').stat().st_mode&0o777==0o600


def test_successful_calibration_leaves_no_diagnostic_image(tmp_path):
    fake=FakeClient();folder=tmp_path/'diagnostics'
    client.validate_calibration(fake,config(),folder)
    assert not folder.exists() and not fake.actions


def test_partial_typed_name_is_reviewed_without_click_and_next_item_is_collected(tmp_path):
    class PartialSearch(FakeClient):
        def read(self,path):
            image=json.loads(json.dumps(super().read(path)))
            if self.actions:
                for row in image['lines']:
                    if row['text']=='Tibia Coins':row['text']='Ti'
            return image
    fake=PartialSearch();output=tmp_path/'captures';diagnostics=tmp_path/'diagnostics'
    report=run(fake,output,diagnostics=diagnostics)
    assert report['status']=='partial' and fake.actions==[('search','Tibia Coin'),('search','Gold Token'),('click',None)]
    assert len(list(output.glob('*.png')))==1
    row=report['items'][0]
    assert row['failed_stage']=='search_result' and row['status']=='needs_review'
    diagnostic=Path(row['diagnostic_report']);assert diagnostic.is_file()
    assert (diagnostic.parent/'capture.png').is_file()
    assert any(r['text']=='Ti'for r in json.loads((diagnostic.parent/'ocr.json').read_text())['lines'])
    assert diagnostic.stat().st_mode&0o777==0o600


def test_calibration_prompts_are_explicit_stdout_before_each_empty_input(monkeypatch,capsys):
    prompts=[];waits=[]
    class CalibrationClient:
        def state(self):
            return {**FakeClient().state(),'mouseX':380,'mouseY':500}
    def enter(*args):
        assert args==(), 'input prompts can disappear into captured stderr on a real Terminal'
        text=capsys.readouterr().out
        step=len(prompts)+1
        assert f'ETAPA {step}/2' in text and 'Pressione Enter' in text
        if step==2:assert 'Volte ao Terminal' in text
        prompts.append(text)
    monkeypatch.setattr('builtins.input',enter)
    monkeypatch.setattr(client.time,'sleep',lambda seconds:waits.append(seconds))
    state,points=client.calibration_points(CalibrationClient())
    text=capsys.readouterr().out
    assert len(prompts)==2 and waits==[5,5]
    assert 'campo Search' in prompts[0] and 'primeira linha de itens' in prompts[1]
    assert 'Ponto 2/2 registrado' in text and 'Validando' in text
    assert points==[[380,500],[380,500]]


@pytest.mark.parametrize('failure_stage',['search_result','selected_item'])
def test_middle_item_recognition_error_does_not_stop_following_item(tmp_path,failure_stage):
    class MiddleError(FakeClient):
        def read(self,path):
            image=super().read(path)
            if self.name=='Gold Token'and (failure_stage=='search_result'or self.actions[-1][0]=='click'):
                image=json.loads(json.dumps(image))
                image['lines']=[r for r in image['lines']if r['text'].casefold()!='gold token']
            return image
    fake=MiddleError()
    report=client.run(fake,config(),['Tibia Coin','Gold Token','Silver Token'],tmp_path,'Deslumbra','America/Sao_Paulo',sleep=lambda _:None,diagnostics=tmp_path/'diagnostics')
    assert report['status']=='partial'
    assert [r['status']for r in report['items']]==['captured','needs_review','captured']
    assert report['items'][1]['failed_stage']==failure_stage
    assert fake.actions[-2:]==[('search','Silver Token'),('click',None)]
    assert len(list(tmp_path.glob('*.png')))==2
    assert Path(report['items'][1]['diagnostic_report']).is_file()


def test_focus_loss_when_skipping_failed_item_still_stops_all_input(tmp_path,monkeypatch):
    fake=FakeClient(wrong_item=True)
    original=client.locate_item;lost=[False]
    def locate(ocr,name,cfg):
        try:return original(ocr,name,cfg)
        except client.ItemRecognitionError:lost[0]=True;raise
    base_state=fake.state
    fake.state=lambda:{**base_state(),'pid':99}if lost[0]else base_state()
    monkeypatch.setattr(client,'locate_item',locate)
    report=client.run(fake,config(),['Tibia Coin','Gold Token','Silver Token'],tmp_path,'Deslumbra','America/Sao_Paulo',sleep=lambda _:None)
    assert report['status']=='stopped'
    assert ('search','Silver Token')not in fake.actions


def test_invalid_market_still_stops_instead_of_blindly_skipping(tmp_path):
    class MissingMarket(FakeClient):
        def read(self,path):return {'width':1920,'height':1080,'lines':[]}
    fake=MissingMarket()
    report=run(fake,tmp_path)
    assert report['status']=='stopped'and not fake.actions
    assert len(report['items'])==1
