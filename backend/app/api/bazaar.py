from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import logging

from bs4 import BeautifulSoup
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.database import get_session
from app.models import Character
from app.services.bestiary_service import build_bestiary_rows
from app.services.hunt_service import normalize_name

router = APIRouter()
logger = logging.getLogger(__name__)
MAX_HTML_BYTES = 8_000_000


def html_import_required(url: str, reason: str):
    # Non-success status also protects older clients that assume every 200 has rows.
    raise HTTPException(424, reason + " Abra o leilão no navegador e importe a página salva para continuar a comparação.")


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
    downloaded = not content
    if downloaded:
        try:
            with urlopen(Request(url, headers={"User-Agent": "TibiaBestiaryTracker/1.0", "Accept": "text/html"}), timeout=12) as response:
                raw = response.read(MAX_HTML_BYTES + 1)
            if len(raw) > MAX_HTML_BYTES:
                raise HTTPException(422, "A página excede o limite de 8 MB. Importe somente o HTML do leilão.")
            content = raw.decode("utf-8", errors="replace")
        except HTTPError as exc:
            logger.warning("Bazaar upstream HTTP %s for auction %s", exc.code, auction)
            if exc.code in (404, 410):
                raise HTTPException(422, "O leilão não foi encontrado no Tibia.com. Confira o link e o número do leilão.") from exc
            return html_import_required(url, "O Tibia.com não permitiu consultar este leilão pelo servidor.")
        except (URLError, TimeoutError, ConnectionError) as exc:
            logger.warning("Bazaar upstream connection failure (%s) for auction %s", type(exc).__name__, auction)
            return html_import_required(url, "A conexão do servidor com o Tibia.com falhou ou demorou demais.")
    soup = BeautifulSoup(content, "html.parser")
    section = soup.find(id="BestiaryProgress")
    if section is None:
        if downloaded:
            return html_import_required(url, "A página recebida não trouxe o bestiário; ela pode exigir uma verificação no navegador.")
        raise HTTPException(422, "A página não contém a seção Bestiary Progress. Importe o HTML completo do leilão.")
    # Saved pages usually retain a canonical link. Never compare another auction silently.
    canonical = soup.find("link", rel="canonical")
    if canonical and canonical.get("href"):
        imported_auction = parse_qs(urlparse(canonical["href"]).query).get("auctionid", [""])[0]
        if imported_auction and imported_auction != auction:
            raise HTTPException(422, "O HTML pertence a outro leilão. Use o link correspondente ao arquivo importado.")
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
                     "their_echo": remote["echo"], "my_mastery": local["animus_mastery"], "their_mastery": remote["mastery"]})
    rows.sort(key=lambda row: (row["difference"], row["name"]))
    name = soup.select_one(".AuctionCharacterName")
    return {"name": name.get_text(strip=True) if name else f"Leilão {auction}", "url": url,
            "rows": rows, "unmapped": len(entries) - len(rows),
            "notice": "Comparação das criaturas presentes na página. Criaturas ausentes não são consideradas zero.",
            "mine": sum(row["mine"] for row in rows), "theirs": sum(row["theirs"] for row in rows)}
