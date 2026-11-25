from sqlalchemy import text
from sqlmodel import SQLModel, create_engine

from app import database
import app.models  # noqa: F401 registers the existing tables


def test_existing_sqlite_keeps_characters_when_adding_main(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE character DROP COLUMN is_main'))
        connection.execute(text('ALTER TABLE character DROP COLUMN badges_public'))
        connection.execute(text("INSERT INTO character (name, guild_public, level) VALUES ('Existing Character', 0, 123)"))
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "IS_POSTGRES", False)
    database.init_db()
    database.init_db()
    with engine.connect() as connection:
        row = connection.execute(text('SELECT name, level, is_main, badges_public FROM character')).one()
        assert tuple(row) == ("Existing Character", 123, 0, 0)
