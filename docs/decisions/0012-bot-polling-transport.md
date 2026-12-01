# 0012 - Bot transport: long polling over urllib

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it.

## Context

The bot needs to receive updates. Webhooks need a public HTTPS endpoint and certificate handling. The owner budget is low and hosting is undecided.

## Decision proposed

Use `getUpdates` long polling through `urllib` (standard library), private chats only, with bounded retries, `retry_after` handling, a limit of consecutive failures before exit, and clean shutdown on SIGINT or SIGTERM. Per the Bot API, getUpdates and webhooks are mutually exclusive, so a later switch is a deployment change plus a small transport module.

## Consequences

- One process, no inbound port, works on a cheap VPS or a laptop for tests.
- Slightly higher latency than webhooks and no horizontal scaling.
- The client was never run against real Telegram in this phase.

## If rejected

Add a webhook receiver that feeds `Dispatcher.handle_update`; nothing else changes.
