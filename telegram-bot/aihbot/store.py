"""Persistence: opens the Phase 3 SQLite file and adds the Phase 4 tables (idempotent)."""
import sqlite3
from pathlib import Path
from ._engine import ENGINE_DIR  # noqa: F401  (puts `aih` on sys.path)
from aih.db import connect as engine_connect

SCHEMA = Path(__file__).with_name("schema.sql")


def open_db(path=":memory:"):
    c = engine_connect(path)          # Phase 3 schema, unchanged
    c.executescript(SCHEMA.read_text())
    c.commit()
    return c
