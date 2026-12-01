#!/usr/bin/env python3
"""Telegram webhook operations: info | set | delete. DRY RUN by default: prints the exact request (token masked) and sends nothing.
Add --execute to really call Telegram. This script is NOT run by the Phase 11 work; only the owner, after a separate go.

  TELEGRAM_BOT_TOKEN=... TELEGRAM_WEBHOOK_SECRET=... python3 webhook_ops.py set https://<worker>.workers.dev/webhook [--execute]
  TELEGRAM_BOT_TOKEN=... python3 webhook_ops.py info [--execute]
  TELEGRAM_BOT_TOKEN=... python3 webhook_ops.py delete [--execute] [--drop-pending-updates]

Rules: tokens come from the environment only, never argv, never printed. Pending updates are KEPT unless --drop-pending-updates is given
explicitly (they may contain paid invoices that must still be fulfilled)."""
import json, os, sys, urllib.request


def call(token, method, body, execute):
    masked = "https://api.telegram.org/bot<TOKEN>/" + method
    shown = {k: ("<SECRET>" if k == "secret_token" else v) for k, v in body.items()}
    if not execute:
        print("DRY RUN (nothing sent): POST %s\n%s" % (masked, json.dumps(shown, indent=2)))
        return
    req = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (token, method), data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    print(json.dumps(data, indent=2))


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if not args or args[0] not in ("info", "set", "delete"):
        raise SystemExit(__doc__)
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    execute = "--execute" in flags
    if execute and not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set")
    if args[0] == "info":
        call(token, "getWebhookInfo", {}, execute)
    elif args[0] == "set":
        secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
        if len(args) != 2 or not args[1].startswith("https://") or not args[1].rstrip("/").endswith("/webhook"):
            raise SystemExit("usage: set https://<host>/webhook")
        if not (16 <= len(secret) <= 256) or not all(ch.isalnum() or ch in "_-" for ch in secret):
            raise SystemExit("TELEGRAM_WEBHOOK_SECRET must be 16-256 chars of A-Z a-z 0-9 _ -")
        call(token, "setWebhook", {"url": args[1], "secret_token": secret, "allowed_updates": ["message", "pre_checkout_query", "chat_join_request", "callback_query"], "max_connections": 10}, execute)
    else:
        call(token, "deleteWebhook", {"drop_pending_updates": "--drop-pending-updates" in flags}, execute)


if __name__ == "__main__":
    main(sys.argv[1:])
