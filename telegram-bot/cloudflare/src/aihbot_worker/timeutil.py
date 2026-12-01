"""UTC time helpers (worker port of aihbot/timeutil.py). All stored timestamps are UTC ISO-8601 strings ending in Z.

The single time source is the Worker clock. Nothing here reads a user's device clock."""
import datetime as dt

UTC = dt.timezone.utc
FMT = "%Y-%m-%dT%H:%M:%SZ"


def utcnow():
    return dt.datetime.now(UTC).replace(microsecond=0)


def iso(d):
    return d.astimezone(UTC).strftime(FMT)


def parse(s):
    return dt.datetime.strptime(s, FMT).replace(tzinfo=UTC)


def add_days(d, days):
    return d + dt.timedelta(days=days)


def human(s):
    return (s or "")[:16].replace("T", " ") + " UTC" if s else "unknown"
