# 01 Admin dashboard architecture

Status: Phase 7 delivered for owner review. Python 3.10 standard library only (ADR 0016, Proposed).

## Shape
Server-rendered HTML with no JavaScript, served by a WSGI app (`admin-dashboard/aihadmin/web.py`) on `wsgiref`, bound to loopback by default.
It reads the same SQLite file as the bot and publishing packages. It adds only `admin_*` tables.

```
 browser --HTTP--> web.py (routes, CSRF, headers, escaping)
                      |
                   backend.py  <- every call: rbac check -> reason/confirm gate -> audit
                      |  reads: SQL (analytics.py, health.py, alerts.py, exports.py)
                      |  writes: ONLY through existing services
                      v
   AdminService / MembershipService / RefundService (Phase 5, aihbot)
   PublishingService / AdminPublishingService      (Phase 6, aihpub)
   admin_* tables (accounts, sessions, audit, notes, alerts, heartbeat, meta)
```

## Boundaries
- Reads of bot, billing, research and publishing tables are plain SELECTs.
- State changes call the Phase 5/6 services. The dashboard never writes `billing_*`, `pub_*`, research or `bot_*` tables itself.
- The dashboard account must be linked to a Telegram id in `AIH_ADMIN_USER_IDS`, otherwise no backend state change is possible (`Backend._tg`).
- Refund processing is wired disabled (no Telegram client, no policy). See doc 06.
- Nothing is deployed. Nothing is posted.

## Navigation map
- Overview `/` needs `overview.view`
- Users `/users` needs `users.view`
- Memberships `/memberships` needs `memberships.view`
- Payments `/payments` needs `payments.view`
- Refunds `/refunds` needs `refunds.view`
- Content Library `/content` needs `content.view`
- Editorial Queue `/editorial` needs `editorial.view`
- Publishing `/publishing` needs `publishing.view`
- Channels `/channels` needs `channels.view`
- Research `/research` needs `research.view`
- Analytics `/analytics` needs `analytics.view`
- System Health `/health` needs `health.view`
- Audit Logs `/audit` needs `audit.view`
- Settings `/settings` needs `settings.view`

## Data flow (analytics)
bot_user, billing_*, tool/claim/research tables, pub_* -> SQL aggregation per request (no cache, no background job) -> metric rows with id, value, unit, status (OK, NO_DATA, UNAVAILABLE) -> HTML cards or CSV/JSON export, always tagged with the data origin.

## Files
`__main__`, `cli`, `config`, `db`, `admin_schema.sql`, `rbac`, `auth`, `auditlog`, `backend`, `analytics`, `metrics`, `health`, `alerts`, `exports`, `web`, `wiring`.
