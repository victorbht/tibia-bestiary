import json,re,time
from pathlib import Path
from datetime import datetime,timezone
from threading import Lock
from urllib.request import Request,urlopen
from fastapi import APIRouter

router=APIRouter(tags=['worlds'])
_snapshot=json.loads((Path(__file__).resolve().parents[1]/'data/worlds.json').read_text())
_cached=None
_expires=0
_lock=Lock()

@router.get('/worlds')
def get_worlds():
    global _cached,_expires
    with _lock:
        if _cached is not None and time.monotonic()<_expires:return _cached
        try:
            with urlopen(Request(_snapshot['source'],headers={'User-Agent':'TibiaTracker/1.0'}),timeout=5)as response:data=json.load(response)
            names=sorted({w['name']for w in data['worlds']['regular_worlds']})
            if len(names)<10 or any(not re.fullmatch(r'[A-Za-z]+',n)for n in names):raise ValueError('Lista inválida')
            _cached={'names':names,'source':_snapshot['source'],'checked_at':datetime.now(timezone.utc).isoformat(),'stale':False};_expires=time.monotonic()+21600
        except (OSError,ValueError,KeyError,TypeError):
            _cached={**(_cached or _snapshot),'stale':True};_expires=time.monotonic()+600
        return _cached
