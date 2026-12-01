"""Cloudflare D1 access layer. This is the ONLY module that talks to the database binding.

Why this exists: the SQLite build of the bot uses a synchronous `sqlite3` connection with BEGIN IMMEDIATE
transactions. D1 has no interactive transactions: a statement is awaited, and atomicity is provided by
`batch()`. This module exposes exactly three shapes - read, write, atomic batch - so the services above it
never assume a long-lived connection or an open transaction.

Rules enforced here:
  * every value is a bound parameter; SQL text never carries user data
  * every statement is a single statement (D1 rejects multiple statements in one prepared query)
  * D1 usage (queries, rows read, rows written) is counted per invocation so a request can be checked
    against the Free plan's 50-queries-per-invocation limit
  * errors are classified: a transient D1 failure can be retried, a constraint violation cannot
"""

# D1 errors that mean "try again", not "your data is wrong".
_TRANSIENT = ("overloaded", "timeout", "timed out", "network", "internal error", "storage operation",
              "exceeded", "temporarily unavailable", "connection")


class D1Error(Exception):
    """A database failure. `transient` says whether the same call may succeed later."""

    def __init__(self, message, transient=False, constraint=False):
        super().__init__(message)
        self.message, self.transient, self.constraint = message, transient, constraint

    @classmethod
    def from_exception(cls, exc):
        text = "%s: %s" % (type(exc).__name__, exc)
        low = text.lower()
        constraint = "constraint" in low or "unique" in low
        transient = (not constraint) and any(t in low for t in _TRANSIENT)
        return cls(text[:500], transient=transient, constraint=constraint)


class Result:
    """Rows plus D1 metadata for one statement."""

    __slots__ = ("rows", "changes", "last_row_id", "rows_read", "rows_written", "duration_ms")

    def __init__(self, rows=None, changes=0, last_row_id=None, rows_read=0, rows_written=0, duration_ms=0):
        self.rows = rows or []
        self.changes = changes or 0
        self.last_row_id = last_row_id
        self.rows_read = rows_read or 0
        self.rows_written = rows_written or 0
        self.duration_ms = duration_ms or 0

    def first(self):
        return self.rows[0] if self.rows else None


def _meta(obj):
    meta = getattr(obj, "meta", None)
    if meta is None:
        return {}
    try:
        return {k: meta[k] for k in ("changes", "last_row_id", "rows_read", "rows_written", "duration")}
    except Exception:                     # a JsDict is not always fully convertible; read field by field
        out = {}
        for k in ("changes", "last_row_id", "rows_read", "rows_written", "duration"):
            try:
                out[k] = meta[k]
            except Exception:
                pass
        return out


def _rows(obj):
    rows = getattr(obj, "results", None)
    if rows is None:
        return []
    return [dict(r) for r in rows]


class Database:
    """A thin, countable wrapper over the D1 binding."""

    def __init__(self, binding, name="DB"):
        if binding is None:
            raise D1Error("D1 binding %r is not configured" % name)
        self._db = binding
        self.name = name
        self.queries = 0
        self.rows_read = 0
        self.rows_written = 0

    # ---------- reads ----------
    async def query(self, sql, params=()):
        """A SELECT. Returns a Result; an empty result is not an error."""
        self.queries += 1
        try:
            stmt = self._db.prepare(sql)
            if params:
                stmt = stmt.bind(*params)
            raw = await stmt.all()
        except Exception as e:                      # noqa: BLE001 - every binding failure is a D1Error
            raise D1Error.from_exception(e) from None
        m = _meta(raw)
        res = Result(rows=_rows(raw), changes=m.get("changes"), last_row_id=m.get("last_row_id"), rows_read=m.get("rows_read"), duration_ms=m.get("duration"))
        self.rows_read += res.rows_read
        return res

    async def all(self, sql, params=()):
        """A SELECT. Returns the list of row dicts."""
        return (await self.query(sql, params)).rows

    async def first(self, sql, params=()):
        res = await self.query(sql, params)
        return res.first()

    async def value(self, sql, params=(), column=0):
        """First column of the first row, or None. For counts and single-column reads."""
        row = await self.first(sql, params)
        if row is None:
            return None
        if isinstance(column, int):
            return list(row.values())[column]
        return row.get(column)

    # ---------- writes ----------
    async def execute(self, sql, params=()):
        """One INSERT/UPDATE/DELETE. `Result.changes` is the number of rows affected."""
        self.queries += 1
        try:
            stmt = self._db.prepare(sql)
            if params:
                stmt = stmt.bind(*params)
            raw = await stmt.run()
        except Exception as e:                      # noqa: BLE001
            raise D1Error.from_exception(e) from None
        meta = _meta(raw)
        res = Result(changes=meta.get("changes") or 0, last_row_id=meta.get("last_row_id"),
                     rows_read=meta.get("rows_read") or 0, rows_written=meta.get("rows_written") or 0,
                     duration_ms=meta.get("duration") or 0)
        self.rows_read += res.rows_read
        self.rows_written += res.rows_written
        return res

    async def batch(self, statements):
        """Run several statements atomically. `statements` is a list of (sql, params) pairs.

        All statements commit together or none do. A batch counts as ONE query against the per-invocation
        limit, which is why the money paths use it. There is no way to branch on an earlier statement's
        result inside a batch: the guards are written into the SQL instead (see payments.py)."""
        if not statements:
            return []
        self.queries += 1
        prepared = []
        try:
            for sql, params in statements:
                stmt = self._db.prepare(sql)
                prepared.append(stmt.bind(*params) if params else stmt)
            raw = await self._db.batch(prepared)
        except Exception as e:                      # noqa: BLE001
            raise D1Error.from_exception(e) from None
        out = []
        for item in raw:
            meta = _meta(item)
            rows = _rows(item)
            res = Result(rows=rows, changes=meta.get("changes") or 0, last_row_id=meta.get("last_row_id"),
                         rows_read=meta.get("rows_read") or 0, rows_written=meta.get("rows_written") or 0,
                         duration_ms=meta.get("duration") or 0)
            self.rows_read += res.rows_read
            self.rows_written += res.rows_written
            out.append(res)
        return out

    async def script(self, sql):
        """Run a multi-statement script (migrations only). Not for request paths."""
        self.queries += 1
        try:
            await self._db.exec(sql)
        except Exception as e:                      # noqa: BLE001
            raise D1Error.from_exception(e) from None

    # ---------- usage ----------
    def usage(self):
        """Counters for the operational model: D1 queries and rows touched by this invocation."""
        return {"queries": self.queries, "rows_read": self.rows_read, "rows_written": self.rows_written}

    def reset_usage(self):
        self.queries = self.rows_read = self.rows_written = 0
