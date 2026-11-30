"""Application wiring and the long polling loop with graceful shutdown."""
import logging, signal, threading, time
from .access import policy_from_config
from .analytics import Analytics
from .config import Config, ConfigError, redact
from .content import ContentService
from .handlers import Dispatcher, bot_commands
from .logsetup import setup as setup_logging
from .nav import NavState
from .screens import Screens
from .search import SearchService
from .store import open_db
from .telegram import TelegramClient, TelegramError
from .users import UserService

log = logging.getLogger("aihbot.app")
MAX_CONSECUTIVE_FAILURES = 8


def build(cfg, client, conn=None, bot_username=None):
    conn = conn or open_db(cfg.db_path)
    content = ContentService(conn, policy_from_config(cfg), cfg.page_size)
    users = UserService(conn)
    screens = Screens(content, SearchService(content, cfg.page_size), users, Analytics(conn), NavState(), cfg.support_contact)
    return Dispatcher(client, screens, users, bot_username)


def run(cfg=None, client=None, stop=None, install_signals=True, sleep=time.sleep):
    cfg = cfg or Config.from_env()
    token = cfg.require_token()
    setup_logging(cfg.log_level, token)
    client = client or TelegramClient(token)
    stop = stop or threading.Event()
    if install_signals:
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *_: stop.set())
    me = client.get_me()
    log.info("bot started: @%s", me.get("username"))
    client.set_my_commands(bot_commands())
    dispatcher = build(cfg, client, bot_username=me.get("username"))
    offset, failures = None, 0
    while not stop.is_set():
        try:
            updates = client.get_updates(offset, cfg.poll_timeout)
            failures = 0
        except TelegramError as e:
            failures += 1
            log.error("getUpdates failed (%d/%d): code=%s", failures, MAX_CONSECUTIVE_FAILURES, e.code)
            if failures >= MAX_CONSECUTIVE_FAILURES:
                log.error("too many consecutive failures, exiting for the supervisor to restart"); return 1
            sleep(min(2 ** failures, 30)); continue
        for u in updates or []:
            if isinstance(u.get("update_id"), int):
                offset = u["update_id"] + 1
            if stop.is_set():
                break
            dispatcher.handle_update(u)
    log.info("shutdown requested, stopped cleanly")
    return 0
