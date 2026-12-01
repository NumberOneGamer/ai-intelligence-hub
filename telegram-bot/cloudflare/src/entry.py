"""Cloudflare Python Worker entry. Routes: POST /webhook (Telegram), GET /health. Cron: scheduled() runs maintain()."""
import json

from workers import WorkerEntrypoint, Response, fetch, handler

from aihbot_worker.config import Config
from aihbot_worker.cron import maintain
from aihbot_worker.db import Database
from aihbot_worker.telegram import TelegramClient, worker_http_post
from aihbot_worker.webhook import Webhook


def _build(env):
    cfg = Config(env)
    db = Database(env.DB)
    return cfg, db, TelegramClient(cfg.bot_token, worker_http_post(fetch), cfg.api_base)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = request.url.split("?")[0].split("/", 3)[-1] if "://" in request.url else request.url
        path = "/" + path.strip("/")
        if path == "/health":
            cfg = Config(self.env)
            return Response.json({"ok": True, "configured": not cfg.problems(), "billing_ready": cfg.billing_ready()})     # booleans only, no values
        if path == "/webhook":
            cfg, db, tg = _build(self.env)
            body = await request.text() if request.method == "POST" else None
            status, text = await Webhook(db, tg, cfg).handle(request.method, {"x-telegram-bot-api-secret-token": request.headers.get("x-telegram-bot-api-secret-token") or ""}, body)
            print(json.dumps({"evt": "webhook", "status": status, "d1": db.usage()}))      # counters only: no ids, no payloads, no tokens
            return Response(text, status=status)
        return Response("not found", status=404)

    async def scheduled(self, controller, env, ctx):
        cfg, db, tg = _build(self.env)
        summary = await maintain(db, tg, cfg)
        print(json.dumps({"evt": "cron", "summary": summary}))
