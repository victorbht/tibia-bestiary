"""Private local session reports and durable, sanitized online reporting."""
import copy
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
import uuid
from credentials import CONFIG,load_token
from sender import request_json,APIError
from world_context import paths_for

REPORTS=CONFIG.parent/'console-runs'
STATES=('pending','captured','sent','duplicate','needs_review','failed','discarded','no_offers')
ISSUES={'selection':'Nome do item não confirmado','reading':'Leitura precisa de revisão','price':'Preço precisa de revisão','connection':'Aguardando envio','storage':'Espaço insuficiente','interrupted':'Interrompido','capture':'Consulta não concluída','authorization':'Verifique a autorização','unknown':'Consulte os detalhes'}


def save_job(job):
    REPORTS.mkdir(parents=True,exist_ok=True,mode=0o700)
    destination=REPORTS/(job['run_key']+'.json');temp=destination.with_suffix('.part')
    with temp.open('w')as stream:os.chmod(temp,0o600);json.dump(job,stream,ensure_ascii=False,indent=2)
    temp.replace(destination)
    return destination


def new_job(world,group,reportable=True):
    job={'run_key':uuid.uuid4().hex,'world':world,'group':group,'status':'running','sequence':1,'items':[],'local_order':time.time(),'synced_sequence':0,'pid':os.getpid(),'reportable':reportable}
    save_job(job);return job


def recent_jobs(world=None):
    rows=[]
    for path in REPORTS.glob('*.json')if REPORTS.exists()else[]:
        try:
            value=json.loads(path.read_text())
            if world is None or value.get('world','').casefold()==world.casefold():rows.append(value)
        except (OSError,ValueError):continue
    return sorted(rows,key=lambda r:r.get('local_order',0),reverse=True)


def reconcile(job):
    path=paths_for(job['world'])[1]/'watch.db'
    if not path.exists():return
    try:
        with sqlite3.connect(f'file:{path}?mode=ro',uri=True,timeout=2)as db:
            tables={r[0]for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for item in job['items']:
                digest=item.get('capture_hash')
                if not digest:continue
                row=db.execute('SELECT payload FROM captures WHERE hash=?',(digest,)).fetchone()
                delivery=db.execute('SELECT status FROM deliveries WHERE hash=?',(digest,)).fetchone()if'deliveries'in tables else None
                if delivery:
                    state=delivery[0]
                    if state=='availability_sent':item.update(state='no_offers',issue=None);continue
                    if state=='discarded':item.update(state='discarded',issue=None);continue
                    if state in ('sent','duplicate','withdrawn'):item.update(state='duplicate'if state!='sent'else'sent',issue=None);continue
                    if state in ('needs_price_review','needs_review','invalid','conflict'):item.update(state='needs_review',issue='price'if state=='needs_price_review'else'reading');continue
                if row and json.loads(row[0]).get('status')=='no_offers':item.update(state='no_offers',issue=None);continue
                if row and json.loads(row[0]).get('status')!='read':item.update(state='needs_review',issue='reading')
                elif item['state']not in ('sent','duplicate'):item.update(state='captured',issue='connection')
    except (sqlite3.Error,OSError,ValueError):return


def payload(job):
    return {k:job[k]for k in ('run_key','world','group','status','sequence')}|{'items':[{k:i[k]for k in ('name','state','issue')if k in i}for i in job['items']]}


class Publisher:
    def __init__(self,api,world):
        self.api=api;self.world=world;self.pending=None;self.lock=threading.Lock();self.wake=threading.Event();self.stop=threading.Event();self.thread=threading.Thread(target=self.work,daemon=True);self.thread.start()
    def update(self,job):
        with self.lock:self.pending=copy.deepcopy(job)
        self.wake.set()
    def work(self):
        token=None;last=0
        while not self.stop.is_set()or self.pending:
            self.wake.wait(1);self.wake.clear()
            if not self.stop.is_set()and time.monotonic()-last<8:continue
            with self.lock:job=self.pending;self.pending=None
            if not job:continue
            last=time.monotonic()
            try:
                token=token or load_token(self.api)
                response=request_json(self.api,'/market/collector/runs',token,payload(job))
                if response.get('saved')is not True:continue
                # Keep local newer snapshots; never overwrite progress from the UI loop.
                ack=REPORTS/(job['run_key']+'.ack');ack.write_text(str(job['sequence']));os.chmod(ack,0o600)
            except (APIError,OSError,ValueError):pass
    def close(self):
        self.stop.set();self.wake.set();self.thread.join(timeout=20)


def flush_reports(api,world):
    token=load_token(api);sent=0
    for job in reversed(recent_jobs(world)[:100]):
        if not job.get('reportable',True):continue
        if job['status']=='running':
            try:
                pid=job.get('pid')
                if type(pid)is not int or pid<=0:raise ValueError('Missing owner process')
                os.kill(pid,0)
            except (OSError,ValueError):job['status']='interrupted';job['sequence']+=1
        before=json.dumps(job['items'],sort_keys=True);reconcile(job)
        if before!=json.dumps(job['items'],sort_keys=True):job['sequence']+=1
        if job['status']!='running':
            job['status']='completed'if job['items']and all(i['state']in ('sent','duplicate','no_offers')for i in job['items'])else'interrupted'if job['status']=='interrupted'else'partial'
        ack=REPORTS/(job['run_key']+'.ack')
        synced=int(ack.read_text())if ack.exists()else 0
        if synced>=job['sequence']:continue
        save_job(job)
        try:
            response=request_json(api,'/market/collector/runs',token,payload(job))
            if response.get('saved')is not True:continue
        except APIError:continue
        ack.write_text(str(job['sequence']));os.chmod(ack,0o600);sent+=1
    return sent
