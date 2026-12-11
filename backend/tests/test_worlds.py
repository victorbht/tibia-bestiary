import json
from test_online import online,headers
from app.services import worlds

def test_world_list_cached_and_requires_login(online,monkeypatch):
    monkeypatch.setattr(worlds,'_cached',None);monkeypatch.setattr(worlds,'_expires',0)
    calls=[]
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self):return json.dumps({'worlds':{'regular_worlds':[{'name':n}for n in worlds._snapshot['names']]}}).encode()
    def fetch(*args,**kwargs):calls.append(1);return Response()
    monkeypatch.setattr(worlds,'urlopen',fetch)
    assert online.get('/worlds').status_code==401
    first=online.get('/worlds',headers=headers()).json()
    assert 'Antica'in first['names'] and not first['stale']
    assert online.get('/worlds',headers=headers()).json()==first
    assert len(calls)==1

def test_world_list_keeps_snapshot_when_provider_fails(monkeypatch):
    monkeypatch.setattr(worlds,'_cached',None);monkeypatch.setattr(worlds,'_expires',0)
    def fail(*args,**kwargs):raise OSError('Unavailable')
    monkeypatch.setattr(worlds,'urlopen',fail)
    result=worlds.get_worlds()
    assert result['stale'] and result['names']==worlds._snapshot['names']
