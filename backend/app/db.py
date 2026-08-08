"""
Thin data-access layer around sqlite3.

Kept dependency-free (no ORM) on purpose so the project runs with nothing
beyond the Python standard library + Flask. The query surface is small and
centralized here, so swapping SQLite for Postgres later means changing this
one file, not every route.
"""
import sqlite3
import os
from flask import g, current_app


def get_db():
    """Return a request-scoped SQLite connection, creating it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE_PATH"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Create tables if they don't exist yet. Safe to call on every boot."""
    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with sqlite3.connect(app.config["DATABASE_PATH"]) as conn:
        with open(schema_path, "r") as f:
            conn.executescript(f.read())
        conn.commit()
        _run_light_migrations(conn)
        conn.commit()


def _run_light_migrations(conn):
    """
    Tiny forward-only migration shim: adds columns that newer versions of the
    schema introduced, without wiping existing SQLite databases. For anything
    more complex than "add a nullable column", use a real migration tool
    (e.g. Alembic) instead of extending this.
    """
    migrations = [
        ("profile", "resume_url", "TEXT"),
        ("projects", "is_published", "INTEGER NOT NULL DEFAULT 1"),
    ]
    for table, column, coltype in migrations:
        existing_cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if column not in existing_cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")


def register_teardown(app):
    app.teardown_appcontext(close_db)


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_list(rows):
    return [dict(r) for r in rows]
