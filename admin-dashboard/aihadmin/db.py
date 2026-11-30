"""Opens the shared SQLite file (Phases 3-6 schemas, unchanged) and adds the admin_* tables (idempotent, additive).
Connections use autocommit (isolation_level None) because the Phase 5/6 services open their own BEGIN IMMEDIATE transactions."""
from pathlib import Path
from . import _deps  # noqa: F401
from aihpub import store as pubstore

SCHEMA = Path(__file__).with_name("admin_schema.sql")
SCHEMA_VERSION = "phase7-001"
DATA_ORIGINS = ("UNSET", "PRODUCTION", "OFFLINE_TEST", "SYNTHETIC")


def open_db(path=":memory:"):
    c = pubstore.open_db(path)
    c.isolation_level = None
    c.execute("PRAGMA busy_timeout = 5000")
    c.executescript(SCHEMA.read_text())
    c.execute("INSERT OR IGNORE INTO admin_meta(key,value) VALUES('schema_version',?)", (SCHEMA_VERSION,))
    c.execute("INSERT OR IGNORE INTO admin_meta(key,value) VALUES('data_origin','UNSET')")
    return c


def data_origin(conn):
    r = conn.execute("SELECT value FROM admin_meta WHERE key='data_origin'").fetchone()
    return r[0] if r else "UNSET"
