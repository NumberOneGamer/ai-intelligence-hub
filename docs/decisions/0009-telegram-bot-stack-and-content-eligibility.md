# 0009 - Telegram bot stack and content eligibility

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it.

## Context

Phase 4 needs a bot now. ADR 0004 (PostgreSQL) and ADR 0006 (Python standard library and SQLite) are both Proposed and unanswered. Phase 3 has zero VERIFIED claims. Phase 2 defines workflow and editorial states but no single query for what a bot may show.

## Decision proposed

1. Build the bot in Python 3 standard library, reusing the Phase 3 package `aih` and the same SQLite file. No second database, no framework, no paid service.
2. A tool is public only if it is APPROVED or PUBLISHED, not illustrative, VERIFIED or PARTIALLY_VERIFIED, and has VERIFIED unexpired `description` and pricing claims. Every fact shown is a VERIFIED claim statement.
3. Add three content tables (`workflow`, `resource`, `premium_preview`) in `telegram-bot/aihbot/schema.sql`, mirroring Phase 2 doc 03 for the fields shown, empty until an editorial process fills them.

## Consequences

- Runs anywhere with `python3`. Same single-writer limits as ADR 0006.
- If ADR 0004 is accepted, the bot's SQL (small, parameterised) and the `bot_*` tables port with the engine.
- The strict rule means an empty bot until a human verifies claims and approves tools. That is intended.
- If the owner prefers a looser rule (for example to show clearly labelled unverified previews), that is a new decision; the code would need a separate labelled path, not a changed meaning of "verified".

## If rejected

Replace `store.py` and the SQL in `content.py` and `users.py`. Screens, handlers, access rules and tests are storage-agnostic.
