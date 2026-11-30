import unittest, json, io, urllib.error, threading, logging
from helpers import *
from aihbot.telegram import TelegramClient, TelegramError
from aihbot.config import redact, Config, ConfigError
from aihbot import app, logsetup
from aihbot.handlers import bot_commands


class Resp:
    def __init__(self, payload): self.b = json.dumps(payload).encode()
    def read(self): return self.b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def http_error(code, payload):
    return urllib.error.HTTPError("https://api.telegram.org/bot" + TOKEN + "/x", code, "err", {}, io.BytesIO(json.dumps(payload).encode()))


class Script:
    def __init__(self, *steps): self.steps, self.reqs = list(steps), []
    def __call__(self, req, timeout):
        self.reqs.append((req.full_url, json.loads(req.data.decode()), timeout))
        s = self.steps.pop(0)
        if isinstance(s, Exception): raise s
        return s


class Client(unittest.TestCase):
    def mk(self, *steps, **kw):
        sc = Script(*steps); sleeps = []
        return TelegramClient(TOKEN, opener=sc, sleep=sleeps.append, **kw), sc, sleeps

    def test_success_and_request_shape(self):
        c, sc, _ = self.mk(Resp({"ok": True, "result": {"id": 1}}))
        self.assertEqual(c.call("getMe"), {"id": 1}); self.assertTrue(sc.reqs[0][0].endswith("/getMe"))

    def test_429_honours_retry_after_then_succeeds(self):
        c, sc, sleeps = self.mk(http_error(429, {"ok": False, "error_code": 429, "description": "Too Many Requests", "parameters": {"retry_after": 3}}), Resp({"ok": True, "result": True}))
        self.assertTrue(c.call("sendMessage", {})); self.assertEqual(sleeps, [3.0])

    def test_retry_after_is_capped(self):
        c, sc, sleeps = self.mk(http_error(429, {"ok": False, "error_code": 429, "description": "x", "parameters": {"retry_after": 9999}}), Resp({"ok": True, "result": 1}), max_retry_after=30)
        c.call("x"); self.assertEqual(sleeps, [30.0])

    def test_5xx_and_network_errors_retry_bounded(self):
        c, sc, sleeps = self.mk(http_error(502, {"ok": False, "description": "Bad Gateway"}), urllib.error.URLError("down"), TimeoutError(), http_error(500, {"ok": False, "description": "boom"}), max_retries=3)
        with self.assertRaises(TelegramError): c.call("x")
        self.assertEqual(len(sc.reqs), 4); self.assertEqual(len(sleeps), 3)       # no infinite retry

    def test_4xx_not_retried(self):
        c, sc, sleeps = self.mk(http_error(400, {"ok": False, "error_code": 400, "description": "Bad Request: chat not found"}))
        with self.assertRaises(TelegramError) as cm: c.call("x")
        self.assertEqual((cm.exception.code, len(sc.reqs), sleeps), (400, 1, []))

    def test_ok_false_body_raises(self):
        c, sc, _ = self.mk(Resp({"ok": False, "error_code": 403, "description": "Forbidden: bot was blocked by the user"}))
        with self.assertRaises(TelegramError) as cm: c.call("x")
        self.assertEqual(cm.exception.code, 403)

    def test_token_never_in_errors(self):
        c, sc, _ = self.mk(urllib.error.URLError(f"cannot reach https://api.telegram.org/bot{TOKEN}/getMe"), max_retries=0)
        with self.assertRaises(TelegramError) as cm: c.call("getMe")
        self.assertNotIn(TOKEN, str(cm.exception)); self.assertNotIn(TOKEN, repr(cm.exception)); self.assertIsNone(cm.exception.__cause__)
        c, sc, _ = self.mk(http_error(401, {"ok": False, "error_code": 401, "description": f"Unauthorized {TOKEN}"}))
        with self.assertRaises(TelegramError) as cm: c.call("getMe")
        self.assertNotIn(TOKEN, str(cm.exception))

    def test_method_params(self):
        c, sc, _ = self.mk(Resp({"ok": True, "result": []}), Resp({"ok": True, "result": True}))
        c.get_updates(5, 30); p = sc.reqs[0][1]; self.assertEqual((p["offset"], p["timeout"], p["allowed_updates"]), (5, 30, ["message", "callback_query"]))
        c.set_my_commands(bot_commands()); self.assertEqual(len(sc.reqs[1][1]["commands"]), 12)


class ConfigAndSecrets(unittest.TestCase):
    def test_missing_or_bad_token(self):
        for env in ({}, {"AIH_BOT_TOKEN": ""}, {"AIH_BOT_TOKEN": "nonsense"}):
            with self.assertRaises(ConfigError): Config.from_env(env).require_token()
        self.assertEqual(Config.from_env({"AIH_BOT_TOKEN": TOKEN}).require_token(), TOKEN)

    def test_token_not_in_repr_and_redaction(self):
        cfg = Config.from_env({"AIH_BOT_TOKEN": TOKEN}); self.assertNotIn(TOKEN, repr(cfg)); self.assertNotIn(TOKEN, str(cfg))
        self.assertNotIn(TOKEN, redact(f"url https://api.telegram.org/bot{TOKEN}/getMe failed"))
        self.assertNotIn("987654321:" + "B" * 40, redact("987654321:" + "B" * 40))

    def test_logs_are_redacted_json_and_have_no_user_text(self):
        buf = io.StringIO(); log = logsetup.setup("INFO", TOKEN, buf)
        log.error("failed calling bot%s/getMe", TOKEN); logsetup.event(log, logging.INFO, "update", n=1, note=f"t={TOKEN}")
        out = buf.getvalue(); self.assertNotIn(TOKEN, out)
        for line in out.strip().splitlines(): json.loads(line)

    def test_config_validation(self):
        for env in ({"AIH_ENV": "staging"}, {"AIH_POLL_TIMEOUT": "abc"}, {"AIH_POLL_TIMEOUT": "0"}, {"AIH_POLL_TIMEOUT": "99"}, {"AIH_LOG_LEVEL": "LOUD"}):
            with self.assertRaises(ConfigError): Config.from_env(env)

    def test_repo_has_no_token_like_string_or_env_file(self):
        import pathlib, re
        root = pathlib.Path(__file__).resolve().parents[2]
        pat = re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")
        for p in list(root.glob("telegram-bot/**/*.py")) + list(root.glob("**/*.md")) + list(root.glob("research-engine/**/*.json")):
            if p.name == "test_telegram_app.py": continue
            self.assertIsNone(pat.search(p.read_text(errors="ignore")), str(p))
        self.assertFalse(list(root.glob("**/.env")))


class Runner(unittest.TestCase):
    class Fake:
        def __init__(self, batches, fail_after=None):
            self.batches, self.offsets, self.cmds, self.sent, self.fail_after = list(batches), [], None, [], fail_after
        def get_me(self): return {"username": "aih_test_bot"}
        def set_my_commands(self, c): self.cmds = c
        def get_updates(self, offset, timeout):
            self.offsets.append(offset)
            if self.fail_after is not None: raise TelegramError("net", None)
            if not self.batches: self.stop.set(); return []
            return self.batches.pop(0)
        def send_message(self, chat_id, text, reply_markup=None): self.sent.append(text)
        def edit_message_text(self, *a, **k): pass
        def answer_callback_query(self, *a, **k): pass

    def cfg(self):
        return Config(token=TOKEN, db_path=":memory:", poll_timeout=1)

    def test_polling_offsets_commands_and_graceful_stop(self):
        stop = threading.Event(); f = self.Fake([[{**msg(7, "/help"), "update_id": 10}], [{**msg(7, "/terms"), "update_id": 11}]]); f.stop = stop
        rc = app.run(self.cfg(), client=f, stop=stop, install_signals=False, sleep=lambda s: None)
        self.assertEqual(rc, 0); self.assertEqual(f.offsets, [None, 11, 12]); self.assertEqual(len(f.sent), 2)
        self.assertEqual([c for c, _ in f.cmds], [c for c, _ in bot_commands()])

    def test_exits_nonzero_after_bounded_failures(self):
        f = self.Fake([], fail_after=0); f.stop = threading.Event(); sleeps = []
        rc = app.run(self.cfg(), client=f, stop=f.stop, install_signals=False, sleep=sleeps.append)
        self.assertEqual(rc, 1); self.assertEqual(len(f.offsets), app.MAX_CONSECUTIVE_FAILURES)

    def test_bad_update_does_not_stop_loop(self):
        stop = threading.Event(); f = self.Fake([[{"update_id": 1, "message": None}, {**msg(7, "/help"), "update_id": 2}]]); f.stop = stop
        app.run(self.cfg(), client=f, stop=stop, install_signals=False, sleep=lambda s: None); self.assertEqual(len(f.sent), 1)

    def test_missing_token_refuses_to_start(self):
        with self.assertRaises(ConfigError): app.run(Config(token=""), client=object(), install_signals=False)
