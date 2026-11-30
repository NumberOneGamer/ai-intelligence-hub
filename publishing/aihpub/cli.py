"""Operator CLI. Service-level only; no dashboard (Phase 7). Nothing here publishes without AIH_PUB_ENABLED=true,
a valid token, and an existing approved queue. All commands that touch Telegram are offline-safe: only `worker-once`
and `health` call the API."""
import argparse, sys
from . import admin as admin_mod, channels, store, worker
from .config import ConfigError, PubConfig
from .publisher import TelegramPublisher
from ._deps import BOT_DIR  # noqa: F401
from aihbot.dbtx import tx
from aihbot.telegram import TelegramClient


def _open(args):
    return store.open_db(args.db)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aihpub", description="AI Intelligence Hub Phase 6 publishing services")
    ap.add_argument("--db", default=None, help="SQLite path (default: research-data/research.db)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db", help="apply the Phase 6 migration (additive; back up first)")
    sub.add_parser("check", help="validate config and print queue counts")
    sub.add_parser("queue", help="list queued jobs")
    sub.add_parser("failed", help="list failed and uncertain jobs/targets")
    sub.add_parser("health", help="check bot identity and channel permissions against Telegram")
    sub.add_parser("worker-once", help="process due jobs once (requires AIH_PUB_ENABLED=true and AIH_BOT_TOKEN)")
    args = ap.parse_args(argv)
    try:
        cfg = PubConfig.from_env()
    except ConfigError as e:
        print("config error:", e, file=sys.stderr)
        return 2
    import os
    db = args.db or os.environ.get("AIH_DB") or None
    conn = _open(type("A", (), {"db": db or ":memory:"}))
    adm = admin_mod.AdminPublishingService(conn, cfg.admin_user_ids)
    aid = sorted(cfg.admin_user_ids)[0] if cfg.admin_user_ids else None
    if args.cmd == "init-db":
        print("Phase 6 tables ready (additive migration applied)")
        return 0
    if args.cmd == "check":
        counts = {s: conn.execute("SELECT count(*) FROM pub_publication WHERE status=?", (s,)).fetchone()[0]
                  for s in ("DRAFT_UNPUBLISHED", "EDITORIAL_REVIEW", "APPROVED", "SCHEDULED", "QUEUED", "PUBLISHING", "PUBLISHED", "PUBLISH_FAILED")}
        print("config:", cfg.describe())
        print("publications:", counts)
        for f in channels.check_entitlement_boundary(conn, cfg):
            print("boundary finding:", f)
        return 0
    if args.cmd in ("queue", "failed"):
        if aid is None:
            print("AIH_ADMIN_USER_IDS is required", file=sys.stderr)
            return 2
        print(adm.scheduled(aid) if args.cmd == "queue" else adm.failures(aid))
        return 0
    token = os.environ.get("AIH_BOT_TOKEN", "").strip()
    if not token:
        print("AIH_BOT_TOKEN is not set", file=sys.stderr)
        return 2
    client = TelegramClient(token)
    if args.cmd == "health":
        print(channels.health_check(client, cfg))
        return 0
    if args.cmd == "worker-once":
        if not cfg.enabled:
            print("publishing is disabled (AIH_PUB_ENABLED is not true); nothing was sent", file=sys.stderr)
            return 2
        with tx(conn):
            recovered = worker.recover_interrupted(conn, stale_seconds=cfg.stale_job_seconds)
            stats = worker.process_due(conn, TelegramPublisher(client, cfg.premium_channel_id), cfg)
        print("recovered:", recovered, "stats:", stats)
        return 0
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
