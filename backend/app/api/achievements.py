from fastapi import APIRouter, Depends, Request
from sqlmodel import Session
from app.api.online import require_online
from app.database import get_session
from app.services.achievements import build_achievements

router = APIRouter(prefix="/online/achievements", tags=["achievements"])


@router.get("")
def achievements(request: Request, session: Session = Depends(get_session)):
    require_online()
    return build_achievements(session, request.state.owner_id)
