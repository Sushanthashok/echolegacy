"""
Idempotent SQLite -> PostgreSQL Data Migration Script for EchoLegacy.

Copies all users, families, memberships, invitations, stories, segments,
sessions, media metadata, comments, reports, timeline milestones, family tree
nodes, moderation logs, notifications, and audit logs in foreign-key dependency order.

Usage:
    python scripts/migrate_sqlite_to_postgres.py \\
        --source sqlite:///./echolegacy.db \\
        --target postgresql://echolegacy:password@localhost:5432/echolegacy
"""
import argparse
import os
import sys

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from app.config import normalize_database_url  # noqa: E402
from app.database import Base  # noqa: E402
import app.models  # noqa: E402, F401


def migrate_database(source_url: str, target_url: str) -> dict[str, int]:
    """Copy all rows from source_url into target_url in dependency order."""
    src_engine = create_engine(normalize_database_url(source_url))
    dst_engine = create_engine(normalize_database_url(target_url))

    # Ensure target schema exists
    Base.metadata.create_all(bind=dst_engine)

    counts: dict[str, int] = {}
    with Session(src_engine) as src_db, Session(dst_engine) as dst_db:
        for table in Base.metadata.sorted_tables:
            pk_cols = [c.name for c in table.primary_key.columns]
            rows = src_db.execute(select(table)).mappings().all()
            inserted = 0
            for row in rows:
                data = dict(row)
                if pk_cols:
                    existing_q = select(table.c[pk_cols[0]])
                    for pk in pk_cols:
                        existing_q = existing_q.where(table.c[pk] == data[pk])
                    if dst_db.execute(existing_q).first() is not None:
                        continue
                dst_db.execute(table.insert().values(**data))
                inserted += 1
            dst_db.commit()
            counts[table.name] = inserted
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate EchoLegacy data from SQLite to PostgreSQL.")
    parser.add_argument(
        "--source",
        default="sqlite:///./echolegacy.db",
        help="Source SQLite database URL (default: sqlite:///./echolegacy.db)",
    )
    parser.add_argument(
        "--target",
        required=True,
        help="Target PostgreSQL database URL (e.g. postgresql://user:pass@host:5432/echolegacy)",
    )
    args = parser.parse_args()

    print(f"Migrating from {args.source} -> {args.target}")
    summary = migrate_database(args.source, args.target)
    for table_name, count in summary.items():
        print(f"  {table_name}: inserted {count} row(s)")
    print("Migration complete.")


if __name__ == "__main__":
    main()
