from pathlib import Path

import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]


def connect(url):
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=5)


def migrate(url):
    with connect(url) as db:
        db.execute("SELECT pg_advisory_xact_lock(270049)")
        db.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                filename text PRIMARY KEY,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        for path in sorted((ROOT / "migrations").glob("*.sql")):
            if not db.execute("SELECT 1 FROM schema_migrations WHERE filename=%s",
                              (path.name,)).fetchone():
                db.execute(path.read_text(encoding="utf-8"))
                db.execute("INSERT INTO schema_migrations(filename) VALUES (%s)", (path.name,))
