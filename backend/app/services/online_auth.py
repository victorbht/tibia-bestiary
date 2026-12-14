import os
import httpx
from fastapi import Depends, HTTPException, Request
from sqlmodel import Session, select
from app.database import get_session
from app.models import Character, GuildMember, AccountDeletion


def online_enabled():
    return os.getenv("BESTIARY_ONLINE") == "1"


def provider_request(method, path, *, token=None, payload=None, admin=False, allow_not_found=False):
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY" if admin else "SUPABASE_ANON_KEY", "")
    url = os.environ.get("SUPABASE_URL", "")
    if not key or not url.startswith("https://"):
        raise HTTPException(503, "Autenticação online não configurada.")
    try:
        response = httpx.request(method, url.rstrip("/") + "/auth/v1/" + path,
            headers={"apikey": key, "Authorization": "Bearer " + (token or key)}, json=payload, timeout=15)
    except httpx.HTTPError:
        raise HTTPException(503, "Serviço de autenticação indisponível.")
    if allow_not_found and admin and method == "DELETE" and path.startswith("admin/users/") and response.status_code == 404:
        return {}
    if response.status_code >= 400:
        raise HTTPException(401 if not admin else 400, "Não foi possível autenticar ou enviar o convite.")
    return response.json() if response.content else {}


def admin_email(email):
    return email in {value.strip().casefold() for value in os.getenv("BESTIARY_ADMIN_EMAILS", "").split(",") if value.strip()}


def authorize(request: Request, db: Session = Depends(get_session)):
    request.state.owner_id = None
    request.state.is_admin = False
    if not online_enabled():
        return
    if request.url.path in ("/health", "/online/config", "/internal/stamina/dispatch") or "/item-sprites/" in request.url.path:
        return
    if request.url.path in ("/market/captures", "/market/captures/check", "/market/collector", "/market/collector/runs", "/market/collector/discards", "/market/collector/availability"):
        from app.services.market_collectors import authenticate
        authenticate(request, db)
        return
    bearer = request.headers.get("authorization", "")
    if not bearer.startswith("Bearer "):
        raise HTTPException(401, "Entre na sua conta.")
    user = provider_request("GET", "user", token=bearer[7:])
    email = str(user.get("email", "")).casefold()
    if not user.get("id") or not user.get("email_confirmed_at"):
        raise HTTPException(403, "Confirme seu e-mail.")
    is_admin = admin_email(email)
    session = Session(db.bind)
    try:
        if session.get(AccountDeletion, user["id"]) is not None:
            raise HTTPException(403, "Esta conta está em exclusão definitiva.")
        member = session.exec(select(GuildMember).where(GuildMember.email == email)).first()
        if not is_admin and (member is None or not member.active):
            raise HTTPException(403, "Acesso restrito aos membros convidados da guild.")
        request.state.owner_id = user["id"]
        request.state.email = email
        request.state.is_admin = is_admin
        if request.url.path.startswith("/admin/") and not is_admin:
            raise HTTPException(403, "Acesso de administrador necessário.")
        character_id = request.path_params.get("character_id")
        if character_id is not None:
            character = session.get(Character, int(character_id))
            if character is None or character.owner_id != user["id"]:
                raise HTTPException(404, "Personagem não encontrado.")
    finally:
        session.close()
