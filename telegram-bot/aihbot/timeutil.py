"""UTC time helpers. All stored timestamps are UTC ISO-8601 strings with a trailing Z. The device clock of a user is never used."""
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
    """'2026-12-31T10:00:00Z' -> '2026-12-31 10:00 UTC'"""
    return (s or "")[:16].replace("T", " ") + " UTC" if s else "unknown"
