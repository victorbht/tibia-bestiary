import base64,hashlib,hmac
from datetime import datetime,timezone,timedelta
from fastapi import APIRouter,Depends,HTTPException,Request,Header
from pydantic import BaseModel,Field,StrictInt,StrictBool,field_validator
from sqlalchemy import delete
from sqlmodel import Session,select
from app.database import get_session,begin_character_write,engine
from app.models import Character
from app.models.stamina import CharacterStamina,PushDevice,StaminaDelivery,StaminaPushConfig
from app.services.character_stamina import utc,recovery_minutes,payload
from app.services.stamina_push import ensure_config,queue_record,valid_endpoint,dispatch
from app.services.online_auth import online_enabled
router=APIRouter(tags=['stamina'])
class StaminaInput(BaseModel):
    minutes:StrictInt=Field(ge=0,le=2520)
    logout_at:datetime
    target_minutes:StrictInt=Field(default=2520,ge=1,le=2520)
    delay_minutes:StrictInt=Field(default=10,ge=0,le=1440)
    notifications_enabled:StrictBool=False
    revision:StrictInt=Field(default=0,ge=0)
    @field_validator('logout_at')
    @classmethod
    def valid_time(cls,value):
        now=datetime.now(timezone.utc)
        if value.tzinfo is None or utc(value)>now+timedelta(minutes=1) or utc(value)<now-timedelta(days=30):raise ValueError('Informe o horário de deslog nos últimos 30 dias, com fuso, sem data futura.')
        return utc(value)
class RevisionInput(BaseModel):revision:StrictInt=Field(ge=1)
def character(session,cid):
    row=session.get(Character,cid)
    if not row:raise HTTPException(404,'Personagem não encontrado.')
    return row
@router.get('/characters/{character_id}/stamina')
def get_stamina(character_id:int,session:Session=Depends(get_session)):
    character(session,character_id);return payload(session.get(CharacterStamina,character_id))
@router.put('/characters/{character_id}/stamina')
def save_stamina(character_id:int,data:StaminaInput,session:Session=Depends(get_session)):
    begin_character_write(session);char=character(session,character_id);old=session.get(CharacterStamina,character_id)
    if data.revision!=(old.revision if old else 0):raise HTTPException(409,'A stamina foi alterada em outra tela. Atualize antes de salvar.')
    if data.notifications_enabled:
        config=session.get(StaminaPushConfig,1)
        if not online_enabled() or not config or not config.scheduler_ready:raise HTTPException(422,'As notificações em segundo plano ainda não estão disponíveis no servidor.')
        if data.target_minutes<=data.minutes:raise HTTPException(422,'A meta já foi atingida. Escolha uma meta maior para receber o aviso.')
        if not session.exec(select(PushDevice.id).where(PushDevice.owner_id==char.owner_id)).first():raise HTTPException(422,'Autorize as notificações neste dispositivo antes de ativar o aviso.')
    due=lambda target:data.logout_at+timedelta(minutes=recovery_minutes(data.minutes,target,data.delay_minutes))
    values=dict(initial_minutes=data.minutes,logout_at=data.logout_at,target_minutes=data.target_minutes,delay_minutes=data.delay_minutes,goal_due_at=due(data.target_minutes),full_due_at=due(2520),online_at=None,notifications_enabled=data.notifications_enabled,revision=(old.revision if old else 0)+1)
    row=old or CharacterStamina(character_id=character_id,**values)
    if old:
        for key,value in values.items():setattr(row,key,value)
    session.add(row);session.flush();queue_record(session,row,char.owner_id);session.commit();session.refresh(row);return payload(row)
@router.post('/characters/{character_id}/stamina/login')
def mark_online(character_id:int,data:RevisionInput,session:Session=Depends(get_session)):
    begin_character_write(session);character(session,character_id);row=session.get(CharacterStamina,character_id)
    if not row:raise HTTPException(404,'Registre a stamina ao deslogar primeiro.')
    if row.revision!=data.revision:raise HTTPException(409,'O registro mudou. Atualize antes de continuar.')
    row.online_at=row.online_at or datetime.now(timezone.utc);row.notifications_enabled=False;row.revision+=1
    session.execute(delete(StaminaDelivery).where(StaminaDelivery.character_id==character_id));session.add(row);session.commit();session.refresh(row);return payload(row)

def owner(request):
    if not online_enabled() or not request.state.owner_id:raise HTTPException(403,'Entre no serviço online para ativar notificações.')
    return request.state.owner_id
@router.get('/online/push/config')
def push_config(request:Request,session:Session=Depends(get_session)):
    user=owner(request);config=ensure_config(session)
    return {'public_key':config.public_key,'scheduler_ready':config.scheduler_ready,'device_ids':list(session.exec(select(PushDevice.id).where(PushDevice.owner_id==user)).all())}
class PushKeys(BaseModel):
    p256dh:str=Field(min_length=80,max_length=100)
    auth:str=Field(min_length=20,max_length=30)
class DeviceInput(BaseModel):
    endpoint:str=Field(min_length=10,max_length=2048)
    keys:PushKeys
    @field_validator('endpoint')
    @classmethod
    def safe_endpoint(cls,value):
        if not valid_endpoint(value):raise ValueError('Este provedor de notificações não é suportado.')
        return value
@router.post('/online/push/devices')
def register_device(data:DeviceInput,request:Request,session:Session=Depends(get_session)):
    user=owner(request)
    try:
        p=base64.urlsafe_b64decode(data.keys.p256dh+'='*(-len(data.keys.p256dh)%4));a=base64.urlsafe_b64decode(data.keys.auth+'='*(-len(data.keys.auth)%4))
        from cryptography.hazmat.primitives.asymmetric import ec
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),p)
        if len(a)!=16:raise ValueError()
    except Exception:raise HTTPException(422,'Inscrição de notificações inválida.')
    begin_character_write(session);key=hashlib.sha256(data.endpoint.encode()).hexdigest();device=session.exec(select(PushDevice).where(PushDevice.endpoint_hash==key)).first()
    if device and (device.owner_id!=user or device.auth!=data.keys.auth):raise HTTPException(409,'Remova a inscrição antiga deste navegador antes de ativar outra conta.')
    if not device:
        device=PushDevice(owner_id=user,endpoint_hash=key,endpoint=data.endpoint,p256dh=data.keys.p256dh,auth=data.keys.auth);session.add(device);session.flush()
    # Newly authorized devices also receive the owner's existing future reminders.
    for row in session.exec(select(CharacterStamina).join(Character,Character.id==CharacterStamina.character_id).where(Character.owner_id==user,CharacterStamina.online_at.is_(None),CharacterStamina.notifications_enabled==True)).all():
        exists=session.exec(select(StaminaDelivery.id).where(StaminaDelivery.character_id==row.character_id,StaminaDelivery.revision==row.revision,StaminaDelivery.device_id==device.id)).first()
        if not exists:session.add(StaminaDelivery(character_id=row.character_id,revision=row.revision,device_id=device.id,due_at=row.goal_due_at,next_attempt_at=row.goal_due_at))
    session.commit();session.refresh(device);return {'id':device.id}
@router.delete('/online/push/devices/{device_id}')
def remove_device(device_id:int,request:Request,session:Session=Depends(get_session)):
    user=owner(request);begin_character_write(session);device=session.get(PushDevice,device_id)
    if not device or device.owner_id!=user:raise HTTPException(404,'Dispositivo não encontrado.')
    session.execute(delete(StaminaDelivery).where(StaminaDelivery.device_id==device.id));session.delete(device);session.commit();return {'removed':True}
@router.post('/internal/stamina/dispatch')
def dispatch_due(x_stamina_dispatch:str=Header(default=''),session:Session=Depends(get_session)):
    config=session.get(StaminaPushConfig,1)
    if not online_enabled()or not config or not hmac.compare_digest(x_stamina_dispatch,config.dispatch_token):raise HTTPException(401,'Não autorizado.')
    session.rollback();return {'sent':dispatch(engine)}
