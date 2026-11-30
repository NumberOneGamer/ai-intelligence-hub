# 03 Cross-phase consistency audit

Authority rule used: current code and executed tests beat documents; the newest owner-recorded decision beats older proposals; where intended behavior is not unambiguously approved, an owner decision item is created instead of a correction. Business-policy conflicts were not resolved by guessing.

## Contradictions found

| ID | Affected | Inconsistency | Authoritative source | Action |
| --- | --- | --- | --- | --- |
| C-01 | root `README.md` | Status section listed Phases 1 to 4 as the latest; ADR table said "0002 to 0012 proposed". ADR files show 0002, 0005, 0007, 0008, 0011, 0014 Accepted | ADR files | **Corrected** in README (status text only; no ADR changed) |
| C-02 | `telegram-bot/README.md` | Test count 88 in the first command comment; suite is 159 | test run | **Corrected** |
| C-03 | Phase 1 (`weekly publications 7`, daily discoveries) vs Phase 6 doc 16 (3 posts per week) | cadence | Phase 6 doc 16 is the later recorded value, but Phase 1 was an owner-locked document | Owner decision OD-09 (already registered). Not changed. |
| C-04 | Phase 1 (support reply within 24h) vs Terms draft ("[3 business days]") | support SLA | none approved | OD-11. Not changed. |
| C-05 | Phase 1 (AI Insider about $4.99 per month, hypothesis) vs recorded 250 Stars (about 3.25 USD net per Phase 9 doc 02) | price | no confirmed price | OD-02. `AIH_PREMIUM_STARS_PRICE` has no default, so no price exists in code. |
| C-06 | Phase 1 (daily curated discoveries for paid tier) vs Premium cadence "up to 2 per week" | promised premium cadence | none confirmed | OD-10 |
| C-07 | Terms draft and bot `/terms` vs retention | billing history on deletion is open | none | OD-08 |
| C-08 | Phase 5 `premium.env.example` says do not set; Phase 6 and 7 env examples reuse `AIH_PREMIUM_CHANNEL_ID`, `AIH_ADMIN_USER_IDS` | env naming overlap across components | code | Documented in [07](07-environment-configuration-reference.md). `AIH_PUB_PREMIUM_CHANNEL_ID` falls back to `AIH_PREMIUM_CHANNEL_ID`. |
| C-09 | ADR 0013 (billing), 0015 (publishing), 0016 (admin) Proposed while code implementing them exists | code ahead of approval | ADR files | Kept Proposed; OD register |
| C-10 | Phase 7 doc says editors can approve in dashboard is an open question; `rbac.py` gives EDITOR no `editorial.approve` (ADMIN and OWNER have it); session fact: his approval covered the Phase 7 editors/approve decision | the decision was already made | `rbac.py` matches "editors cannot approve" | Consistent in code. Docs left as written. |
| C-11 | Phase 8 L-01 wording vs Phase 9 doc 02 | none; consistent | | |
| C-12 | docs that cite 49 claims | counts not re-queryable (database not in repo) | Phase 3 report | NOT VERIFIED |

## Consistency matrix (checked in Phase 10)

| Area | Check | Result | Basis |
| --- | --- | --- | --- |
| Business vs billing | membership duration | `AIH_PREMIUM_DURATION_DAYS=30` in example matches 30-day decision; code takes it from env | config.py, env example |
| Billing vs refunds | refund state transitions | refund states exist; refund processing disabled by default; policy not implemented in code | doc 02 section A, Phase 5 report |
| Access rules | public vs Premium | publishing separates `audience` PUBLIC/PREMIUM; bot content eligibility requires VERIFIED unexpired claims | `states.py`, doc 04 of Phase 4 |
| Payment identity | uniqueness | `UNIQUE` on `internal_reference`, `telegram_payment_payload`, `telegram_charge_id` in DDL | doc 08 |
| Identity | Telegram user id | integer id across `bot_user`, `billing_*`, `admin_account`; billing `user_id` deliberately not an FK | doc 08 |
| Claim and evidence | references | `claim_evidence` junction with FKs; foreign keys enforced by `connect()` | schema, doc 09 |
| Audit | traceability | `audit_event`, `billing_audit_event`, `pub_history`, `admin_audit`, `admin_role_history`; append-only triggers exist on `billing_audit_event`, `pub_history`, `admin_audit`, `admin_role_history`, `admin_note`; the bot `audit_event` table has none (append-only by convention, doc 19 TD-07); `billing_payment` has no-delete, immutability, status-guard and charge-once triggers | doc 08 |
| Admin authz | server-side | RBAC checked in `AdminBackend`, not only templates (rbac.py docstring; 126 tests) | rbac.py |
| Secrets | handling | tokens read from environment only; example files hold placeholders; tree and history scan found no token, key or private invite link (see [14](14-final-security-review.md)) | scan |
| Operations | deployment instructions | there is no deployment config in the repo; docs describe a VPS plan only (OD-14) | file listing |
| Operations | scheduled jobs | bot maintenance loop, publishing `worker-once`, expiry `run_expiration`: no scheduler is installed anywhere | code |
| Operations | backups | documented as "not built" in Phase 9 doc 13 | doc 13 |
| Operations | monitoring | dashboard `health` and alerts read the database only; no external monitor | `health.py` |
