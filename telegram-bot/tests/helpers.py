import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from aihbot.store import open_db
from aihbot.devfixture import build_fixture
from aihbot.app import build
from aihbot.config import Config
from aihbot.telegram import TelegramError
from aihbot.handlers import RateLimiter

TOKEN = "123456789:" + "A" * 35


class FakeClient:
    def __init__(self):
        self.sent, self.edited, self.answered, self.fail = [], [], [], {}

    def send_message(self, chat_id, text, reply_markup=None):
        self._maybe("send"); self.sent.append((chat_id, text, reply_markup)); return {"message_id": 1}

    def edit_message_text(self, chat_id, message_id, text, reply_markup=None):
        self._maybe("edit"); self.edited.append((chat_id, message_id, text, reply_markup)); return {"message_id": message_id}

    def answer_callback_query(self, qid, text=None):
        self._maybe("answer"); self.answered.append((qid, text)); return True

    def _maybe(self, kind):
        if kind in self.fail:
            raise self.fail[kind]

    def last_text(self):
        if self.edited and (not self.sent or True):
            pass
        return (self.edited or self.sent)[-1][2]


def make(fixture=True, cfg=None, limiter=None):
    conn = open_db()
    ids = build_fixture(conn) if fixture else {}
    client = FakeClient()
    d = build(cfg or Config(), client, conn)
    if limiter is not None:
        d.limiter = limiter
    else:
        d.limiter = RateLimiter(max_events=10_000)
    return d, client, conn, ids


def msg(uid, text, chat_type="private", cid=None):
    return {"update_id": 1, "message": {"message_id": 5, "from": {"id": uid, "is_bot": False}, "chat": {"id": uid if cid is None else cid, "type": chat_type}, "text": text}}


def cbq(uid, data, mid=9):
    return {"update_id": 2, "callback_query": {"id": "q1", "from": {"id": uid, "is_bot": False}, "data": data, "message": {"message_id": mid, "chat": {"id": uid, "type": "private"}}}}


def all_buttons(markup):
    return [b for row in (markup or {}).get("inline_keyboard", []) for b in row]
