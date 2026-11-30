"""Persistence for Phase 6. Opens the shared SQLite file with the Phase 3, 4 and 5 schemas and adds the Phase 6
tables (idempotent, additive). Write access from publishing code is restricted to pub_* tables by write(): any
INSERT/UPDATE/DELETE targeting a research, bot or billing table is refused, so Phase 6 cannot modify research
records, payment history, memberships or entitlements (Phase 6 brief sections 9 and 11)."""
import re, sqlite3
from pathlib import Path
from ._deps import ENGINE_DIR, BOT_DIR  # noqa: F401  (sys.path setup)
from aih.db import connect as engine_connect

SCHEMA = Path(__file__).with_name("schema.sql")
BOT_SCHEMA = (BOT_DIR if isinstance(BOT_DIR, Path) else Path(BOT_DIR)) / "aihbot" / "schema.sql"
BILLING_SCHEMA = (BOT_DIR if isinstance(BOT_DIR, Path) else Path(BOT_DIR)) / "aihbot" / "billing_schema.sql"

_WRITE_RE = re.compile(r"^\s*(?:INSERT(?:\s+OR\s+\w+)?\s+INTO|UPDATE(?:\s+OR\s+\w+)?|DELETE\s+FROM|REPLACE\s+INTO)\s+[\"'\[]?([A-Za-z_][A-Za-z0-9_]*)", re.I | re.S)


class WriteGuardError(Exception):
    pass


def write(conn, sql, params=()):
    """Every Phase 6 write goes through here. Only pub_* tables may be written."""
    m = _WRITE_RE.match(sql)
    if not m:
        raise WriteGuardError("not a recognised write statement")
    table = m.group(1).lower()
    if not table.startswith("pub_"):
        raise WriteGuardError(f"Phase 6 may not write table {table!r}")
    return conn.execute(sql, params)


def open_db(path=":memory:"):
    c = engine_connect(path)                       # Phase 3 schema, unchanged
    c.executescript(BOT_SCHEMA.read_text())        # Phase 4 tables, unchanged
    c.executescript(BILLING_SCHEMA.read_text())    # Phase 5 tables, unchanged (explicit migration stays the operator's choice in production)
    c.executescript(SCHEMA.read_text())            # Phase 6 tables, additive
    c.commit()
    return c
