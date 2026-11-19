from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import URLError

from bs4 import BeautifulSoup
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.database import get_session
from app.models import Character
from app.services.bestiary_service import build_bestiary_rows
from app.services.hunt_service import normalize_name

router = APIRouter()


class ComparisonInput(BaseModel):
    url: str
    html: str = Field(default="", max_length=8_000_000)


@router.post("/characters/{character_id}/bazaar/compare")
def compare(character_id: int, payload: ComparisonInput, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(404, "Personagem não encontrado")
    parsed = urlparse(payload.url)
    auction = parse_qs(parsed.query).get("auctionid", [""])[0]
    if parsed.scheme != "https" or parsed.hostname not in ("www.tibia.com", "tibia.com") or not auction.isdigit():
        raise HTTPException(400, "Informe um link HTTPS de leilão do Tibia.com")
    url = f"https://www.tibia.com/charactertrade/?subtopic=currentcharactertrades&page=details&auctionid={auction}"
    content = payload.html
    if not content:
        try:
            with urlopen(Request(url, headers={"User-Agent": "TibiaBestiaryTracker/1.0"}), timeout=20) as response:
                content = response.read(8_000_001).decode("utf-8", errors="replace")
        except URLError:
            raise HTTPException(502, "Não foi possível acessar o Bazar. Abra o link no navegador e importe o HTML da página.")
    soup = BeautifulSoup(content, "html.parser")
    section = soup.find(id="BestiaryProgress")
    if section is None:
        raise HTTPException(422, "A página não contém a seção Bestiary Progress. Importe o HTML completo do leilão.")
    entries = {}
    for row in section.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        step, kills, name = [cell.get_text(strip=True) for cell in cells[:3]]
        try:
            int(step)
            def flag(index):
                if len(cells) <= index:
                    return None
                image = cells[index].find("img")
                if image is None:
                    return None
                source = image.get("src", "").split("?")[0]
                if source.endswith("icon_yes.png"):
                    return True
                if source.endswith("icon_no.png"):
                    return False
                return None
            entries[normalize_name(name)] = {
                "kills": int(kills.replace(",", "").replace("x", "").strip()),
                "mastery": flag(3), "echo": flag(4),
            }
        except ValueError:
            continue
    if not entries:
        raise HTTPException(422, "Nenhuma criatura foi encontrada no HTML. Confira se os dados do bestiário estão presentes.")
    rows = []
    for local in build_bestiary_rows(session, character_id):
        remote = entries.get(normalize_name(local["name"]))
        if remote is None:
            continue
        mine = min(local["kills"], local["kills_required"])
        theirs = min(remote["kills"], local["kills_required"])
        rows.append({"name": local["name"], "class": local["bestiary_class"], "mine": mine,
                     "theirs": theirs, "required": local["kills_required"], "difference": mine - theirs,
                     "image_url": local["image_url"], "my_echo": local["echo_warden_completed"],
                     "their_echo": remote["echo"], "their_mastery": remote["mastery"]})
    rows.sort(key=lambda row: (row["difference"], row["name"]))
    name = soup.select_one(".AuctionCharacterName")
    return {"name": name.get_text(strip=True) if name else f"Leilão {auction}", "url": url,
            "rows": rows, "unmapped": len(entries) - len(rows),
            "notice": "Comparação das criaturas presentes na página. Criaturas ausentes não são consideradas zero.",
            "mine": sum(row["mine"] for row in rows), "theirs": sum(row["theirs"] for row in rows)}
