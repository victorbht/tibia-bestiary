"""Private device subscriptions and durable per-device stamina delivery queue."""
import asyncio,base64,hashlib,hmac,json,logging,os,secrets
from datetime import datetime,timezone,timedelta
from urllib.parse import urlsplit
from sqlalchemy import delete,or_,text
from sqlmodel import Session,select
from app.models.stamina import CharacterStamina,PushDevice,StaminaDelivery,StaminaPushConfig
from app.models import Character,AccountDeletion
from app.services.character_stamina import utc
from app.services.online_auth import online_enabled
logger=logging.getLogger(__name__)

def valid_endpoint(endpoint):
    try:
        url=urlsplit(endpoint);host=url.hostname or ''
        return url.scheme=='https' and not url.username and not url.password and url.port in (None,443) and not url.fragment and (host in ('fcm.googleapis.com','updates.push.services.mozilla.com','web.push.apple.com')or host.endswith('.notify.windows.com'))
    except ValueError:return False

def ensure_config(session):
    config=session.get(StaminaPushConfig,1)
    if config:return config
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization
    key=ec.generate_private_key(ec.SECP256R1())
    private=base64.urlsafe_b64encode(key.private_bytes(serialization.Encoding.DER,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())).decode().rstrip('=')
    public=base64.urlsafe_b64encode(key.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)).decode().rstrip('=')
    values={'id':1,'public_key':public,'private_key':private,'dispatch_token':secrets.token_urlsafe(48),'public_origin':os.getenv('RENDER_EXTERNAL_URL',os.getenv('BESTIARY_PUBLIC_URL','')).rstrip('/'),'scheduler_ready':False}
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    insert=pg_insert if session.bind.dialect.name=='postgresql'else sqlite_insert
    session.execute(insert(StaminaPushConfig).values(**values).on_conflict_do_nothing(index_elements=['id']));session.commit()
    return session.get(StaminaPushConfig,1)

def configure_scheduler(engine):
    if not online_enabled():return
    with Session(engine)as session:
        config=ensure_config(session)
        origin=os.getenv('RENDER_EXTERNAL_URL',os.getenv('BESTIARY_PUBLIC_URL',config.public_origin)).rstrip('/')
        if origin!=config.public_origin:config.public_origin=origin;session.add(config);session.commit()
    if engine.dialect.name!='postgresql' or not origin.startswith('https://'):return
    try:
        with engine.begin()as connection:
            connection.execute(text("SET LOCAL lock_timeout = '5s'"))
            connection.execute(text("SELECT pg_advisory_xact_lock(846392)"))
            connection.execute(text('CREATE EXTENSION IF NOT EXISTS pg_cron WITH SCHEMA pg_catalog'))
            connection.execute(text('CREATE EXTENSION IF NOT EXISTS pg_net WITH SCHEMA extensions'))
            connection.execute(text('''CREATE OR REPLACE FUNCTION tracker.wake_stamina_delivery() RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
            DECLARE cfg tracker.staminapushconfig%ROWTYPE;
            BEGIN
              IF EXISTS(SELECT 1 FROM tracker.staminadelivery d JOIN tracker.characterstamina s ON s.character_id=d.character_id AND s.revision=d.revision
                        WHERE d.status IN ('pending','sending') AND d.next_attempt_at<=now() AND s.online_at IS NULL AND s.notifications_enabled) THEN
                SELECT * INTO cfg FROM tracker.staminapushconfig WHERE id=1;
                PERFORM net.http_post(url:=cfg.public_origin||'/internal/stamina/dispatch',headers:=jsonb_build_object('Content-Type','application/json','X-Stamina-Dispatch',cfg.dispatch_token),body:='{}'::jsonb,timeout_milliseconds:=120000);
              END IF;
            END $$'''))
            connection.execute(text('REVOKE ALL ON FUNCTION tracker.wake_stamina_delivery() FROM PUBLIC'))
            connection.execute(text("SELECT cron.schedule('tracker-stamina-push','* * * * *','SELECT tracker.wake_stamina_delivery()')"))
            connection.execute(text('UPDATE tracker.staminapushconfig SET scheduler_ready=true WHERE id=1'))
    except Exception:
        with Session(engine)as session:
            row=session.get(StaminaPushConfig,1);row.scheduler_ready=False;session.add(row);session.commit()
        logger.warning('Stamina background scheduling is unavailable; enable pg_cron and pg_net with database owner permissions.')

def queue_record(session,row,owner):
    session.execute(delete(StaminaDelivery).where(StaminaDelivery.character_id==row.character_id))
    if row.online_at or not row.notifications_enabled:return
    devices=session.exec(select(PushDevice).where(PushDevice.owner_id==owner)).all()
    for device in devices:session.add(StaminaDelivery(character_id=row.character_id,revision=row.revision,device_id=device.id,due_at=row.goal_due_at,next_attempt_at=row.goal_due_at))

def send_push(device,config,payload):
    from pywebpush import webpush
    import requests
    class NoRedirectSession(requests.Session):
        def request(self,*args,**kwargs):kwargs['allow_redirects']=False;return super().request(*args,**kwargs)
    if not valid_endpoint(device.endpoint):raise ValueError('Unsupported push endpoint')
    transport=NoRedirectSession();transport.trust_env=False
    email=os.getenv('BESTIARY_ADMIN_EMAILS','').split(',')[0].strip()
    subject='mailto:'+email if '@'in email else config.public_origin
    with transport:
        return webpush(subscription_info={'endpoint':device.endpoint,'keys':{'p256dh':device.p256dh,'auth':device.auth}},data=json.dumps(payload,ensure_ascii=False),vapid_private_key=config.private_key,vapid_claims={'sub':subject},ttl=3600,timeout=12,requests_session=transport)

def dispatch(engine,limit=25):
    sent=0
    for _ in range(limit):
        now=datetime.now(timezone.utc)
        with Session(engine)as session:
            query=select(StaminaDelivery).where(StaminaDelivery.status.in_(('pending','sending')),StaminaDelivery.next_attempt_at<=now).order_by(StaminaDelivery.next_attempt_at).limit(1)
            if engine.dialect.name=='postgresql':query=query.with_for_update(skip_locked=True)
            job=session.exec(query).first()
            if not job:break
            row=session.get(CharacterStamina,job.character_id);char=session.get(Character,job.character_id);device=session.get(PushDevice,job.device_id);config=session.get(StaminaPushConfig,1)
            if not row or not char or not device or not config or device.owner_id!=char.owner_id or session.get(AccountDeletion,char.owner_id) or row.revision!=job.revision or row.online_at or not row.notifications_enabled:
                job.status='cancelled';session.add(job);session.commit();continue
            job.status='sending';job.attempts+=1;job.next_attempt_at=now+timedelta(minutes=5);session.add(job);session.commit()
            # Recheck the revision immediately before sending, including after a previous lease.
            session.refresh(row)
            if row.online_at or row.revision!=job.revision:job.status='cancelled';session.add(job);session.commit();continue
            title=f'{char.name} · stamina {row.target_minutes//60:02d}:{row.target_minutes%60:02d}'
            payload={'title':title,'body':'A meta prevista foi atingida. Confira sua stamina antes de entrar no Tibia.','tag':f'stamina-{char.id}-{row.revision}','url':'/?stamina=1','kind':'stamina','character_id':char.id}
            try:
                send_push(device,config,payload);job.status='sent';job.delivered_at=datetime.now(timezone.utc);sent+=1
            except Exception as error:
                response=getattr(error,'response',None);code=getattr(response,'status_code',None)
                if code in (404,410):
                    session.execute(delete(StaminaDelivery).where(StaminaDelivery.device_id==device.id));session.delete(device);session.commit();continue
                job.status='failed'if job.attempts>=5 or code is not None and 400<=code<500 and code!=429 else'pending'
                job.next_attempt_at=now+timedelta(minutes=min(60,2**job.attempts))
                # Never log subscription endpoints, keys, payloads or provider bodies.
                logger.warning('Stamina notification delivery deferred or failed')
            session.add(job);session.commit()
    return sent

async def delivery_worker(engine):
    while True:
        try:await asyncio.to_thread(dispatch,engine)
        except Exception:logger.warning('Stamina notification queue will be retried')
        await asyncio.sleep(30)
