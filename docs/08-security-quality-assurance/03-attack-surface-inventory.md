# 03 Attack surface inventory

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

| Surface | Entry | Auth | State |
| --- | --- | --- | --- |
| Telegram bot long polling (`app.py`) | Telegram updates: `message` text, `callback_query` | Telegram user id; rate limiter | Mocked only. Not deployed |
| Bot payments (`payments.py`) | `pre_checkout_query`, `successful_payment` | Telegram | Not wired into `app.py` (L-01). Startup refuses when premium config is set |
| Bot admin commands (`admin.py`) | text commands | Owner/admin allowlist | Mocked tests |
| Join requests (`membership.py`) | `chat_join_request` | Identity-bound | Not wired |
| Billing outbox (`outbox.py`) | DB rows | local | Not wired |
| Publishing service and worker | Python API, dashboard actions | Admin allowlist (now fail closed) | `AIH_PUB_ENABLED` unset |
| Admin dashboard (`web.py`) | HTTP, stdlib WSGI | Session cookie, CSRF, RBAC | Synthetic data; not deployed |
| Dashboard CLI | `create-owner`, `init-db`, `check-config`, `metric-dictionary`, `serve` | Local shell | No password reset command |
| Research fetcher | Outbound HTTPS to arbitrary source URLs | n/a | SSRF guarded |
| LLM provider | Outbound HTTPS | API key from env | Mocked only; no live call |
| SQLite DB | local file | OS permissions | one shared file |
| Config / env | `*.env.example` placeholders | n/a | No secrets tracked |
| Git repo | public GitHub | n/a | No secrets; author email exposure |

No inbound network listener exists except the dashboard (`serve`), which binds only when started by the operator.
