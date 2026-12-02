"""
EchoLegacy – Database engine, session, and base.
Supports SQLite (local/dev) and PostgreSQL (production multi-family cloud).
"""
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings

settings = get_settings()
db_url = settings.normalized_database_url
is_sqlite = db_url.startswith("sqlite")

engine_kwargs: dict = {
    "echo": (settings.app_env == "development"),
}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20
    engine_kwargs["pool_recycle"] = 1800

engine = create_engine(db_url, **engine_kwargs)


# Enable SQLite pragmas on each new connection
if is_sqlite:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragmas(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator:
    """FastAPI dependency that yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Verify live database connectivity (used by /health/ready)."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def create_tables() -> None:
    """Create all tables (called at startup)."""
    Base.metadata.create_all(bind=engine)


def create_fts_tables(db_path: str) -> None:
    """
    Create FTS5 virtual table and triggers for full-text search on stories.
    Called once after regular tables exist (SQLite only; Postgres uses ILIKE/tsvector fallback).
    """
    import sqlite3

    if not db_path.startswith("sqlite:///"):
        return  # skip for non-SQLite

    path = db_path.replace("sqlite:///", "")
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.executescript("""
        CREATE VIRTUAL TABLE IF NOT EXISTS stories_fts USING fts5(
            id UNINDEXED,
            title,
            summary,
            keywords,
            themes,
            people,
            places,
            content='stories',
            content_rowid='rowid'
        );

        -- Keep FTS in sync with stories table
        CREATE TRIGGER IF NOT EXISTS stories_ai AFTER INSERT ON stories BEGIN
            INSERT INTO stories_fts(rowid, id, title, summary, keywords, themes, people, places)
            VALUES (new.rowid, new.id, new.title, new.summary,
                    new.keywords, new.themes, new.people, new.places);
        END;

        CREATE TRIGGER IF NOT EXISTS stories_au AFTER UPDATE ON stories BEGIN
            INSERT INTO stories_fts(stories_fts, rowid, id, title, summary, keywords, themes, people, places)
            VALUES ('delete', old.rowid, old.id, old.title, old.summary,
                    old.keywords, old.themes, old.people, old.places);
            INSERT INTO stories_fts(rowid, id, title, summary, keywords, themes, people, places)
            VALUES (new.rowid, new.id, new.title, new.summary,
                    new.keywords, new.themes, new.people, new.places);
        END;

        CREATE TRIGGER IF NOT EXISTS stories_ad AFTER DELETE ON stories BEGIN
            INSERT INTO stories_fts(stories_fts, rowid, id, title, summary, keywords, themes, people, places)
            VALUES ('delete', old.rowid, old.id, old.title, old.summary,
                    old.keywords, old.themes, old.people, old.places);
        END;
    """)
    conn.commit()
    conn.close()
