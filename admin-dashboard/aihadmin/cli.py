"""Operator commands: init-db, create-owner, serve, check-config, metric-dictionary."""
import argparse, logging, os, sys
from wsgiref.simple_server import WSGIRequestHandler, make_server
from . import _deps  # noqa: F401
from .auth import AuthError, AuthService
from .config import DashConfig
from .db import open_db
from .metrics import METRICS
from aihbot.config import ConfigError


class _QuietHandler(WSGIRequestHandler):
    def log_message(self, fmt, *args):           # method and path only: never the query string (it can carry flash text)
        logging.getLogger("aihadmin.http").info("%s %s", self.command, self.path.split("?")[0])


def metric_dictionary_md():
    out = ["# Metric dictionary (generated from aihadmin/metrics.py)", "", "Time zone for every metric: UTC. All values come from the database the dashboard is pointed at; its data origin (PRODUCTION, OFFLINE_TEST, SYNTHETIC or UNSET) is shown beside every figure.", ""]
    for k, m in METRICS.items():
        out += [f"## {m['name']} (`{k}`)", f"- Definition: {m['definition']}", f"- Formula: `{m['formula']}`", f"- Data source: {m['source']}", f"- Unit: {m['unit']}; aggregation: {m['aggregation']}",
                f"- Exclusions: {m['exclusions']}", f"- Known limitations: {m['limitations']}", ""]
    return "\n".join(out)


def main(argv=None, environ=None):
    ap = argparse.ArgumentParser(prog="aihadmin")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db"); sub.add_parser("check-config"); sub.add_parser("metric-dictionary"); sub.add_parser("serve")
    co = sub.add_parser("create-owner"); co.add_argument("--username", required=True); co.add_argument("--telegram-id", type=int, required=True)
    a = ap.parse_args(argv)
    env = os.environ if environ is None else environ
    try:
        cfg = DashConfig.from_env(env)
    except ConfigError as e:
        print(f"configuration error: {e}", file=sys.stderr); return 2
    if a.cmd == "metric-dictionary":
        print(metric_dictionary_md()); return 0
    if a.cmd == "check-config":
        print("configuration ok:", cfg.describe()); return 0
    conn = open_db(cfg.db_path)
    if a.cmd == "init-db":
        print("admin schema ready (additive; Phase 3-6 tables untouched)"); return 0
    if a.cmd == "create-owner":
        try:
            pw = AuthService(conn).bootstrap_owner(a.username, a.telegram_id)
        except AuthError as e:
            print(f"refused: {e}", file=sys.stderr); return 1
        print(f"OWNER '{a.username}' created. Password (shown once, only its hash is stored):\n{pw}"); return 0
    if a.cmd == "serve":
        from .wiring import build_app
        logging.basicConfig(level=cfg.log_level)
        token = env.get("AIH_BOT_TOKEN", "").strip() if cfg.telegram_login_enabled else None
        app, backend, _ = build_app(cfg, conn, bot_token=token)
        if backend.config_errors:
            for e in backend.config_errors:
                print("WARNING:", e, file=sys.stderr)
        srv = make_server(cfg.host, cfg.port, app, handler_class=_QuietHandler)
        print(f"serving on http://{cfg.host}:{cfg.port} (loopback unless explicitly overridden); Ctrl-C to stop")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            srv.server_close()
        return 0
    return 1
