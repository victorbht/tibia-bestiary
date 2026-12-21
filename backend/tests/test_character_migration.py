from sqlalchemy import text
from sqlalchemy.exc import OperationalError
import pytest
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


def test_weekly_table_is_added_without_changing_existing_character(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'weekly-old.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE weeklyhunttarget"))
        connection.execute(text("INSERT INTO character (name, guild_public, badges_public, is_main, level) VALUES ('Existing Weekly Char', 0, 0, 1, 150)"))
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "IS_POSTGRES", False)
    database.init_db()
    database.init_db()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT name, level FROM character")).one() == ("Existing Weekly Char", 150)
        assert connection.execute(text("SELECT count(*) FROM weeklyhunttarget")).scalar() == 0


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


@pytest.mark.parametrize("sqlstate", ["40P01", "55P03"])
def test_postgres_startup_retries_transient_locks(monkeypatch, sqlstate):
    class LockError(Exception):
        pass
    failure = LockError("lock conflict")
    failure.sqlstate = sqlstate
    attempts = []
    def initialize():
        attempts.append(True)
        if len(attempts) == 1:
            raise OperationalError("startup", {}, failure)
    monkeypatch.setattr(database, "IS_POSTGRES", True)
    monkeypatch.setattr(database, "_init_postgres", initialize)
    database.init_db()
    assert len(attempts) == 2


@pytest.mark.parametrize("sqlstate,expected_attempts", [("40P01", 3), ("42P01", 1)])
def test_postgres_startup_does_not_hide_persistent_errors(monkeypatch, sqlstate, expected_attempts):
    class StartupError(Exception):
        pass
    failure = StartupError("startup failure")
    failure.sqlstate = sqlstate
    attempts = []
    def initialize():
        attempts.append(True)
        raise OperationalError("startup", {}, failure)
    monkeypatch.setattr(database, "IS_POSTGRES", True)
    monkeypatch.setattr(database, "_init_postgres", initialize)
    with pytest.raises(OperationalError):
        database.init_db()
    assert len(attempts) == expected_attempts


def test_existing_hunts_gain_analyser_baseline_without_data_loss(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'hunt-old.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE huntimport DROP COLUMN analyser_data_json'))
        connection.execute(text("INSERT INTO huntimport (character_id,raw_text,content_hash,loot_items_json,duration_seconds,created_at) VALUES (1,'legacy report','legacy hash','[]',1800,'2026-12-04')"))
    monkeypatch.setattr(database, 'engine', engine)
    monkeypatch.setattr(database, 'IS_POSTGRES', False)
    database.init_db(); database.init_db()
    with engine.connect() as connection:
        assert tuple(connection.execute(text('SELECT raw_text,duration_seconds,analyser_data_json FROM huntimport')).one()) == ('legacy report',1800,'')


def test_old_hunts_gain_optional_spot_without_automatic_association(tmp_path,monkeypatch):
    engine=create_engine(f"sqlite:///{tmp_path / 'spots.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE huntimport DROP COLUMN spot_slug'))
        connection.execute(text("INSERT INTO huntimport (character_id,raw_text,content_hash,loot_items_json,analyser_data_json,duration_seconds,created_at) VALUES (1,'old report','old hash','[]','',1200,'2026-12-04')"))
    monkeypatch.setattr(database,'engine',engine);monkeypatch.setattr(database,'IS_POSTGRES',False)
    database.init_db();database.init_db()
    with engine.connect() as connection:
        assert tuple(connection.execute(text('SELECT raw_text,duration_seconds,spot_slug FROM huntimport')).one())==('old report',1200,None)


def test_old_hunts_gain_empty_progress_ledger_without_changing_the_session(tmp_path,monkeypatch):
    engine=create_engine(f"sqlite:///{tmp_path / 'hunt-ledger.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin()as connection:
        connection.execute(text('ALTER TABLE huntimport DROP COLUMN progress_json'))
        connection.execute(text("INSERT INTO huntimport (character_id,raw_text,content_hash,loot_items_json,analyser_data_json,duration_seconds,created_at) VALUES (1,'preserved report','preserved hash','[]','',1200,'2026-12-04')"))
    monkeypatch.setattr(database,'engine',engine);monkeypatch.setattr(database,'IS_POSTGRES',False)
    database.init_db();database.init_db()
    with engine.connect()as connection:
        assert tuple(connection.execute(text('SELECT raw_text,content_hash,duration_seconds,progress_json FROM huntimport')).one())==('preserved report','preserved hash',1200,'{}')


def test_profile_detail_privacy_migrates_hidden_without_changing_characters(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'profile-privacy.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE character DROP COLUMN equipment_public'))
        connection.execute(text('ALTER TABLE character DROP COLUMN skills_public'))
        connection.execute(text("INSERT INTO character (name, guild_public, badges_public, is_main, level) VALUES ('Existing Public Character', 1, 0, 0, 470)"))
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "IS_POSTGRES", False)
    database.init_db(); database.init_db()
    with engine.connect() as connection:
        assert tuple(connection.execute(text('SELECT name, level, guild_public, equipment_public, skills_public FROM character')).one()) == ('Existing Public Character', 470, 1, 0, 0)
