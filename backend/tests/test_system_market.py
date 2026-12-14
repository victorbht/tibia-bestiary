import copy
import hashlib
from datetime import datetime,timezone,timedelta
from sqlmodel import select
from test_online import online,headers
from test_market_capture_api import body
from app.main import app
from app.database import get_session
from app.models import MarketCollector,SystemMarketQuote,MarketObservation,SharedMarketQuote


def credential(client,monkeypatch):
    monkeypatch.setenv('BESTIARY_ADMIN_EMAILS','alice@example.test')
    response=client.post('/admin/market/collectors',headers=headers(),json={'name':'Deslumbra collector','worlds':['Deslumbra']})
    assert response.status_code==200,response.text
    return response.json()


def test_system_quotes_are_impersonal_public_and_not_player_contributions(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=body()
    assert online.post('/market/captures/check',headers=auth,json=data).json()['applied']is False
    result=online.post('/market/captures',headers=auth,json=data)
    assert result.status_code==200,result.text
    assert result.json()['imported']==3
    assert online.post('/market/captures',headers=auth,json=data).json()['duplicates']==3
    rows=online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['items']
    assert len(rows)==3 and all(r['source']=='system_capture' and r['author_name']=='Coletor do sistema'for r in rows)
    assert all(r['id']<0 and not {'collector_id','created_by','token_hash','character_id','owner_id'}&r.keys()for r in rows)
    assert online.get('/characters/1/market/observations',headers=headers()).json()['total']==0
    with next(app.dependency_overrides[get_session]())as session:
        assert not session.exec(select(MarketObservation)).all()
        assert not session.exec(select(SharedMarketQuote)).all()
        collector=session.get(MarketCollector,key['id'])
        assert collector.token_hash==hashlib.sha256(key['token'].encode()).hexdigest()
    assert online.delete('/characters/1',headers=headers()).status_code==200
    assert online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['total']==3


def test_collector_is_restricted_revocable_expiring_and_admin_managed(online,monkeypatch):
    assert online.post('/admin/market/collectors',headers=headers('bob'),json={'name':'test','worlds':['Deslumbra']}).status_code==403
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=body()
    for path in ['/characters','/admin/market/collectors']:
        assert online.get(path,headers=auth).status_code==401
    assert online.post('/characters/1/market/captures',headers=auth,json=data).status_code==401
    assert online.post('/market/captures',headers=headers(),json=data).status_code==401
    data['preview']['world']='Antica'
    assert online.post('/market/captures',headers=auth,json=data).status_code==403
    listing=online.get('/admin/market/collectors',headers=headers()).json()
    assert 'token'not in listing['items'][0]and 'token_hash'not in listing['items'][0]
    assert online.delete(f'/admin/market/collectors/{key["id"]}',headers=headers()).status_code==200
    assert online.post('/market/captures/check',headers=auth,json=body()).status_code==401
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    with next(app.dependency_overrides[get_session]())as session:
        row=session.get(MarketCollector,key['id']);row.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1);session.add(row);session.commit()
    assert online.post('/market/captures',headers=auth,json=body()).status_code==401


def test_system_batch_atomic_review_context_conflict_and_withdrawal(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=body()
    bad=copy.deepcopy(data);bad['preview']['captures'][2]['status']='needs_review'
    assert online.post('/market/captures',headers=auth,json=bad).status_code==422
    assert online.post('/market/captures',headers=auth,json=dict(data,shared=False)).status_code==422
    assert online.post('/market/captures',headers=auth,json=dict(data,confirmed=False)).status_code==422
    result=online.post('/market/captures',headers=auth,json=data).json();oid=result['items'][0]['observation_id']
    changed=copy.deepcopy(data);changed['preview']['captures'][0]['observed_at']=(datetime.now(timezone.utc)-timedelta(minutes=5)).isoformat()
    assert online.post('/market/captures',headers=auth,json=changed).status_code==409
    assert online.delete(f'/admin/market/system-quotes/{-oid}',headers=headers('bob')).status_code==403
    assert online.delete(f'/admin/market/system-quotes/{-oid}',headers=headers()).status_code==200
    assert online.post('/market/captures',headers=auth,json=data).json()['items'][0]['status']=='previously_deleted'
    assert online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['total']==2


def test_system_review_uses_public_not_private_history_and_user_review_uses_system(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    quote={'name':'Tibia Coin','world':'Deslumbra','buy_offer':100,'sell_offer':200,'observed_at':(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()}
    online.post('/characters/2/market/observations',headers=headers('bob'),json=quote)
    data=body()
    assert online.post('/market/captures/check',headers=auth,json=data).json()['price_reviews']==[]
    online.post('/characters/2/market/observations',headers=headers('bob'),json=dict(quote,shared=True))
    assert online.post('/market/captures',headers=auth,json=data).status_code==409
    assert online.get('/characters/1/market/observations?scope=community',headers=headers()).json()['total']==1
    data['confirm_unusual']=True
    assert online.post('/market/captures',headers=auth,json=data).json()['imported']==3
    quote['observed_at']=datetime.now(timezone.utc).isoformat()
    assert online.post('/characters/1/market/observations',headers=headers(),json=quote).status_code==409


def test_public_latest_history_and_insights_merge_sources_and_order_system_ids(online,monkeypatch):
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']};data=body();data['preview']['captures']=data['preview']['captures'][:1]
    online.post('/market/captures',headers=auth,json=data)
    newer=copy.deepcopy(data);row=newer['preview']['captures'][0];row['source_sha256']='f'*64;row['buy_offer']=48000;row['evidence']['buy_offer']['text']='48,000'
    response=online.post('/market/captures',headers=auth,json=newer);assert response.status_code==200,response.text
    latest=online.get('/characters/2/market/latest?scope=community&name=Tibia%20Coin',headers=headers('bob')).json()['items']
    assert len(latest)==1 and latest[0]['buy_offer']==48000
    path='/characters/2/market/observations?scope=community&limit=1'
    first=online.get(path,headers=headers('bob')).json();second=online.get(path+'&offset=1',headers=headers('bob')).json()
    assert first['total']==2 and first['items'][0]['buy_offer']==48000 and second['items'][0]['buy_offer']==47290
    response=online.get('/characters/2/market/insights?scope=community',headers=headers('bob'))
    assert response.status_code==200,response.text


def test_default_uploader_sends_system_quote_without_character(online,monkeypatch,tmp_path,capsys):
    import importlib.util
    import io
    import json
    import sys
    from pathlib import Path
    from urllib.parse import urlsplit
    key=credential(online,monkeypatch)
    module_path=Path(__file__).resolve().parents[2]/'scripts/market_capture/upload.py'
    spec=importlib.util.spec_from_file_location('system_upload_test',module_path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    monkeypatch.setenv('BESTIARY_COLLECTOR_TOKEN',key['token'])
    preview=tmp_path/'preview.json';preview.write_text(json.dumps(body()['preview']))
    paths=[]
    class Opener:
        def open(self,request,timeout):
            path=urlsplit(request.full_url).path;paths.append(path)
            response=online.post(path,headers={'Authorization':request.get_header('Authorization')},json=json.loads(request.data))
            assert response.status_code==200,response.text
            return io.BytesIO(response.content)
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    monkeypatch.setattr(sys,'argv',['upload.py',str(preview)])
    assert module.main()==0
    assert json.loads(capsys.readouterr().out)['applied']is False
    monkeypatch.setattr(sys,'argv',['upload.py',str(preview),'--apply'])
    assert module.main()==0
    output=capsys.readouterr().out
    assert json.loads(output)['imported']==3 and key['token']not in output
    assert paths==['/market/captures/check','/market/captures']


def test_global_world_scope_is_admin_only_dynamic_and_keeps_same_token(online,monkeypatch):
    import app.services.worlds as worlds
    monkeypatch.setattr(worlds,'get_worlds',lambda:{'names':['Antica','Deslumbra']})
    key=credential(online,monkeypatch);auth={'Authorization':'Bearer '+key['token']}
    path=f'/admin/market/collectors/{key["id"]}'
    assert online.patch(path,headers=headers('bob'),json={'all_worlds':True}).status_code==403
    assert online.patch(path,headers=auth,json={'all_worlds':True}).status_code==401
    upgraded=online.patch(path,headers=headers(),json={'all_worlds':True})
    assert upgraded.status_code==200,upgraded.text
    assert upgraded.json()['all_worlds']is True and 'token'not in upgraded.json()
    metadata=online.get('/market/collector',headers=auth).json()
    assert metadata['all_worlds']is True and metadata['worlds']==['Antica','Deslumbra']
    data=body();data['preview']['world']='Antica'
    assert online.post('/market/captures/check',headers=auth,json=data).status_code==200
    data['preview']['world']='Inventedworld'
    assert online.post('/market/captures/check',headers=auth,json=data).status_code==403
    monkeypatch.setattr(worlds,'get_worlds',lambda:{'names':['Antica','Deslumbra','Newworld']})
    assert 'Newworld'in online.get('/market/collector',headers=auth).json()['worlds']
    assert online.patch(path,headers=headers(),json={'worlds':['Deslumbra']}).json()['all_worlds']is False
    data['preview']['world']='Antica'
    assert online.post('/market/captures/check',headers=auth,json=data).status_code==403
    assert online.get('/market/collector',headers=auth).status_code==200


def test_global_create_validation_and_revoke_remain_enforced(online,monkeypatch):
    monkeypatch.setenv('BESTIARY_ADMIN_EMAILS','alice@example.test')
    for scope in ({},{'all_worlds':'true'},{'all_worlds':True,'worlds':['Deslumbra']},{'worlds':['*']}):
        assert online.post('/admin/market/collectors',headers=headers(),json={'name':'Global',**scope}).status_code==422
    result=online.post('/admin/market/collectors',headers=headers(),json={'name':'Global','all_worlds':True})
    assert result.status_code==200,result.text
    key=result.json();assert key['all_worlds']and key['worlds']==[]
    assert online.delete(f'/admin/market/collectors/{key["id"]}',headers=headers()).status_code==200
    assert online.get('/market/collector',headers={'Authorization':'Bearer '+key['token']}).status_code==401
