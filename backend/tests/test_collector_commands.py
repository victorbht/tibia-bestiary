import json,hashlib,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/market_capture'))
import collector_commands,run_reports,watch
from sender import Sender,APIError


@pytest.fixture
def setup(tmp_path,monkeypatch):
    folder=tmp_path/'images';folder.mkdir();output=tmp_path/'output'
    monkeypatch.setattr(run_reports,'REPORTS',tmp_path/'reports')
    job=run_reports.new_job('Deslumbra','imbuement');raw=b'captured market';digest=hashlib.sha256(raw).hexdigest()
    image=folder/'capture.png';image.write_bytes(raw)
    image.with_suffix('.selection.json').write_text(json.dumps({'source_sha256':digest,'world':'deslumbra'}))
    job['items']=[{'name':'Rope Belt','state':'captured','capture_hash':digest}];run_reports.save_job(job)
    requests=[];command={'id':1,'run_key':job['run_key'],'name':'Rope Belt'}
    def transport(api,path,token,body=None):
        requests.append((path,body))
        if path.startswith('/market/collector/discards?'):return {'commands':[command]}
        if path=='/market/collector/discards':return {'saved':True}
        pytest.fail('Unexpected quote upload: '+path)
    sender=Sender('https://example.test','fake','Deslumbra','America/Sao_Paulo',transport=transport)
    reader=watch.FolderReader(folder,output,'Deslumbra','America/Sao_Paulo',None,sender)
    sender.prepare(reader.db)
    yield reader,job,digest,requests,command
    reader.close()


def test_discard_before_first_ocr_removes_matching_image_and_never_uploads(setup,monkeypatch):
    reader,job,digest,requests,_=setup
    reader.commands.process(reader.db,reader.folder)
    assert not list(reader.folder.glob('*.png'))and not list(reader.folder.glob('*.selection.json'))
    assert reader.db.execute('SELECT status FROM deliveries WHERE hash=?',(digest,)).fetchone()[0]=='discarded'
    saved=run_reports.recent_jobs('Deslumbra')[0]
    assert saved['items'][0]['state']=='discarded'
    assert requests[-1][1]=={'world':'Deslumbra','id':1,'status':'applied'}
    assert set(requests[-1][1])=={'world','id','status'}
    monkeypatch.setattr(watch,'read_capture',lambda *a,**k:pytest.fail('Discarded frame was recognized'))
    (reader.folder/'renamed.png').write_bytes(b'captured market')
    reader.sender=None;reader.commands=None
    reader.scan();reader.scan()
    assert reader.db.execute('SELECT count(*) FROM captures').fetchone()[0]==0


def test_failed_ack_retries_durable_receipt_without_rereading_or_redeleting(setup):
    reader,job,digest,requests,command=setup
    original=reader.sender.transport;acks=[]
    def fail_once(api,path,token,body=None):
        if body:
            acks.append(body)
            if len(acks)==1:raise APIError(503)
        return original(api,path,token,body)
    reader.sender.transport=fail_once
    reader.commands.process(reader.db,reader.folder)
    assert not list(reader.folder.glob('*.png'))
    assert reader.db.execute('SELECT status FROM discard_commands WHERE id=1').fetchone()[0]=='applied'
    reader.commands.next_poll=0;reader.commands.process(reader.db,reader.folder)
    assert len(acks)==2 and acks[0]==acks[1]


def test_other_machine_run_never_deletes_or_acknowledges(setup):
    reader,job,digest,requests,command=setup
    command['run_key']='different_machine_run'
    reader.commands.process(reader.db,reader.folder)
    assert (reader.folder/'capture.png').exists()
    assert len(requests)==1


def test_already_sent_receipt_protects_quote_and_image(setup):
    reader,job,digest,requests,_=setup
    reader.db.execute('INSERT INTO deliveries(hash,status)VALUES(?,"sent")',(digest,));reader.db.commit()
    reader.commands.process(reader.db,reader.folder)
    assert (reader.folder/'capture.png').exists()
    assert requests[-1][1]['status']=='already_sent'
    assert reader.db.execute('SELECT status FROM deliveries WHERE hash=?',(digest,)).fetchone()[0]=='sent'


def test_failed_selection_without_capture_can_be_closed(setup):
    reader,job,digest,requests,_=setup
    job['items']=[{'name':'Rope Belt','state':'failed','issue':'selection'}];run_reports.save_job(job)
    reader.commands.process(reader.db,reader.folder)
    assert requests[-1][1]['status']=='not_found'
    assert (reader.folder/'capture.png').exists()  # No unrelated capture was touched.
