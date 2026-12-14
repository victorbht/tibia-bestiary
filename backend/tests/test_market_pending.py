import hashlib,json,sqlite3,sys
from pathlib import Path
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/market_capture'))
import pending,watch
from sender import Sender


@pytest.fixture
def local(tmp_path):
    folder=tmp_path/'images';folder.mkdir();output=tmp_path/'output'
    reader=watch.FolderReader(folder,output,'Deslumbra','America/Sao_Paulo',None)
    sender=Sender('https://example.test','fake','Deslumbra','America/Sao_Paulo');sender.prepare(reader.db)
    values=[]
    for index,state in enumerate(['needs_review','read','read']):
        raw=f'image-{index}'.encode();digest=hashlib.sha256(raw).hexdigest();name=f'{index}.png'
        (folder/name).write_bytes(raw)
        (folder/name).with_suffix('.selection.json').write_text(json.dumps({'source_sha256':digest}))
        payload={'name':'Gold Token','status':state,'warnings':[],'source_file':name,'source_sha256':digest,'observed_at':None,'buy_offer':10,'sell_offer':20}
        reader.db.execute('INSERT INTO captures VALUES(?,?,?)',(digest,json.dumps(payload),watch.PARSER_VERSION-1))
        values.append(digest)
    reader.db.execute('INSERT INTO deliveries(hash,status) VALUES(?,"sent")',(values[2],));reader.db.commit()
    yield folder,reader,sender,values
    reader.close()


def test_discard_only_pending_preserves_receipts_and_prevents_recognition_or_upload(local,monkeypatch):
    folder,reader,sender,hashes=local
    assert len(pending.pending_rows(reader.db))==2
    assert pending.discard(reader.db,hashes,folder)==2
    assert list(folder.glob('*.png'))==[folder/'2.png']
    assert list(folder.glob('*.selection.json'))==[folder/'2.selection.json']
    assert reader.db.execute('SELECT status FROM deliveries WHERE hash=?',(hashes[2],)).fetchone()[0]=='sent'
    # Even an identical file restored with another filename stays discarded after upgrades.
    (folder/'renamed.png').write_bytes(b'image-0')
    (folder/'2.png').unlink()
    monkeypatch.setattr(watch,'read_capture',lambda *a,**k:pytest.fail('Discarded image was read again'))
    reader.scan();reader.scan()
    assert pending.pending_rows(reader.db)==[]
    preview=json.loads((reader.output/'preview.json').read_text())
    assert len(preview['captures'])==1
    summary=sender.summary(reader.db)
    assert summary['pending']==summary['needs_review']==0 and summary['sent']==1
    sender.ready=True;sender.transport=lambda *a:pytest.fail('Discarded capture was uploaded')
    sender.process(reader.db)


def test_discard_does_not_delete_changed_or_unrelated_files(local):
    folder,reader,_,hashes=local
    (folder/'0.png').write_bytes(b'replaced')
    assert pending.discard(reader.db,[hashes[0]],folder)==1
    assert (folder/'0.png').read_bytes()==b'replaced'
    assert (folder/'0.selection.json').exists()


def test_manage_cancellation_keeps_pending_and_menu_requires_no_network(local,monkeypatch,capsys):
    folder,reader,_,_=local
    monkeypatch.setattr(pending,'paths_for',lambda world:(folder,reader.output))
    answers=iter(['t','n']);monkeypatch.setattr('builtins.input',lambda:next(answers))
    assert pending.manage('Deslumbra')==0
    assert len(pending.pending_rows(reader.db))==2
    assert 'Nenhuma leitura alterada'in capsys.readouterr().out


def test_manage_respects_continuous_reader_lock(local,monkeypatch,capsys):
    import fcntl
    folder,reader,_,_=local
    monkeypatch.setattr(pending,'paths_for',lambda world:(folder,reader.output))
    with (reader.output/'watch.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert pending.manage('Deslumbra')==2
    assert 'Ctrl+C'in capsys.readouterr().out
    assert len(pending.pending_rows(reader.db))==2


def test_manage_confirmed_discard_refreshes_preview_without_network(local,monkeypatch,capsys):
    folder,reader,_,_=local
    monkeypatch.setattr(pending,'paths_for',lambda world:(folder,reader.output))
    answers=iter(['1','s']);monkeypatch.setattr('builtins.input',lambda:next(answers))
    assert pending.manage('Deslumbra')==0
    assert len(pending.pending_rows(reader.db))==1
    assert '1 leitura(s) descartada(s)'in capsys.readouterr().out
    preview=json.loads((reader.output/'preview.json').read_text())
    assert len(preview['captures'])==2
    assert 'Enviadas: 1'in(reader.output/'preview.html').read_text()


def test_manage_cannot_discard_another_world_context(local,monkeypatch):
    folder,reader,_,_=local
    monkeypatch.setattr(pending,'paths_for',lambda world:(folder,reader.output))
    with pytest.raises(ValueError,match='mundo selecionado'):pending.manage('Antica')
    assert len(pending.pending_rows(reader.db))==2
