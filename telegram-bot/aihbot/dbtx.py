"""One transaction boundary helper. BEGIN IMMEDIATE takes the write lock up front, so two writers cannot interleave a read-check-write."""
from contextlib import contextmanager


@contextmanager
def tx(conn):
    if conn.in_transaction:
        raise RuntimeError("billing transaction cannot nest or commit unrelated work")
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()
