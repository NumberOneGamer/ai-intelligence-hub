# 0016 Admin dashboard as a standard-library WSGI app

Date: 2026-12-01
Status: Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it. Does not accept any other ADR.

## Context
Phase 7 needs an admin and analytics surface. The stack is Python 3 standard library, SQLite and unittest (ADR 0006 is still Proposed).

## Options
1. Web framework plus JavaScript front end. Adds dependencies, a build step and a larger attack surface.
2. Server-rendered HTML on a stdlib WSGI app, no JavaScript, same SQLite file. Recommended.
3. Telegram-only admin commands. Already exist from Phase 5; poor for tables and exports.

## Consequences
Option 2: no new dependency, strict CSP, small surface. Limits: no live charts, `wsgiref` is not a production server, so remote use needs a reverse proxy with HTTPS (not provided). Writes go only through existing services. If ADR 0004 (PostgreSQL) is accepted the dashboard SQL needs review.
