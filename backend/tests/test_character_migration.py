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


def test_existing_challenge_migrates_to_no_goal_without_losing_rules(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'challenge.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE communitychallenge DROP COLUMN target_kills'))
        connection.execute(text("INSERT INTO communitychallenge (owner_id,title,metric,creatures_json,created_at,ends_at,cancelled) VALUES ('alice','Legacy','valid_kills','[]','2026-01-01','2026-01-08',0)"))
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "IS_POSTGRES", False)
    database.init_db(); database.init_db()
    with engine.connect() as connection:
        row = connection.execute(text('SELECT title, metric, target_kills FROM communitychallenge')).one()
        assert tuple(row) == ("Legacy", "valid_kills", 0)
