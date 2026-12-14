import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location('market_watch',Path(__file__).resolve().parents[2]/'scripts/market_capture/watch.py')
watch=importlib.util.module_from_spec(spec);spec.loader.exec_module(watch)


def test_watch_waits_for_stable_files_deduplicates_and_resumes(tmp_path,monkeypatch):
    folder=tmp_path/'images';folder.mkdir();output=tmp_path/'results'
    calls=[]
    def read(binary,path,zone):
        calls.append(path.read_bytes())
        return {'name':'Gold Token','buy_offer':10,'sell_offer':20,'status':'read','warnings':[],
                'source_file':path.name,'observed_at':None,'source_sha256':'hash'}
    monkeypatch.setattr(watch,'read_capture',read)
    reader=watch.FolderReader(folder,output,'Deslumbra','America/Sao_Paulo','binary')
    path=folder/'capture.png';path.write_bytes(b'partial')
    assert reader.scan()==0
    path.write_bytes(b'complete image')
    assert reader.scan()==0
    assert reader.scan()==1 and calls==[b'complete image']
    assert reader.scan()==0
    (folder/'renamed.png').write_bytes(b'complete image')
    assert reader.scan()==0 and reader.scan()==0
    reader.close()
    reader=watch.FolderReader(folder,output,'Deslumbra','America/Sao_Paulo','binary')
    assert reader.scan()==0 and reader.scan()==0
    assert len(json.loads((output/'preview.json').read_text())['captures'])==1
    assert 'http-equiv="refresh"'in(output/'preview.html').read_text()
    reader.close()


def test_watch_keeps_bad_read_for_review_and_rejects_changed_world(tmp_path,monkeypatch):
    import pytest
    folder=tmp_path/'images';folder.mkdir();output=tmp_path/'results'
    (folder/'bad.png').write_bytes(b'bad image')
    def fail(*args):raise ValueError('invalid OCR')
    monkeypatch.setattr(watch,'read_capture',fail)
    reader=watch.FolderReader(folder,output,'Deslumbra','America/Sao_Paulo','binary')
    reader.scan();assert reader.scan()==1
    assert reader.scan()==0
    assert json.loads((output/'review.json').read_text())['captures'][0]['status']=='needs_review'
    reader.close()
    with pytest.raises(ValueError):watch.FolderReader(folder,output,'Antica','America/Sao_Paulo','binary')


def test_watch_rejects_client_world_mismatch_before_reading(tmp_path):
    import pytest
    folder=tmp_path/'images';folder.mkdir()
    (folder/'.market-client-context.json').write_text(json.dumps({'world':'antica','timezone':'America/Sao_Paulo'}))
    reader=watch.FolderReader(folder,tmp_path/'output','Deslumbra','America/Sao_Paulo','binary')
    try:
        with pytest.raises(ValueError,match='outro mundo'):reader.scan()
    finally:reader.close()


def test_legacy_cache_is_reprocessed_once_without_duplicate_capture(tmp_path,monkeypatch):
    import hashlib,sqlite3
    folder=tmp_path/'images';folder.mkdir();image=folder/'old.png';image.write_bytes(b'image bytes')
    output=tmp_path/'output';output.mkdir()
    digest=hashlib.sha256(image.read_bytes()).hexdigest()
    with sqlite3.connect(output/'watch.db')as db:
        db.execute('CREATE TABLE captures(hash TEXT PRIMARY KEY,payload TEXT NOT NULL)')
        db.execute('INSERT INTO captures VALUES(?,?)',(digest,json.dumps({'name':'Tibia Coin','status':'needs_review','buy_offer':1,'sell_offer':2,'warnings':['old parser'],'source_file':'old.png','observed_at':None})))
    calls=[]
    def read(*args):
        calls.append(1)
        return {'name':'Tibia Coin','status':'read','buy_offer':1,'sell_offer':2,'warnings':[],'source_file':'old.png','observed_at':None}
    monkeypatch.setattr(watch,'read_capture',read)
    reader=watch.FolderReader(folder,output,'Deslumbra','America/Sao_Paulo','binary')
    assert reader.scan()==0 and reader.scan()==1
    assert reader.scan()==0 and calls==[1]
    assert reader.db.execute('SELECT count(*) FROM captures').fetchone()[0]==1
    assert reader.db.execute('SELECT parser_version FROM captures').fetchone()[0]==watch.PARSER_VERSION
    assert json.loads((output/'preview.json').read_text())['captures'][0]['status']=='read'
    reader.close()
