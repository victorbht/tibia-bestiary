import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool
from sqlmodel import Session, select
from app.api.online import require_online
from app.database import begin_character_write, get_session
from app.models import Character, WorldBoardReport, AccountDeletion
from app.services.world_board import prepare, world_name, board_payload, fingerprint

router=APIRouter(prefix='/online/world-board',tags=['world-board'])

class BoardInput(BaseModel):
    model_config={'extra':'forbid'}
    character_id:int
    text:str=Field(min_length=10,max_length=20000)
    observed_at:datetime

class PublishInput(BoardInput):
    world:str=Field(min_length=2,max_length=40)
    share_author:StrictBool

class ModerationInput(BaseModel):
    model_config={'extra':'forbid'}
    reason:str=Field(min_length=5,max_length=250)


def contributor(session,request,cid):
    require_online()
    if session.get(AccountDeletion,request.state.owner_id) is not None:
        raise HTTPException(403,'Esta conta está em exclusão definitiva.')
    char=session.get(Character,cid)
    if not char or char.owner_id != request.state.owner_id:
        raise HTTPException(404,'Personagem não encontrado.')
    if not char.world:
        raise HTTPException(422,'Cadastre o mundo do personagem antes de contribuir.')
    return char,world_name(char.world)

@router.get('')
def read_board(world:str, request:Request, response:Response, session:Session=Depends(get_session)):
    require_online();response.headers['Cache-Control']='no-store'
    return board_payload(session,world_name(world),datetime.now(timezone.utc),request.state.is_admin)

@router.post('/preview')
def preview(payload:BoardInput,request:Request,session:Session=Depends(get_session)):
    char,world=contributor(session,request,payload.character_id)
    return {**prepare(payload.text,payload.observed_at,datetime.now(timezone.utc)), 'world':world,'author_name':char.name}

@router.post('')
def publish(payload:PublishInput,request:Request,session:Session=Depends(get_session)):
    require_online()
    if payload.share_author is not True:
        raise HTTPException(422,'Confirme a publicação do nome do personagem na comunidade.')
    begin_character_write(session)
    char,world=contributor(session,request,payload.character_id)
    if world_name(payload.world)!=world:
        raise HTTPException(409,'O mundo do personagem mudou. Gere uma nova prévia antes de publicar.')
    now=datetime.now(timezone.utc);data=prepare(payload.text,payload.observed_at,now)
    key=fingerprint(request.state.owner_id,world,data['game_date'],data['entries'])
    existing=session.exec(select(WorldBoardReport).where(WorldBoardReport.fingerprint==key)).first()
    if existing:
        return {'duplicate':True,'report_id':existing.id,'withdrawn':existing.withdrawn,
                'message':'Este conteúdo já foi enviado por você neste dia de jogo. O horário original foi preservado.'}
    # Serialised with other writes; identical retries and rapid submissions cannot farm contributions.
    from app.services.world_board import utc
    last=session.exec(select(WorldBoardReport).where(WorldBoardReport.owner_id==request.state.owner_id)
        .order_by(WorldBoardReport.created_at.desc()).limit(1)).first()
    if last and (now-utc(last.created_at)).total_seconds()<60:
        raise HTTPException(429,'Aguarde um minuto antes de enviar outra consulta.')
    report=WorldBoardReport(world=world,owner_id=request.state.owner_id,character_id=char.id,author_name=char.name,
        observed_at=payload.observed_at,game_date=data['game_date'],entries_json=json.dumps([e['id'] for e in data['entries']]),
        fingerprint=key,reward_eligible=data['current'])
    session.add(report);session.commit();session.refresh(report)
    return {'duplicate':False,'report_id':report.id,'message':'Consulta compartilhada com a comunidade deste mundo.'}

@router.post('/{report_id}/withdraw')
def withdraw(report_id:int,payload:ModerationInput,request:Request,session:Session=Depends(get_session)):
    require_online()
    if not request.state.is_admin:
        raise HTTPException(403,'Apenas administradores podem retirar registros.')
    begin_character_write(session)
    report=session.get(WorldBoardReport,report_id)
    if not report:raise HTTPException(404,'Registro não encontrado.')
    report.withdrawn=True;report.moderation_reason=payload.reason.strip();session.add(report);session.commit()
    return {'withdrawn':True}
