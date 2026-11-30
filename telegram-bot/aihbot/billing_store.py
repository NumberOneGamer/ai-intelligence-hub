"""Explicit offline/additive Phase 5 migration. NOT called by Phase 4 startup.
Back up the database before an operator-approved deployment. No production migration was run in Phase 5.
"""
from pathlib import Path

SCHEMA = Path(__file__).with_name('billing_schema.sql')
VERSION = 'phase5-001'


def migrate(conn):
    if conn.in_transaction:
        raise RuntimeError('finish existing transaction before migrating')
    conn.executescript('BEGIN IMMEDIATE;\n' + SCHEMA.read_text() + '\nCOMMIT;')
    conn.execute("INSERT OR IGNORE INTO bot_meta(key,value) VALUES('billing_schema_version',?)", (VERSION,))
    conn.commit()
    return VERSION
