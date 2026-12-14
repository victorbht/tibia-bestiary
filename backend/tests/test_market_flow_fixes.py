import copy
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace
import pytest

HERE=Path(__file__).resolve().parents[2]/'scripts/market_capture';sys.path.insert(0,str(HERE))
import launcher
import storage
from cleanup import cleanup_confirmed
from test_market_client import client,config,FakeClient,run,FIXTURES
from app.services.market_capture import parse_capture
from app.services.market_selection import result_items


def test_terminal_returns_to_menu_after_success_failure_and_invalid_option(monkeypatch):
    answers=iter(['invalid','2','','7','','0']);actions=[]
    monkeypatch.setattr('builtins.input',lambda _:next(answers))
    monkeypatch.setattr(launcher,'run_action',lambda choice:actions.append(choice)or(0 if choice=='2'else 2))
    assert launcher.main()==0 and actions==['2','7']


def test_disk_preflight_checks_missing_destination_on_existing_volume(tmp_path,monkeypatch):
    checked=[]
    monkeypatch.setattr(storage.shutil,'disk_usage',lambda path:checked.append(path)or SimpleNamespace(free=100))
    with pytest.raises(storage.StorageError,match='Libere pelo menos 2 GB'):storage.ensure_space(tmp_path/'not-yet-created')
    assert checked==[tmp_path]


def test_full_report_does_not_hide_capture_failure_or_lose_pending_state(tmp_path,monkeypatch):
    fake=FakeClient();fake.snapshot=lambda *a:(_ for _ in ()).throw(storage.StorageError())
    write=Path.write_text
    def full(path,*a,**k):
        if path.name.endswith('.json.part'):raise storage.StorageError()
        return write(path,*a,**k)
    monkeypatch.setattr(Path,'write_text',full)
    report=run(fake,tmp_path)
    assert report['error_code']=='storage_full' and report['items'][0]['status']=='pending'
    assert not list(tmp_path.glob('*.png'))


def test_cleanup_removes_only_confirmed_unchanged_images_and_matching_manifests(tmp_path):
    db=sqlite3.connect(':memory:')
    db.executescript('CREATE TABLE captures(hash TEXT PRIMARY KEY,payload TEXT); CREATE TABLE deliveries(hash TEXT PRIMARY KEY,status TEXT);')
    for index,state in enumerate(['sent','duplicate','retry','needs_price_review','invalid']):
        name=f'capture-{index}.png';raw=name.encode();digest=hashlib.sha256(raw).hexdigest()
        (tmp_path/name).write_bytes(raw);(tmp_path/name).with_suffix('.selection.json').write_text(json.dumps({'source_sha256':digest}))
        db.execute('INSERT INTO captures VALUES(?,?)',(digest,json.dumps({'source_file':name})))
        db.execute('INSERT INTO deliveries VALUES(?,?)',(digest,state))
    assert cleanup_confirmed(db,tmp_path)==2
    assert not (tmp_path/'capture-0.png').exists()and not (tmp_path/'capture-1.selection.json').exists()
    assert all((tmp_path/f'capture-{i}.png').exists()for i in (2,3,4))
    assert db.execute('SELECT count(*) FROM deliveries').fetchone()[0]==5
    assert cleanup_confirmed(db,tmp_path)==0
    db.execute("UPDATE deliveries SET status='sent'")
    (tmp_path/'capture-2.png').write_bytes(b'changed')
    assert cleanup_confirmed(db,tmp_path)==2 and (tmp_path/'capture-2.png').exists()


def test_exact_compass_is_selected_below_chargeable_compass_not_first_row():
    ocr=copy.deepcopy(FIXTURES[0]['ocr']);first=next(row for row in ocr['lines']if row['text']=='Tibia Coins')
    first['text']='chargeable';first['box']['height']=.01
    ocr['lines'].append({**first,'text':'compass','box':{**first['box'],'y':first['box']['y']+.012}})
    ocr['lines'].append({**first,'text':'compass','box':{**first['box'],'y':first['box']['y']+.04}})
    point=client.locate_item(ocr,'Compass',config())
    assert point[1]>config()['result'][1]+25
    client.verify_item(ocr,'Compass',config(),point)
    with pytest.raises(ValueError):client.verify_item(ocr,'Compass',config())
    selection={'name':'Compass','y':point[1]/config()['bounds'][3]}
    parsed=parse_capture(ocr,selection=selection)
    assert parsed['name']=='Compass' and parsed['status']=='read'
    assert parse_capture(ocr)['name']is None


def test_wrapped_selected_name_is_confirmed_but_search_never_supplies_it():
    ocr=copy.deepcopy(FIXTURES[0]['ocr']);first=next(row for row in ocr['lines']if row['text']=='Tibia Coins')
    first['text']='broken shamanic';first['box']['height']=.01
    ocr['lines'].append({**first,'text':'staff','box':{**first['box'],'y':first['box']['y']+.012}})
    point=client.locate_item(ocr,'Broken Shamanic Staff',config())
    client.verify_item(ocr,'Broken Shamanic Staff',config(),point)
    assert parse_capture(ocr,{'name':'Broken Shamanic Staff','y':point[1]/1080})['status']=='read'
    ocr['lines']=[r for r in ocr['lines']if r['text']!='staff']
    with pytest.raises(ValueError):client.locate_item(ocr,'Broken Shamanic Staff',config())


@pytest.mark.parametrize('fixture',json.loads((Path(__file__).parent/'fixtures/market_material_price_cells.json').read_text()),ids=lambda f:f['name'])
def test_recovered_real_first_cells_match_visually_checked_prices(fixture):
    result=parse_capture(fixture['ocr'])
    assert result['name']==fixture['name']and result['status']=='read'
    for field,value in fixture['expected'].items():assert result[field]==value


def test_capture_manifest_is_bound_to_image_and_world_before_price_reading(tmp_path,monkeypatch):
    import watch
    from test_market_capture_api import body
    folder=tmp_path/'images';folder.mkdir();image=folder/'capture.png';image.write_bytes(b'synthetic')
    digest=hashlib.sha256(image.read_bytes()).hexdigest()
    manifest=image.with_suffix('.selection.json');selection={'name':'Compass','y':.54}
    manifest.write_text(json.dumps({'source_sha256':digest,'world':'deslumbra','selection':selection}))
    calls=[]
    monkeypatch.setattr(watch,'read_capture',lambda *a,**k:calls.append(k)or body()['preview']['captures'][0])
    reader=watch.FolderReader(folder,tmp_path/'results','Deslumbra','America/Sao_Paulo','test')
    try:
        reader.scan();reader.scan()
        assert calls==[{'selection':selection}]
    finally:reader.close()
    manifest.write_text(json.dumps({'source_sha256':digest,'world':'antica','selection':selection}))
    reader=watch.FolderReader(folder,tmp_path/'other-results','Deslumbra','America/Sao_Paulo','test')
    try:
        reader.scan();reader.scan()
        result=json.loads(reader.db.execute('SELECT payload FROM captures').fetchone()[0])
        assert result['status']=='needs_review'and len(calls)==1
    finally:reader.close()


def test_tibia_coin_name_is_not_joined_to_quantity_overlay_letters():
    ocr=json.loads((Path(__file__).parent/'fixtures/market_coin_quantity_overlay.json').read_text())
    cfg={**config(),'bounds':[0,0,1920,1050],'result':[550,523]}
    point=client.locate_item(ocr,'Tibia Coin',cfg)
    client.verify_item(ocr,'Tibia Coin',cfg,point)
    rows=client.list_items(ocr)
    assert [row['name']for row in rows]==['Tibia Coin']
    assert .49<rows[0]['box']['y']<.51
    # An unreadable name must not be filled in from the requested search string.
    ocr['lines']=[row for row in ocr['lines']if row['text']!='Tibia Coins']
    with pytest.raises(ValueError):client.locate_item(ocr,'Tibia Coin',cfg)


def test_crawler_wrapped_label_keeps_correct_ocr_alternative():
    ocr=json.loads((Path(__file__).parent/'fixtures/market_crawler_wrapped_name.json').read_text())
    cfg={**config(),'bounds':[0,0,1920,1050],'result':[550,523]}
    point=client.locate_item(ocr,'Crawler Head Plating',cfg)
    client.verify_item(ocr,'Crawler Head Plating',cfg,point)
    assert [row['name']for row in client.list_items(ocr)]==['Crawler Head Plating']
    ocr['lines']=[row for row in ocr['lines']if row['text']!='crawler head']
    with pytest.raises(ValueError):client.locate_item(ocr,'Crawler Head Plating',cfg)


def test_conflicting_exact_names_on_same_line_cannot_use_requested_name_as_hint():
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    first=next(row for row in ocr['lines']if row['text']=='Tibia Coins')
    ocr['lines'].append({**first,'text':'Gold Token'})
    with pytest.raises(ValueError):client.locate_item(ocr,'Tibia Coin',config())


@pytest.mark.parametrize('fixture',json.loads((Path(__file__).parent/'fixtures/market_long_item_names.json').read_text()),ids=lambda f:f['name'])
def test_long_names_use_full_image_text_after_narrow_name_crop(fixture):
    items=client.list_items(fixture['ocr'])
    assert [r['name']for r in items]==[fixture['name']]


def test_ocr_name_dictionary_is_the_closed_catalog_not_the_requested_search():
    from app.services.market_capture_targets import capture_items
    words=json.loads((Path(__file__).resolve().parents[2]/'scripts/market_capture/ocr_catalog.json').read_text())
    assert set(words)==set(capture_items().values())


@pytest.mark.parametrize('ocr',json.loads((Path(__file__).parent/'fixtures/market_overlapping_wrapped_name.json').read_text()))
def test_overlapping_alternative_boxes_do_not_break_wrapped_item_name(ocr):
    rows=client.list_items(ocr)
    assert [r['name']for r in rows]==['Blemished Spawn Abdomen']
    box=rows[0]['box']
    assert .48<box['y']<.5 and box['height']<.05
    incomplete=copy.deepcopy(ocr)
    incomplete['lines']=[r for r in incomplete['lines']if r['text'].casefold()!='spawn abdomen']
    assert client.list_items(incomplete)==[]


def test_wrapping_does_not_merge_distinct_rows_or_choose_another_body_part():
    ocr=copy.deepcopy(json.loads((Path(__file__).parent/'fixtures/market_overlapping_wrapped_name.json').read_text())[0])
    for r in ocr['lines']:
        if r['text'].casefold()=='spawn abdomen':r['text']='spawn head'
    assert [r['name']for r in client.list_items(ocr)]==['Blemished Spawn Head']
    for r in ocr['lines']:
        if r['text'].casefold()=='spawn head':r['box']['y']+=.05
    assert client.list_items(ocr)==[]


def test_ambiguous_blood_onyx_cannot_be_replaced_by_lower_blood_onyx_core():
    ocr=json.loads((Path(__file__).parent/'fixtures/market_ambiguous_blood_onyx.json').read_text())
    assert [r['name']for r in client.list_items(ocr)]==['Blood Onyx Core']
    cfg={'bounds':[0,0,2040,1364],'result':[200,690]}
    with pytest.raises(client.ItemRecognitionError):client.locate_item(ocr,'Blood Onyx',cfg)
    with pytest.raises(client.ItemRecognitionError):client.verify_item(ocr,'Blood Onyx',cfg)
