import json
from typing import Literal
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool, StrictInt
from sqlmodel import Session, select
from app.api.online import require_online
from app.database import begin_character_write, get_session
from app.models import Character, WorldBoardReport, WorldBoardConfirmation, AccountDeletion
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
def read_board(world:str, request:Request, response:Response, character_id:int|None=None, session:Session=Depends(get_session)):
    require_online();response.headers['Cache-Control']='no-store'
    now=datetime.now(timezone.utc)
    result=board_payload(session,world_name(world),now,request.state.is_admin,request.state.owner_id)
    result['opportunities']=None
    if character_id is not None:
        char,_=contributor(session,request,character_id)
        from app.services.world_board_opportunities import opportunities
        result['opportunities']=opportunities(session,char,result['latest'],now)
    return result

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
    last=session.exec(select(WorldBoardReport).where(WorldBoardReport.owner_id==request.state.owner_id,~WorldBoardReport.entries_json.contains('"stage-'))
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


class ConfirmationInput(BaseModel):
    model_config={'extra':'forbid'}
    character_id:int
    observed_at:datetime
    share_author:StrictBool


@router.post('/{report_id}/confirmation')
def confirm_report(report_id:int,payload:ConfirmationInput,request:Request,session:Session=Depends(get_session)):
    require_online()
    if payload.share_author is not True:raise HTTPException(422,'Confirme que verificou no jogo e autoriza exibir o nome do personagem.')
    begin_character_write(session)
    char,world=contributor(session,request,payload.character_id)
    report=session.get(WorldBoardReport,report_id)
    if not report or report.world!=world:raise HTTPException(404,'Consulta não encontrada neste mundo.')
    if report.owner_id==request.state.owner_id:raise HTTPException(409,'Você não pode confirmar a própria consulta, mesmo usando outro personagem.')
    from app.services.world_board import period,utc
    now=datetime.now(timezone.utc)
    if report.withdrawn or report.game_date!=period(now)[0]:raise HTTPException(409,'Esta consulta foi retirada ou já expirou. Atualize o World Board.')
    latest=session.exec(select(WorldBoardReport).where(WorldBoardReport.world==world,WorldBoardReport.withdrawn==False)
        .order_by(WorldBoardReport.observed_at.desc(),WorldBoardReport.created_at.desc(),WorldBoardReport.id.desc()).limit(1)).first()
    if not latest or latest.id!=report.id:raise HTTPException(409,'Há uma consulta mais recente. Atualize o World Board antes de confirmar.')
    when=payload.observed_at
    if when.tzinfo is None or when>now+timedelta(minutes=1) or when<utc(report.observed_at) or period(when)[0]!=report.game_date:
        raise HTTPException(422,'Informe uma verificação no jogo posterior à consulta, no dia de jogo atual, com fuso e sem data futura.')
    import hashlib
    key=hashlib.sha256(f'world-board-confirmation:{report_id}:{request.state.owner_id}'.encode()).hexdigest()
    existing=session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.fingerprint==key)).first()
    if existing and not existing.revoked:return {'duplicate':True,'message':'Sua confirmação já está registrada. O horário original foi preservado.'}
    vote=existing or WorldBoardConfirmation(report_id=report.id,owner_id=request.state.owner_id,fingerprint=key,author_name=char.name,observed_at=when)
    vote.character_id=char.id;vote.author_name=char.name;vote.observed_at=when;vote.revoked=False
    session.add(vote);session.commit()
    return {'duplicate':False,'message':'Confirmação registrada. Obrigado por ajudar a comunidade.'}


@router.delete('/{report_id}/confirmation')
def revoke_confirmation(report_id:int,request:Request,session:Session=Depends(get_session)):
    require_online();begin_character_write(session)
    vote=session.exec(select(WorldBoardConfirmation).where(WorldBoardConfirmation.report_id==report_id,WorldBoardConfirmation.owner_id==request.state.owner_id)).first()
    if not vote:raise HTTPException(404,'Você não tem confirmação neste registro.')
    vote.revoked=True;session.add(vote);session.commit()
    return {'message':'Sua confirmação foi retirada.'}

class StageInput(BaseModel):
    model_config={'extra':'forbid'}
    character_id:int
    world:str
    change:Literal['hive','fiehonja']
    stage:StrictInt=Field(ge=1,le=3)
    observed_at:datetime
    share_author:StrictBool

@router.post('/stages')
def publish_stage(payload:StageInput,request:Request,session:Session=Depends(get_session)):
    from app.services.world_board import period,utc,CATALOG
    begin_character_write(session)
    char,world=contributor(session,request,payload.character_id)
    if not payload.share_author:raise HTTPException(422,'Confirme a publicação do personagem e horário.')
    if world_name(payload.world)!=world:raise HTTPException(409,'Selecione um personagem do mundo observado.')
    now=datetime.now(timezone.utc)
    if payload.observed_at.tzinfo is None or not now-timedelta(days=7)<=utc(payload.observed_at)<=now+timedelta(minutes=1):raise HTTPException(422,'Use uma observação real dos últimos sete dias com fuso horário.')
    key=f'stage-{payload.change}-{payload.stage}';day=period(payload.observed_at)[0]
    mark=fingerprint(request.state.owner_id,world,day,[CATALOG[key]])
    existing=session.exec(select(WorldBoardReport).where(WorldBoardReport.fingerprint==mark)).first()
    if existing:return {'duplicate':True,'report_id':existing.id}
    last=session.exec(select(WorldBoardReport).where(WorldBoardReport.owner_id==request.state.owner_id,WorldBoardReport.entries_json.contains(f'"stage-{payload.change}-')).order_by(WorldBoardReport.created_at.desc()).limit(1)).first()
    if last and (now-utc(last.created_at)).total_seconds()<60:raise HTTPException(429,'Aguarde um minuto entre contribuições.')
    report=WorldBoardReport(world=world,owner_id=request.state.owner_id,character_id=char.id,author_name=char.name,observed_at=payload.observed_at,game_date=day,entries_json=json.dumps([key]),fingerprint=mark,reward_eligible=False)
    session.add(report);session.commit();session.refresh(report)
    return {'duplicate':False,'report_id':report.id}
