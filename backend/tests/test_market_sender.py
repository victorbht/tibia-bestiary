import importlib.util,json,sqlite3,sys
from pathlib import Path
from datetime import datetime,timezone
from test_online import online,headers
from test_system_market import credential
from test_market_capture_api import body

HERE=Path(__file__).resolve().parents[2]/'scripts/market_capture';sys.path.insert(0,str(HERE))
from sender import Sender,APIError


def connection():
    db=sqlite3.connect(':memory:');db.execute('CREATE TABLE captures(hash TEXT PRIMARY KEY,payload TEXT NOT NULL)');return db


def put(db,capture):db.execute('INSERT INTO captures VALUES(?,?)',(capture['source_sha256'],json.dumps(capture)));db.commit()


def info():return {'worlds':['Deslumbra'],'source':'system_capture','timestamp_precision_seconds':600}


def test_sender_posts_valid_reads_to_real_test_api_and_survives_restart_without_duplicates(online,monkeypatch):
    key=credential(online,monkeypatch);db=connection()
    for row in body()['preview']['captures']:put(db,row)
    paths=[]
    def transport(api,path,token,data=None):
        paths.append(path)
        response=online.get(path,headers={'Authorization':'Bearer '+token})if data is None else online.post(path,headers={'Authorization':'Bearer '+token},json=data)
        if response.status_code>=400:raise APIError(response.status_code,response.json().get('detail'))
        return response.json()
    sender=Sender('https://example.test',key['token'],'Deslumbra','America/Sao_Paulo',transport)
    sender.process(db);assert sender.summary(db)['sent']==3
    Sender('https://example.test',key['token'],'Deslumbra','America/Sao_Paulo',transport).process(db)
    assert paths.count('/market/captures')==3
    assert online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['total']==3


def test_uncertain_captures_do_not_block_later_valid_captures_or_get_uploaded():
    db=connection();rows=body()['preview']['captures'];rows[0]['status']='needs_review'
    for row in rows:put(db,row)
    sent=[]
    def transport(api,path,token,data=None):
        if data is None:return info()
        sent.append(data['preview']['captures'][0]['name']);assert data['confirm_unusual']is False
        return {'items':[{'status':'imported'}]}
    sender=Sender('https://example.test','private-token','Deslumbra','America/Sao_Paulo',transport);sender.process(db)
    assert len(sent)==2 and rows[0]['name']not in sent
    assert sender.summary(db)['needs_review']==1


def test_network_failure_retries_after_backoff_and_keeps_capture():
    db=connection();put(db,body()['preview']['captures'][0]);now=[100];posts=[]
    def transport(api,path,token,data=None):
        if data is None:return info()
        posts.append(data)
        if len(posts)==1:raise APIError(0)
        return {'items':[{'status':'duplicate'}]}
    sender=Sender('https://example.test','token','Deslumbra','America/Sao_Paulo',transport,clock=lambda:now[0]);sender.process(db)
    assert sender.summary(db)['pending']==1
    sender.process(db);assert len(posts)==1
    now[0]=116;sender.process(db)
    assert sender.summary(db)['duplicates']==1 and sender.summary(db)['pending']==0


def test_atypical_price_requires_review_and_never_auto_confirms():
    db=connection();put(db,body()['preview']['captures'][0]);posts=[]
    def transport(api,path,token,data=None):
        if data is None:return info()
        posts.append(data);raise APIError(409,{'code':'capture_price_review_required'})
    sender=Sender('https://example.test','token','Deslumbra','America/Sao_Paulo',transport);sender.process(db);sender.process(db)
    assert len(posts)==1 and sender.summary(db)['needs_review']==1
    assert posts[0]['confirm_unusual']is False


def test_revocation_and_server_without_privacy_contract_block_uploads():
    for response in ({'worlds':['Deslumbra']},APIError(401)):
        db=connection();put(db,body()['preview']['captures'][0]);posts=[]
        def transport(api,path,token,data=None):
            posts.append(path)
            if isinstance(response,Exception):raise response
            return response
        sender=Sender('https://example.test','token','Deslumbra','America/Sao_Paulo',transport);sender.process(db);sender.process(db)
        assert sender.disabled and posts==['/market/collector']


def test_credentials_are_origin_scoped_and_never_passed_as_process_arguments(monkeypatch):
    import credentials,subprocess
    monkeypatch.delenv('BESTIARY_COLLECTOR_TOKEN',raising=False);monkeypatch.setattr(credentials,'helper',lambda:Path('/tmp/fake-helper'))
    calls=[]
    def run(command,**kwargs):calls.append((command,kwargs));return subprocess.CompletedProcess(command,0,stdout='mkt_secret',stderr='')
    monkeypatch.setattr(credentials.subprocess,'run',run)
    credentials.store_token('https://example.test','mkt_secret')
    assert 'mkt_secret'not in ' '.join(calls[0][0]) and calls[0][1]['input']=='mkt_secret'
    assert credentials.load_token('https://example.test')=='mkt_secret'
    assert calls[1][0][-1]=='https://example.test'


def test_lost_response_after_server_commit_retries_as_duplicate(online,monkeypatch):
    key=credential(online,monkeypatch);db=connection();put(db,body()['preview']['captures'][0]);now=[100];count=[0]
    def transport(api,path,token,data=None):
        if data is None:return info()
        result=online.post(path,headers={'Authorization':'Bearer '+token},json=data)
        assert result.status_code==200,result.text
        count[0]+=1
        if count[0]==1:raise APIError(0)
        return result.json()
    sender=Sender('https://example.test',key['token'],'Deslumbra','America/Sao_Paulo',transport,clock=lambda:now[0]);sender.process(db)
    now[0]=116;sender.process(db)
    assert sender.summary(db)['duplicates']==1
    assert online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['total']==1


import pytest
@pytest.mark.parametrize('failure_stage',['status','upload'])
def test_once_reader_waits_for_transient_delivery_failure(tmp_path,monkeypatch,failure_stage):
    import watch,credentials,sender as sender_module,subprocess
    monkeypatch.setattr(watch,'ensure_space',lambda *a,**k:None)
    folder=tmp_path/'captures';folder.mkdir();(folder/'capture.png').write_bytes(b'sample')
    output=tmp_path/'output';capture=body()['preview']['captures'][0]
    monkeypatch.setattr(watch,'read_capture',lambda *args:capture)
    monkeypatch.setattr(watch.platform,'system',lambda:'Darwin')
    monkeypatch.setattr(watch.subprocess,'run',lambda *args,**kwargs:subprocess.CompletedProcess(args[0],0))
    monkeypatch.setattr(credentials,'load_token',lambda *args:'mkt_private_test_only')
    elapsed=[0];calls=[];failed=[False]
    def transport(api,path,token,data=None):
        calls.append(path)
        if path.startswith('/market/collector/discards?'):return {'commands':[]}
        if not failed[0]and (data is None if failure_stage=='status'else data is not None):failed[0]=True;raise APIError(0)
        return info()if data is None else{'items':[{'status':'imported'}]}
    real=Sender
    monkeypatch.setattr(sender_module,'Sender',lambda api,token,world,zone:real(api,token,world,zone,transport,clock=lambda:elapsed[0]))
    monkeypatch.setattr(watch.time,'monotonic',lambda:elapsed[0])
    monkeypatch.setattr(watch.time,'sleep',lambda seconds:elapsed.__setitem__(0,elapsed[0]+seconds))
    monkeypatch.setattr(sys,'argv',['watch.py',str(folder),'--output',str(output),'--world','Deslumbra','--once','--apply','--delivery-wait','45'])
    assert watch.main()==0
    result=json.loads((output/'delivery.json').read_text());assert result['sent']==1 and result['pending']==0
    assert elapsed[0]>=15 and calls.count('/market/captures')==(1 if failure_stage=='status'else 2)


def test_no_offers_are_not_uploaded_or_counted_as_errors():
    import sqlite3
    db=sqlite3.connect(':memory:');db.execute('CREATE TABLE captures(hash TEXT PRIMARY KEY,payload TEXT)')
    row={'name':'Damselfly Wing','status':'no_offers','buy_offer':None,'sell_offer':30}
    db.execute('INSERT INTO captures VALUES(?,?)',('empty',json.dumps(row)))
    sender=Sender('https://example.test','fake','Deslumbra','America/Sao_Paulo',transport=lambda *a:pytest.fail('No price may be sent for an empty side'))
    sender.ready=True;sender.process(db)
    result=sender.summary(db)
    assert result['no_offers']==1 and result['needs_review']==result['pending']==result['sent']==0


def test_empty_offers_send_as_availability_without_counting_as_price_quote():
    from test_market_availability import empty_body
    db=connection();row=empty_body()['preview']['captures'][0];put(db,row)
    paths=[]
    def transport(api,path,token,data=None):
        paths.append(path)
        if data is None:return {**info(),'capture_catalog_version':3,'availability_reporting_version':1}
        assert data['preview']['captures'][0]['buy_offer']is None
        return {'items':[{'status':'imported'}]}
    sender=Sender('https://example.test','fake','Deslumbra','America/Sao_Paulo',transport)
    sender.process(db);sender.process(db)
    assert paths.count('/market/collector/availability')==1 and '/market/captures'not in paths
    view=sender.summary(db)
    assert view['availability_sent']==1 and view['sent']==view['pending']==view['needs_review']==0
