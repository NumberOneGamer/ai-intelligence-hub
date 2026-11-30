"""CSV and JSON exports. Safe CSV (formula injection neutralised, quoting by csv module), explicit UTC columns, a hard row limit,
sensitive fields excluded by construction (no payment payloads, invite links, tokens, channel ids, message bodies)."""
import csv, io, json
from . import _deps  # noqa: F401

_DANGEROUS = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(v):
    if v is None:
        return ""
    s = str(v)
    return "'" + s if s.startswith(_DANGEROUS) else s


def to_csv(columns, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(columns)
    for r in rows:
        w.writerow([safe_cell(r[c]) for c in columns])
    return buf.getvalue().encode("utf-8")


def to_json(kind, columns, rows, since, until, truncated, origin):
    return json.dumps({"kind": kind, "timezone": "UTC", "since_utc": since, "until_utc": until, "data_origin": origin,
                       "truncated": truncated, "row_count": len(rows), "columns": columns, "rows": [{c: r[c] for c in columns} for r in rows]},
                      indent=2, sort_keys=False).encode("utf-8")
