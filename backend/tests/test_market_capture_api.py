import copy
import hashlib
import json
from datetime import datetime,timezone,timedelta
from pathlib import Path
from sqlmodel import select
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import MarketObservation,MarketCaptureReceipt
from app.services.market_capture import parse_capture

URL='/characters/1/market/captures'
FIXTURES=json.loads((Path(__file__).parent/'fixtures/market_capture_anchors.json').read_text())


def body():
    now=datetime.now(timezone.utc)-timedelta(minutes=10)
    captures=[]
    for index,fixture in enumerate(FIXTURES):
        capture=parse_capture(fixture['ocr'])
        capture.update(source_file=f'capture-{index}.png',source_sha256=hashlib.sha256(f'capture-{index}'.encode()).hexdigest(),
            observed_at=now.isoformat(),timestamp_source='filename_assumed_timezone')
        captures.append(capture)
    return {'preview':{'format':'tibia-market-capture-preview','version':1,'preview_only':True,'world':'Deslumbra',
            'timezone':'America/Sao_Paulo','generated_at':now.isoformat(),'captures':captures},'confirmed':True}


def test_capture_check_is_read_only_and_upload_is_owned_confirmed_atomic_and_idempotent(online):
    data=body()
    assert online.post(URL,json=data).status_code==401
    assert online.post(URL,headers=headers('bob'),json=data).status_code==404
    assert online.post(URL,headers=headers(),json=dict(data,confirmed=False)).status_code==422
    check=online.post(URL+'/check',headers=headers(),json=data)
    assert check.status_code==200 and check.json()['applied']is False
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==0
    result=online.post(URL,headers=headers(),json=data)
    assert result.status_code==200,result.text
    assert result.json()['imported']==3
    assert online.post(URL,headers=headers(),json=data).json()['duplicates']==3
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==3
    second=online.post('/characters',headers=headers(),json={'name':'Second collector'}).json()['id']
    result=online.post(f'/characters/{second}/market/captures',headers=headers(),json=data)
    assert result.json()['duplicates']==3 and result.json()['imported']==0


def test_uncertain_or_inconsistent_capture_rejects_entire_batch(online):
    for change in [{'status':'needs_review'},{'buy_offer':False},{'source_sha256':'invalid'},
                   {'observed_at':'2026-12-13T12:00:00'},{'observed_at':'2099-01-01T00:00:00Z'},
                   {'buy_offer':99999},{'scope':'all_offers'}]:
        data=body();data['preview']['captures'][2].update(change)
        assert online.post(URL,headers=headers(),json=data).status_code==422
    data=body();data['preview']['captures'][2]['evidence']['buy_offer']['uncertain_rows']=1
    assert online.post(URL,headers=headers(),json=data).status_code==422
    data=body();data['preview']['captures'][2]['evidence']['buy_offer']['ocr_score']=True
    assert online.post(URL,headers=headers(),json=data).status_code==422
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==0


def test_same_image_with_different_context_conflicts_without_partial_write(online):
    data=body();assert online.post(URL,headers=headers(),json=data).status_code==200
    changed=copy.deepcopy(data);changed['preview']['world']='Antica'
    assert online.post(URL,headers=headers(),json=changed).status_code==409
    changed=copy.deepcopy(data);changed['preview']['captures'][2]['buy_offer']=50000
    changed['preview']['captures'][2]['evidence']['buy_offer']['text']='50,000'
    assert online.post(URL,headers=headers(),json=changed).status_code==409
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==3


def test_deleting_quote_keeps_tombstone_and_character_cleanup_removes_receipts(online):
    data=body();result=online.post(URL,headers=headers(),json=data).json()
    oid=result['items'][0]['observation_id']
    assert online.delete(f'/characters/1/market/observations/{oid}',headers=headers()).status_code==200
    replay=online.post(URL,headers=headers(),json=data).json()
    assert replay['imported']==0 and replay['items'][0]['status']=='previously_deleted'
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==2
    assert online.delete('/characters/1',headers=headers()).status_code==200
    with next(app.dependency_overrides[get_session]())as session:
        assert not session.exec(select(MarketCaptureReceipt)).all()


def test_capture_price_review_cannot_be_bypassed_by_regular_confirmation(online):
    now=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
    assert online.post('/characters/1/market/observations',headers=headers(),json={'name':'Tibia Coin','world':'Deslumbra',
        'buy_offer':100,'sell_offer':200,'observed_at':now}).status_code==200
    data=body()
    check=online.post(URL+'/check',headers=headers(),json=data).json()
    assert check['price_reviews'] and check['items'][0]['status']=='needs_price_review'
    result=online.post(URL,headers=headers(),json=data)
    assert result.status_code==409 and result.json()['detail']['code']=='capture_price_review_required'
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==1
    data['confirm_unusual']=True
    assert online.post(URL,headers=headers(),json=data).json()['imported']==3


def test_capture_origin_is_preserved_in_public_quotes_and_duplicate_in_batch_is_not_inserted(online):
    data=body();data['shared']=True
    data['preview']['captures'].append(copy.deepcopy(data['preview']['captures'][0]))
    response=online.post(URL,headers=headers(),json=data)
    assert response.status_code==200,response.text
    assert response.json()['imported']==3 and response.json()['duplicates']==1
    rows=online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['items']
    assert len(rows)==3 and all(row['source']=='market_capture'and row['reference_price']is None for row in rows)
    assert all('source_sha256'not in row and 'owner_id'not in row for row in rows)


def test_uploader_uses_api_without_screen_and_defaults_to_read_only(online,monkeypatch,tmp_path,capsys):
    import importlib.util
    import io
    import sys
    from urllib.parse import urlsplit
    from urllib.error import HTTPError
    module_path=Path(__file__).resolve().parents[2]/'scripts/market_capture/upload.py'
    spec=importlib.util.spec_from_file_location('capture_upload_test',module_path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    data=body();preview=tmp_path/'preview.json';preview.write_text(json.dumps(data['preview']))
    monkeypatch.setenv('BESTIARY_ACCESS_TOKEN','alice')
    class Opener:
        def open(self,request,timeout):
            assert request.get_header('Authorization')=='Bearer alice'
            response=online.post(urlsplit(request.full_url).path,headers=headers(),json=json.loads(request.data))
            if response.status_code>=400:
                raise HTTPError(request.full_url,response.status_code,'error',{},io.BytesIO(response.content))
            return io.BytesIO(response.content)
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    monkeypatch.setattr(sys,'argv',['upload.py',str(preview),'--character-id','1'])
    assert module.main()==0
    result=json.loads(capsys.readouterr().out)
    assert result['applied']is False and result['imported']==0
    monkeypatch.setattr(sys,'argv',['upload.py',str(preview),'--character-id','1','--apply'])
    assert module.main()==0
    assert json.loads(capsys.readouterr().out)['imported']==3
    assert module.main()==0
    assert json.loads(capsys.readouterr().out)['duplicates']==3
