# 14 Deployment readiness

**No deployment environment exists.** There is no host, no production database, no running services. All items below are NOT VERIFIED because there is nothing to inspect. Phase 9 did not deploy or touch production.

| Check | Status | Evidence or gap |
| --- | --- | --- |
| Required environment variables | Documented in `.env.example` files; not set anywhere | gap: no host |
| Secret management | Bot token is in the owner's vault (reported); not injected into any host | NOT VERIFIED |
| Database persistence | SQLite file, location not chosen | OD-14, ADR 0004 |
| Migration execution | Tested 3 times on a fresh disposable file DB (Phase 8). Not on a copy of real data | L-06 |
| Background workers | Code exists; no scheduler and no worker lease (L-02, L-03) | blocker |
| Logging | `logsetup.py` exists; no destination, rotation or review process | gap |
| Health checks | Dashboard `/health` does a DB read and `PRAGMA quick_check` (Phase 7, synthetic) | not on a real host |
| Backup configuration | none | gap |
| Restart behavior | none (no supervisor) | gap |
| Resource limits | not assessed; load and concurrency NOT TESTED | gap |
| Monitoring and alerting | none | gap |
| TLS for dashboard | required, not set | gap |

Recommended deployment shape for the owner to approve (OD-14): one small VPS, bot and workers as supervised services, SQLite with daily off-host backup for beta, dashboard reachable only behind TLS or over an SSH tunnel, secrets in environment files with mode 600. This is a recommendation, not a decision.
