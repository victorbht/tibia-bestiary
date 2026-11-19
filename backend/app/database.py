import os

from sqlalchemy import inspect, text
from sqlmodel import SQLModel, Session, create_engine

DATABASE_URL = os.getenv("BESTIARY_DATABASE_URL", "sqlite:///./bestiary.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    ensure_schema_updates()


def ensure_schema_updates() -> None:
    inspector = inspect(engine)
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

    character_columns = {column["name"] for column in inspector.get_columns("character")}
    character_required_columns = {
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
