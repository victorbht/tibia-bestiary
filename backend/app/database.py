import os

from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.engine import make_url
from sqlmodel import SQLModel, Session, create_engine

DATABASE_URL = os.getenv("BESTIARY_DATABASE_URL", "sqlite:///./bestiary.db")
if DATABASE_URL.startswith(("postgres://", "postgresql://")):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL.split("://", 1)[1]
IS_POSTGRES = make_url(DATABASE_URL).get_backend_name() == "postgresql"
engine = create_engine(
    DATABASE_URL,
    connect_args={"connect_timeout": 10, "sslmode": os.getenv("BESTIARY_DB_SSLMODE", "require")} if IS_POSTGRES else {"check_same_thread": False},
    **({"pool_size": 3, "max_overflow": 2, "pool_pre_ping": True,
        "execution_options": {"schema_translate_map": {None: "tracker"}}} if IS_POSTGRES else {}),
)


def init_db() -> None:
    if IS_POSTGRES:
        for attempt in range(3):
            try:
                _init_postgres()
                return
            except OperationalError as error:
                # A schema transaction can conflict with a live request reading tables
                # in another order. Roll back and retry only transient lock failures.
                if attempt == 2 or getattr(error.orig, "sqlstate", None) not in {"40P01", "55P03"}:
                    raise
        return
    SQLModel.metadata.create_all(engine)
    ensure_schema_updates()
    from app.services.market_time import migrate_system_clocks
    with engine.begin()as connection:migrate_system_clocks(connection)


def _init_postgres() -> None:
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL lock_timeout = '5s'"))
        connection.execute(text("SELECT pg_advisory_xact_lock(846390)"))
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS tracker"))
        connection.execute(text("REVOKE ALL ON SCHEMA tracker FROM PUBLIC"))
        inspector = inspect(connection)
        if inspector.has_table("character", schema="tracker"):
            columns = {column["name"] for column in inspector.get_columns("character", schema="tracker")}
            for column in ("is_main", "badges_public", "equipment_public", "skills_public", "activity_public", "cosmetics_public"):
                if column not in columns:
                    connection.execute(text(f'ALTER TABLE tracker."character" ADD COLUMN {column} BOOLEAN NOT NULL DEFAULT FALSE'))
            if 'frame_id' not in columns:
                connection.execute(text('ALTER TABLE tracker."character" ADD COLUMN frame_id VARCHAR'))
            if 'equipment' not in columns:
                connection.execute(text("ALTER TABLE tracker.\"character\" ADD COLUMN equipment JSON NOT NULL DEFAULT '{}'"))
            if 'cosmetics' not in columns:
                connection.execute(text("ALTER TABLE tracker.\"character\" ADD COLUMN cosmetics JSON NOT NULL DEFAULT '{}'"))
            if 'gender' not in columns:
                connection.execute(text('ALTER TABLE tracker."character" ADD COLUMN gender VARCHAR'))
            if 'skills' not in columns:
                connection.execute(text("ALTER TABLE tracker.\"character\" ADD COLUMN skills JSON NOT NULL DEFAULT '{}'"))
        SQLModel.metadata.create_all(connection)
        if "target_kills" not in {column["name"] for column in inspect(connection).get_columns("communitychallenge", schema="tracker")}:
            connection.execute(text('ALTER TABLE tracker.communitychallenge ADD COLUMN target_kills INTEGER NOT NULL DEFAULT 0'))
        if "analyser_data_json" not in {column["name"] for column in inspect(connection).get_columns("huntimport", schema="tracker")}:
            connection.execute(text("ALTER TABLE tracker.huntimport ADD COLUMN analyser_data_json TEXT NOT NULL DEFAULT ''"))
        if "spot_slug" not in {column["name"] for column in inspect(connection).get_columns("huntimport", schema="tracker")}:
            connection.execute(text("ALTER TABLE tracker.huntimport ADD COLUMN spot_slug VARCHAR"))
        if "progress_json" not in {column["name"] for column in inspect(connection).get_columns("huntimport", schema="tracker")}:
            connection.execute(text("ALTER TABLE tracker.huntimport ADD COLUMN progress_json TEXT NOT NULL DEFAULT '{}'"))
        if "animus_mastery" not in {column["name"] for column in inspect(connection).get_columns("bestiaryprogress", schema="tracker")}:
            connection.execute(text("ALTER TABLE tracker.bestiaryprogress ADD COLUMN animus_mastery BOOLEAN NOT NULL DEFAULT FALSE"))
        from app.services.market_time import migrate_system_clocks
        migrate_system_clocks(connection)
        unprotected = set(connection.execute(text("SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='tracker' AND c.relkind IN ('r','p') AND NOT c.relrowsecurity")).scalars())
        for table in SQLModel.metadata.sorted_tables:
            if table.name in unprotected:
                name = connection.dialect.identifier_preparer.quote(table.name)
                connection.execute(text(f"ALTER TABLE tracker.{name} ENABLE ROW LEVEL SECURITY"))


def begin_character_write(session: Session) -> None:
    if session.bind.dialect.name == "sqlite":
        session.execute(text("BEGIN IMMEDIATE"))
    else:
        session.execute(text("SELECT pg_advisory_xact_lock(846391)"))


def ensure_schema_updates() -> None:
    inspector = inspect(engine)
    if "communitychallenge" in inspector.get_table_names() and "target_kills" not in {c["name"] for c in inspector.get_columns("communitychallenge")}:
        with engine.begin() as connection:
            connection.execute(text('ALTER TABLE communitychallenge ADD COLUMN target_kills INTEGER NOT NULL DEFAULT 0'))
    if "creature" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("creature")}
    required_columns = {
        "stage_1_kills": "INTEGER NOT NULL DEFAULT 0",
        "stage_2_kills": "INTEGER NOT NULL DEFAULT 0",
        "stage_3_kills": "INTEGER NOT NULL DEFAULT 0",
    }
    with engine.begin() as connection:
        for column, definition in required_columns.items():
            if column not in existing_columns:
                connection.execute(text(f"ALTER TABLE creature ADD COLUMN {column} {definition}"))

    progress_columns = {column["name"] for column in inspector.get_columns("bestiaryprogress")}
    if "echo_warden_completed" not in progress_columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE bestiaryprogress ADD COLUMN echo_warden_completed BOOLEAN NOT NULL DEFAULT 0")
            )

    if "animus_mastery" not in progress_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE bestiaryprogress ADD COLUMN animus_mastery BOOLEAN NOT NULL DEFAULT 0"))

    character_columns = {column["name"] for column in inspector.get_columns("character")}
    character_required_columns = {
        "frame_id": "VARCHAR",
        "equipment": "JSON NOT NULL DEFAULT '{}'",
        "gender": "VARCHAR",
        "skills": "JSON NOT NULL DEFAULT '{}'",
        "owner_id": "VARCHAR",
        "is_main": "BOOLEAN NOT NULL DEFAULT 0",
        "guild_public": "BOOLEAN NOT NULL DEFAULT 0",
        "badges_public": "BOOLEAN NOT NULL DEFAULT 0",
        "equipment_public": "BOOLEAN NOT NULL DEFAULT 0",
        "skills_public": "BOOLEAN NOT NULL DEFAULT 0",
        "activity_public": "BOOLEAN NOT NULL DEFAULT 0",
        "cosmetics_public": "BOOLEAN NOT NULL DEFAULT 0",
        "cosmetics": "JSON NOT NULL DEFAULT '{}'",
        "level": "INTEGER NOT NULL DEFAULT 0",
        "vocation": "VARCHAR",
    }
    with engine.begin() as connection:
        for column, definition in character_required_columns.items():
            if column not in character_columns:
                connection.execute(text(f'ALTER TABLE "character" ADD COLUMN {column} {definition}'))

    if "huntimport" in inspector.get_table_names():
        hunt_import_columns = {column["name"] for column in inspector.get_columns("huntimport")}
        if "loot_items_json" not in hunt_import_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE huntimport ADD COLUMN loot_items_json TEXT NOT NULL DEFAULT '[]'"))
        if "analyser_data_json" not in hunt_import_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE huntimport ADD COLUMN analyser_data_json TEXT NOT NULL DEFAULT ''"))
        if "progress_json" not in hunt_import_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE huntimport ADD COLUMN progress_json TEXT NOT NULL DEFAULT '{}'"))
        if "spot_slug" not in hunt_import_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE huntimport ADD COLUMN spot_slug VARCHAR"))
        if "duration_seconds" not in hunt_import_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE huntimport ADD COLUMN duration_seconds INTEGER NOT NULL DEFAULT 0"))

    if "pawfurprogress" in inspector.get_table_names():
        paw_fur_columns = {column["name"] for column in inspector.get_columns("pawfurprogress")}
        if "active" not in paw_fur_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE pawfurprogress ADD COLUMN active BOOLEAN NOT NULL DEFAULT 0"))

    if "itemnpcvalue" in inspector.get_table_names():
        item_value_columns = {column["name"] for column in inspector.get_columns("itemnpcvalue")}
        item_value_required_columns = {
            "primary_type": "VARCHAR",
            "notes": "VARCHAR",
            "npc_sale_only": "BOOLEAN NOT NULL DEFAULT 0",
        }
        with engine.begin() as connection:
            for column, definition in item_value_required_columns.items():
                if column not in item_value_columns:
                    connection.execute(text(f"ALTER TABLE itemnpcvalue ADD COLUMN {column} {definition}"))


def get_session():
    with Session(engine) as session:
        yield session
