# 15 Operations and recovery handbook

Nothing is deployed, so none of this has been exercised in production. Commands marked VERIFIED were run on a temporary database in Phase 10. Everything else is NOT VERIFIED. **A documented backup is not a running backup and a documented restore is not a tested restore: neither exists as an operating fact.** The earlier, longer draft is [Phase 9 doc 13](../09-launch-growth/13-operational-handbook.md) and the incident draft is [Phase 8 doc 19](../08-security-quality-assurance/19-incident-response-runbook.md); this page does not replace them, it states what is actually possible.

Authorization legend: **OWNER** needs the owner's decision; **CRED** needs production credentials; **EXT** touches Telegram or another external service; **MANUAL** a human must do it.

| Procedure | Steps | Needs |
| --- | --- | --- |
| Validate configuration | `python3 -m aihbot check`; `python3 -m aihpub check`; `python3 -m aihadmin check-config` (VERIFIED) | none |
| Start bot | `AIH_BOT_TOKEN=... python3 -m aihbot run` (NOT VERIFIED). No service file or supervisor exists | CRED, EXT |
| Stop bot | SIGINT/SIGTERM; logs "shutdown requested, stopped cleanly" (seen in tests) | |
| Restart | stop, then start. Updates in flight at the stop can be lost because offset is advanced before handling (L-01) | |
| Initialize database | `aihpub init-db`, `aihadmin init-db` with `AIH_DB` set (VERIFIED on temp file). Back up first | OWNER for production |
| Backup | no job exists. Method to adopt (NOT VERIFIED): `sqlite3 "$AIH_DB" ".backup /secure/path/aih-$(date +%F).db"`; copy off host, encrypt (file holds user ids and billing records) | MANUAL |
| Verify backup | open the copy and run `PRAGMA integrity_check;` (NOT VERIFIED). Dashboard `health` uses `PRAGMA quick_check` on the live file | |
| Restore | stop all writers, replace the file, run the three `check` commands. Never tested; rehearse on a copy before real use | OWNER |
| Research operations | `python3 -m aih.cli --db "$AIH_DB" ...` (see doc 06). Human verification is `verify --reviewer NAME --i-opened-the-source` | MANUAL |
| Editorial review and publishing | via dashboard actions `pub_submit`, `pub_approve`, `pub_schedule`; worker `aihpub worker-once` with `AIH_PUB_ENABLED=true`. Owner's OK is required per post (session fact) | OWNER, CRED, EXT |
| Failed or uncertain publishes | `python3 -m aihpub failed` (VERIFIED). UNCERTAIN means a send may have happened: check the channel by hand. No reconciliation action exists (OD-18) | MANUAL |
| Billing monitoring, reconciliation, refund escalation | no live billing. Dashboard `/payments` and `/refunds` read stored data only. Refund processing is disabled by default and has no approved implementation | OWNER |
| Membership reconciliation | entitlement is time-checked on read; `run_expiration` has no scheduler (L-03) | MANUAL |
| Log inspection | bot and dashboard write JSON-lines logs to stderr; redirect to a file you control. No log shipping | |
| Credential compromise | revoke the bot token in BotFather, set the new one only in the environment, review `admin_audit`. Rotating is an owner action and was not done | OWNER, CRED, EXT |
| Service outage / recovery | restart processes; restore latest verified backup if the file is damaged; reconcile uncertain publications by hand | MANUAL |
| Dashboard admin recovery | no unlock CLI exists for a locked-out owner (P8-F09); an admin reset action exists for other accounts | OWNER |

Generated owner passwords are printed once by `create-owner`; run it only in a private terminal.
