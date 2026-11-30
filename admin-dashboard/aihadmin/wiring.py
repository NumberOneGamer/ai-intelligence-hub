"""Builds the dashboard from the existing Phase 5/6 services. Refund processing is wired DISABLED with no Telegram client:
the dashboard in Phase 7 cannot call Telegram. Publishing sends nothing either (the dashboard schedules; the Phase 6 worker sends)."""
from . import _deps  # noqa: F401
from .auth import AuthService
from .backend import Backend
from .config import DashConfig
from .db import open_db
from .web import App
from aihbot.config import ConfigError, PremiumConfig
from aihbot.membership import MembershipService
from aihbot.refunds import RefundService
from aihbot.timeutil import utcnow
from aihpub.config import PubConfig
from aihpub.service import PublishingService


def build_backend(cfg, conn=None, pub_cfg=None, clock=utcnow, premium=None):
    conn = conn or open_db(cfg.db_path)
    errors = []
    if pub_cfg is None:
        try:
            pub_cfg = PubConfig.from_env()
        except Exception as e:  # noqa: BLE001  a malformed publishing config is surfaced as a critical alert, not hidden
            errors.append(f"publishing configuration invalid: {type(e).__name__}")
            pub_cfg = PubConfig()
    if not cfg.admin_user_ids:
        errors.append("AIH_ADMIN_USER_IDS is empty: no state-changing backend operation is possible")
    premium = premium or PremiumConfig(channel_id="-1000000000000")           # read-only use (expiry warning window); no channel is contacted
    memberships = MembershipService(conn, premium, clock, cfg.admin_user_ids)
    refunds = RefundService(conn, None, clock, False, cfg.admin_user_ids, None)
    pub = PublishingService(conn, pub_cfg, clock)
    auth = AuthService(conn, clock, cfg.session_ttl_seconds, cfg.idle_timeout_seconds, cfg.max_login_failures, cfg.login_window_seconds)
    return Backend(conn, cfg, memberships, refunds, pub, pub_cfg, None, clock, auth, errors), auth


def build_app(cfg, conn=None, pub_cfg=None, clock=utcnow, bot_token=None):
    backend, auth = build_backend(cfg, conn, pub_cfg, clock)
    return App(backend, auth, cfg, bot_token_for_login=bot_token), backend, auth
