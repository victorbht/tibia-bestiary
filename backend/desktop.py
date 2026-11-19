"""Entry point for the Windows portable application."""
import json
import logging
import os
from pathlib import Path
import socket
import sqlite3
import sys
import threading
import time
import webbrowser
from datetime import datetime
from urllib.request import urlopen


def main():
    resources = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    data = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TibiaBestiaryTracker"
    data.mkdir(parents=True, exist_ok=True)
    database = data / "bestiary.db"
    logging.basicConfig(filename=data / "launcher.log", level=logging.INFO)
    if database.exists():
        backups = data / "backups"
        backups.mkdir(exist_ok=True)
        backup = backups / f"bestiary-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
        with sqlite3.connect(database) as source, sqlite3.connect(backup) as target:
            source.backup(target)
        for old in sorted(backups.glob("*.db"))[:-10]:
            old.unlink()

    os.environ["BESTIARY_DATABASE_URL"] = "sqlite:///" + database.as_posix()
    os.environ["BESTIARY_FRONTEND_DIR"] = str(resources / "frontend")
    from app.database import engine, init_db
    from app.models import Boss, Creature
    from sqlmodel import Session, select
    init_db()
    catalog = json.loads((resources / "catalog.json").read_text(encoding="utf-8"))
    with Session(engine) as session:
        for key, model in (("creatures", Creature), ("bosses", Boss)):
            existing = {row.name for row in session.exec(select(model)).all()}
            for row in catalog[key]:
                if row["name"] not in existing:
                    session.add(model(**row))
        session.commit()

    from app.main import app
    import uvicorn
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]
    address = f"http://127.0.0.1:{port}"

    def open_when_ready():
        for _ in range(100):
            try:
                with urlopen(address + "/health", timeout=1) as response:
                    if response.status == 200:
                        if not os.environ.get("BESTIARY_NO_BROWSER"):
                            webbrowser.open(address)
                        return
            except OSError:
                time.sleep(0.2)

    threading.Thread(target=open_when_ready, daemon=True).start()
    print(f"Tibia Bestiary: {address}\nDados: {data}\nMantenha esta janela aberta. Para encerrar, pressione Ctrl+C.", flush=True)
    try:
        uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port)).run(sockets=[listener])
    finally:
        listener.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Falha ao iniciar")
        print("Nao foi possivel iniciar o tracker. Consulte launcher.log na pasta de dados.")
        input("Pressione Enter para fechar.")
        sys.exit(1)
