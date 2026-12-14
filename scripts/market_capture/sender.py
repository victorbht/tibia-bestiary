"""Durable, retryable system quote delivery; uncertain readings never auto-approve."""
import json
import time
from datetime import datetime,timezone
from urllib.error import HTTPError,URLError
from urllib.request import Request,build_opener,HTTPRedirectHandler
from credentials import origin
from progress import emit


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


class APIError(Exception):
    def __init__(self,status,detail=None):self.status=status;self.detail=detail;super().__init__(f'Falha na API ({status or "conexão"}).')


def request_json(api,path,token,body=None):
    request=Request(origin(api)+path,method='GET'if body is None else'POST',data=None if body is None else json.dumps(body).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'TibiaTracker-Collector/1.0'})
    try:
        with build_opener(NoRedirect()).open(request,timeout=15)as response:raw=response.read(1_000_001)
        if len(raw)>1_000_000:raise APIError(502)
        result=json.loads(raw)
        if not isinstance(result,dict):raise APIError(502)
        return result
    except HTTPError as error:
        try:detail=json.loads(error.read(100_000)).get('detail')
        except (ValueError,AttributeError):detail=None
        raise APIError(error.code,detail)from None
    except (URLError,TimeoutError,OSError,ValueError):raise APIError(0)from None


class Sender:
    def __init__(self,api,token,world,zone,transport=request_json,clock=time.time):
        self.api=origin(api);self.token=token;self.world=world;self.zone=zone;self.transport=transport;self.clock=clock
        self.availability_version=0;self.catalog_version=1;self.ready=False;self.disabled=False;self.retry_at=0;self.message='Conectando ao coletor…'
    def prepare(self,db):
        db.execute('CREATE TABLE IF NOT EXISTS upload_context(api TEXT NOT NULL)')
        old=db.execute('SELECT api FROM upload_context').fetchone()
        if old and old[0]!=self.api:raise ValueError('Esta pasta de envio pertence a outra API. Use outra saída.')
        if not old:db.execute('INSERT INTO upload_context VALUES(?)',(self.api,))
        db.execute('CREATE TABLE IF NOT EXISTS deliveries(hash TEXT PRIMARY KEY,status TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,next_retry REAL NOT NULL DEFAULT 0,http_status INTEGER)')
        db.commit()
    def process(self,db,limit=3):
        self.prepare(db)
        if self.disabled or self.clock()<self.retry_at:return
        if not self.ready:
            try:
                info=self.transport(self.api,'/market/collector',self.token)
                if info.get('timestamp_precision_seconds')!=600 or info.get('source')!='system_capture':
                    self.disabled=True;self.message='Servidor ainda não confirmou a política de horários aproximados. Envio bloqueado.';return
                if self.world.casefold()not in {w.casefold()for w in info.get('worlds',[])}:
                    self.disabled=True;self.message='Credencial sem acesso a este mundo. Reconfigure o coletor.';return
                self.catalog_version=info.get('capture_catalog_version',1);self.availability_version=info.get('availability_reporting_version',0)
                self.ready=True;self.message='Envio automático ativo · horários públicos aproximados.'
            except APIError as e:
                if e.status in (401,403):self.disabled=True;self.message='Credencial inválida, expirada ou revogada. Reconfigure pela opção 5.'
                else:self.retry_at=self.clock()+30;self.message='API indisponível. Nova tentativa em 30 segundos.'
                return
        rows=db.execute('SELECT c.hash,c.payload,d.attempts FROM captures c LEFT JOIN deliveries d ON d.hash=c.hash WHERE d.hash IS NULL OR (d.status="retry" AND d.next_retry<=?) ORDER BY c.rowid',(self.clock(),)).fetchall()
        processed=0
        for digest,raw,attempts in rows:
            capture=json.loads(raw)
            empty=capture.get('status')=='no_offers'
            if capture.get('status')not in ('read','no_offers'):continue
            if empty and(self.availability_version<1 or not capture.get('empty_sides')):continue
            if str(capture.get('name','')).endswith(' Scroll') and self.catalog_version<3:
                self.disabled=True;self.message='Servidor ainda não habilitou os scrolls. Atualize e reinicie o leitor.';break
            if capture.get('name')not in ('Tibia Coin','Gold Token','Silver Token')and self.catalog_version<2:
                self.disabled=True;self.message='Servidor ainda não habilitou materiais de weekly/imbuement. Atualize e reinicie o leitor.';break
            if processed>=limit:break
            processed+=1
            preview={'format':'tibia-market-capture-preview','version':1,'preview_only':True,'world':self.world,'timezone':self.zone,'generated_at':datetime.now(timezone.utc).isoformat(),'captures':[capture]}
            status='retry';code=None;retry=0;attempts=(attempts or 0)+1
            try:
                result=self.transport(self.api,'/market/collector/availability'if empty else'/market/captures',self.token,{'preview':preview,'confirmed':True,'confirm_unusual':False})
                entries=result.get('items')
                if not isinstance(entries,list)or len(entries)!=1 or not isinstance(entries[0],dict):raise APIError(502)
                state=entries[0].get('status')
                if state=='imported':status='availability_sent'if empty else'sent'
                elif state in ('duplicate','duplicate_in_batch'):status='availability_sent'if empty else'duplicate'
                elif state=='previously_deleted':status='withdrawn'
                else:status='needs_review'
                code=200
            except APIError as e:
                code=e.status
                if e.status in (401,403):
                    self.disabled=True;self.message='Envio interrompido: credencial expirada, revogada ou sem autorização.'
                    retry=self.clock()+30
                elif e.status==409:status='needs_price_review'if isinstance(e.detail,dict)and e.detail.get('code')=='capture_price_review_required'else'conflict'
                elif e.status in (400,404,422):status='invalid'
                else:retry=self.clock()+min(300,15*2**min(attempts-1,5));self.message='Falha de conexão. Envio pendente; nova tentativa automática.'
            db.execute('INSERT INTO deliveries(hash,status,attempts,next_retry,http_status) VALUES(?,?,?,?,?) ON CONFLICT(hash) DO UPDATE SET status=excluded.status,attempts=excluded.attempts,next_retry=excluded.next_retry,http_status=excluded.http_status',(digest,status,attempts,retry,code));db.commit()
            emit('delivery',name=capture.get('name'),hash=digest,state=status)
            print(f'Envio · {capture.get("name","Item")} · {status}',flush=True)
            if self.disabled:break
    def summary(self,db):
        self.prepare(db)
        rows=[(json.loads(p),status)for p,status in db.execute('SELECT c.payload,d.status FROM captures c LEFT JOIN deliveries d ON d.hash=c.hash WHERE d.status IS NULL OR d.status!="discarded"')]
        counts={}
        for _,status in rows:counts[status]=counts.get(status,0)+1
        review_states=('needs_price_review','conflict','invalid','needs_review')
        price_pending=sum(r.get('status')=='read'and status not in ('sent','duplicate','withdrawn',*review_states)for r,status in rows)
        availability_pending=sum(r.get('status')=='no_offers'and bool(r.get('empty_sides'))and status not in ('availability_sent','withdrawn',*review_states)for r,status in rows)if self.availability_version else 0
        review=sum(r.get('status')not in ('read','no_offers')or status in review_states for r,status in rows)
        return {'enabled':True,'message':self.message,'sent':counts.get('sent',0),'duplicates':counts.get('duplicate',0),'availability_sent':counts.get('availability_sent',0),'pending':price_pending+availability_pending,'no_offers':sum(r.get('status')=='no_offers'for r,_ in rows),'needs_review':review,'disabled':self.disabled}
