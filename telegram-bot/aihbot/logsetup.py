"""Structured (JSON lines) logging with token redaction. User text is never logged."""
import json, logging, sys, time
from .config import redact


class RedactFilter(logging.Filter):
    def __init__(self, token=None):
        super().__init__(); self.token = token

    def filter(self, record):
        record.msg = redact(record.getMessage(), self.token); record.args = ()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record):
        d = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)), "level": record.levelname,
             "logger": record.name, "msg": record.getMessage()}
        for k, v in getattr(record, "ctx", {}).items():
            d[k] = v
        if record.exc_info:
            d["exc"] = redact(self.formatException(record.exc_info))
        return json.dumps(d, default=str)


def setup(level="INFO", token=None, stream=None):
    h = logging.StreamHandler(stream or sys.stderr)
    h.setFormatter(JsonFormatter()); h.addFilter(RedactFilter(token))
    root = logging.getLogger("aihbot")
    root.handlers[:] = [h]; root.setLevel(level); root.propagate = False
    return root


def event(logger, level, msg, **ctx):
    """Log with structured context. Callers must not pass message text or tokens in ctx."""
    logger.log(level, msg, extra={"ctx": {k: redact(v) if isinstance(v, str) else v for k, v in ctx.items()}})
