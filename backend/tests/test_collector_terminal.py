import json,sys,sqlite3,hashlib
from pathlib import Path
import pytest

HERE=Path(__file__).resolve().parents[2]/'scripts/market_capture';sys.path.insert(0,str(HERE))
import terminal_ui as ui
import run_reports as reports
import launcher
from sender import APIError


@pytest.fixture
def isolated(tmp_path,monkeypatch):
    folder=tmp_path/'reports';monkeypatch.setattr(reports,'REPORTS',folder);monkeypatch.setattr(ui,'REPORTS',folder)
    monkeypatch.setattr(ui,'LAST',None);return folder


def test_progress_counts_only_current_items_and_matches_receipts(isolated):
    job=reports.new_job('Deslumbra','imbuement')
    ui.apply_event(job,{'event':'start','items':['Rope Belt','Wyrm Scale']})
    ui.apply_event(job,{'event':'captured','name':'Rope Belt','hash':'correct'})
    ui.apply_event(job,{'event':'delivery','name':'Rope Belt','hash':'old','state':'sent'})
    assert job['items'][0]['state']=='captured'
    ui.apply_event(job,{'event':'delivery','name':'Rope Belt','hash':'correct','state':'sent'})
    ui.apply_event(job,{'event':'item_failed','name':'Wyrm Scale','issue':'selection'})
    assert [r['state']for r in job['items']]==['sent','failed']


def test_report_payload_cannot_send_exact_clocks_logs_or_machine_data(isolated):
    job=reports.new_job('Deslumbra','all');job.update(log_file='/private/log',capture_hash='secret',error='raw traceback')
    job['items']=[{'name':'Rope Belt','state':'failed','issue':'reading','capture_hash':'hash','path':'/private/image.png'}]
    value=reports.payload(job)
    assert set(value)=={'run_key','world','group','status','sequence','items'}
    assert set(value['items'][0])=={'name','state','issue'}
    assert 'private'not in json.dumps(value)and 'local_order'not in value


def test_terminal_hides_raw_errors_but_details_are_available(isolated,capsys):
    command=[sys.executable,'-c',"import json;print('@tracker '+json.dumps({'event':'start','items':['Rope Belt']}));print('RAW_EXCEPTION_SECRET');print('@tracker '+json.dumps({'event':'item_failed','name':'Rope Belt','issue':'selection'}))"]
    assert ui.run_screen(command,'Deslumbra','imbuement','https://example.test',record=False)==0
    visible=capsys.readouterr().out
    assert 'RAW_EXCEPTION_SECRET'not in visible and 'Para revisar' in visible
    ui.show_details();assert 'RAW_EXCEPTION_SECRET'in capsys.readouterr().out
    assert ui.LAST['status']=='partial'


def test_failed_sync_preserves_report_and_can_retry_without_new_collection(isolated,monkeypatch):
    job=reports.new_job('Deslumbra','imbuement');job['items']=[{'name':'Rope Belt','state':'sent','issue':None}];job['status']='completed';reports.save_job(job)
    monkeypatch.setattr(reports,'load_token',lambda *a:'test-only')
    monkeypatch.setattr(reports,'request_json',lambda *a:(_ for _ in ()).throw(APIError(503)))
    assert reports.flush_reports('https://example.test','Deslumbra')==0
    assert not (isolated/(job['run_key']+'.ack')).exists()
    posts=[];monkeypatch.setattr(reports,'request_json',lambda *a:posts.append(a[-1])or{'saved':True})
    assert reports.flush_reports('https://example.test','Deslumbra')==1
    assert reports.flush_reports('https://example.test','Deslumbra')==0
    assert len(posts)==1


def test_retry_uses_only_failed_items_from_selected_world(isolated,monkeypatch,tmp_path):
    monkeypatch.setattr(launcher,'REPORTS',isolated)
    for world in ('Antica','Deslumbra'):
        job=reports.new_job(world,'imbuement');job['items']=[{'name':'Rope Belt','state':'sent'},{'name':'Wyrm Scale','state':'failed'}];job['status']='partial';reports.save_job(job)
    config=tmp_path/'config.json';config.write_text(json.dumps({'world':'Deslumbra','api':'https://example.test'}))
    monkeypatch.setattr(launcher,'CONFIG',config);monkeypatch.setattr(launcher,'select_world',lambda *a:'Deslumbra')
    commands=[];monkeypatch.setattr(launcher,'run_screen',lambda cmd,*a,**k:commands.append(cmd)or 0)
    assert launcher.run_action('10')==0
    cmd=commands[0];assert cmd[cmd.index('--world')+1]=='Deslumbra'
    targets=json.loads(Path(cmd[cmd.index('--items')+1]).read_text())
    assert targets['items']==['Wyrm Scale']


def test_background_publisher_saves_ack_only_after_server_confirmation(isolated,monkeypatch):
    job=reports.new_job('Deslumbra','all');posts=[]
    monkeypatch.setattr(reports,'load_token',lambda *a:'test-only')
    monkeypatch.setattr(reports,'request_json',lambda *a:posts.append(a[-1])or{'saved':True})
    publisher=reports.Publisher('https://example.test','Deslumbra');publisher.update(job);publisher.close()
    assert posts and (isolated/(job['run_key']+'.ack')).read_text()=='1'


def test_standalone_terminal_does_not_import_local_queue_as_standard_library(isolated):
    import subprocess
    code=f"import sys;sys.path.insert(0,{str(HERE)!r});import terminal_ui as u,run_reports as r;from pathlib import Path;u.REPORTS=r.REPORTS=Path({str(isolated)!r});u.run_screen([sys.executable,'-c',\"print('PRIVATE_DIAGNOSTIC')\"],'Deslumbra','all','https://example.test',record=False)"
    result=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr
    assert 'RESUMO DA RODADA'in result.stdout and 'PRIVATE_DIAGNOSTIC'not in result.stdout


def test_cancel_terminates_owned_process_group(monkeypatch):
    signals=[]
    class Process:
        pid=12345
        def poll(self):return None
        def wait(self,timeout=None):return 130
    monkeypatch.setattr(ui.os,'killpg',lambda pid,sig:signals.append((pid,sig)))
    ui.stop_process(Process())
    assert signals==[(12345,ui.signal.SIGINT)]


def test_usage_instructions_and_start_notice_are_never_hidden(isolated,capsys):
    program="import json;print('@tracker '+json.dumps({'event':'countdown','seconds':5}));print('TECHNICAL_STACK_HIDDEN')"
    ui.run_screen([sys.executable,'-c',program],'Deslumbra','all','https://example.test',record=False)
    text=capsys.readouterr().out
    assert 'ORIENTAÇÕES DE USO'in text and 'Market'in text and 'Ctrl+C'in text
    assert 'INÍCIO EM 5 SEGUNDOS'in text and 'TECHNICAL_STACK_HIDDEN'not in text


def test_diagnostics_and_reader_sessions_are_not_uploaded_as_collection_rounds(isolated,monkeypatch):
    job=reports.new_job('Deslumbra','all',reportable=False)
    job['status']='partial';reports.save_job(job)
    monkeypatch.setattr(reports,'load_token',lambda *a:'test-only')
    monkeypatch.setattr(reports,'request_json',lambda *a:pytest.fail('Local diagnostics must not be published as collection rounds'))
    assert reports.flush_reports('https://example.test','Deslumbra')==0


def test_launcher_saves_preferences_only_to_its_explicit_config_path(tmp_path,monkeypatch):
    import world_context
    config=tmp_path/'selected-config.json';config.write_text(json.dumps({'api':'https://example.test','world':'Deslumbra'}))
    protected=tmp_path/'protected-config.json';protected.write_text('unchanged')
    monkeypatch.setattr(launcher,'CONFIG',config);monkeypatch.setattr(world_context,'CONFIG',protected)
    monkeypatch.setattr(launcher,'select_world',lambda *a:'Antica')
    monkeypatch.setattr(launcher,'run_screen',lambda *a,**k:0)
    assert launcher.run_action('9')==0
    assert json.loads(config.read_text())['world']=='Antica'
    assert protected.read_text()=='unchanged'


def test_details_keep_diagnostics_without_showing_internal_protocol(isolated,capsys):
    job=reports.new_job('Deslumbra','anchors');path=isolated/'details.log'
    path.write_text('@tracker {"event":"query"}\nReal diagnostic reason\n')
    ui.LAST={**job,'log_file':str(path)};ui.show_details()
    text=capsys.readouterr().out
    assert 'Real diagnostic reason'in text and '@tracker'not in text


def test_empty_offers_have_a_separate_terminal_status_not_review(isolated,capsys):
    job=reports.new_job('Deslumbra','imbuement');job['items']=[{'name':'Damselfly Wing','state':'captured','capture_hash':'empty'}]
    ui.apply_event(job,{'event':'read','name':'Damselfly Wing','hash':'empty','state':'no_offers'})
    assert job['items'][0]['state']=='no_offers'and job['items'][0]['issue']is None
    ui.summary(job);text=capsys.readouterr().out
    assert 'Sem ofertas visíveis'in text and 'Para revisar    0'in text


def test_recoverable_item_error_stays_in_review_while_next_query_advances(isolated):
    job=reports.new_job('Deslumbra','all')
    ui.apply_event(job,{'event':'start','items':['Blood Onyx','Rope Belt']})
    ui.apply_event(job,{'event':'item_failed','name':'Blood Onyx','issue':'selection','review':True})
    ui.apply_event(job,{'event':'captured','name':'Rope Belt','hash':'good'})
    ui.apply_event(job,{'event':'delivery','name':'Rope Belt','hash':'good','state':'sent'})
    assert [r['state']for r in job['items']]==['needs_review','sent']
