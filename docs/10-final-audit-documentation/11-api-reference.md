# 11 API reference

AI Intelligence Hub exposes **no public API and no webhooks.** The only HTTP server is the admin dashboard (HTML pages, no JSON API). The bot uses outbound long polling. Nothing here was exposed to a network in Phase 10; the dashboard binds to loopback by default.

## Admin dashboard routes (`admin-dashboard/aihadmin/web.py`)

Authentication: session cookie from `POST /login` (scrypt password check, per-username and per-IP lockout, new token each login). Every POST except login needs the per-session CSRF token. Cookies are SameSite=Strict and Secure by default. Response headers include a restrictive Content-Security-Policy (`default-src 'none'` ...). Rate limiting keys on `REMOTE_ADDR` (P8-F11). Error behavior: 401 on bad login, redirects to login when unauthenticated, 400 on bad bodies (negative Content-Length, P8-F08).

| Method | Route | Permission (RBAC) |
| --- | --- | --- |
| GET, POST | `/login` | none (login form with expiring token) |
| POST | `/logout` | session |
| GET | `/` | overview.view |
| GET | `/users` | users.view |
| GET | `/memberships` | memberships.view |
| GET | `/payments` | payments.view |
| GET | `/refunds` | refunds.view |
| GET | `/content` | content.view |
| GET | `/editorial` | editorial.view |
| GET | `/publishing` | publishing.view |
| GET | `/channels` | channels.view |
| GET | `/research` | research.view |
| GET | `/analytics` | analytics.view |
| GET | `/health` | health.view |
| GET | `/audit` | audit.view |
| GET | `/settings` | settings.view |
| POST | `/act/<name>` | per action, checked in `AdminBackend`. High-risk actions (`memberships.change`, `refunds.review`, `refunds.process`, `admins.manage`, `settings.change`) need a reason (min 5 chars), confirm flag and write an audit event |

Actions: `membership_grant membership_suspend membership_reinstate refund_review refund_process pub_submit pub_approve pub_revoke pub_schedule pub_reschedule pub_cancel_job pub_retry_job note_add alert_ack set_origin admin_create admin_role admin_status admin_reset`. Exports (`export.*` permissions) exist in `exports.py`; their route wiring was not individually exercised in Phase 10 (NOT VERIFIED beyond the unit tests).

Roles (counts from `rbac.py`): OWNER 35 permissions, ADMIN 27, EDITOR 12, VIEWER 8. EDITOR has `editorial.edit` and `publishing.manage` but not `editorial.approve`.

## Outbound only

Telegram Bot API calls from `telegram.py` (see [12](12-integrations-reference.md)). No inbound webhook.
