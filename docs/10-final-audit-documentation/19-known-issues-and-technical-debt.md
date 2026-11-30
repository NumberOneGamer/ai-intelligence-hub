# 19 Known issues and technical debt

Open launch blockers: L-01 (P1), L-02, L-03, L-04, L-06 (details in docs 02 and 14). Security findings P8-F09 to F18 are listed in doc 14. Additional items from the Phase 10 audit:

| ID | Item | Impact | Proposed handling |
| --- | --- | --- | --- |
| TD-01 | `AIH_DB` defaults differ by component; `aihpub` with no `AIH_DB` uses an in-memory database | silent data split or no-op commands | unify (OD-24) |
| TD-02 | Opening the DB through `publishing.open_db` (used by `aihpub` and `aihadmin`) creates billing tables too | unexpected tables in a DB; harmless but surprising | document (done); decide later |
| TD-03 | No linter, type checker, CI, lockfile or root test runner | quality regressions go unnoticed | OD-21, OD-25 |
| TD-04 | Research database (claims, evidence) is not in the repo; 13 real-data tests skip on a clean clone | claim counts cannot be re-verified from a clone | owner decides where to keep a backup of it |
| TD-05 | Tests create `research-engine/research-data/research.db` | stray local file (git-ignored) | cleaned in Phase 10; delete if it reappears |
| TD-06 | Schema applied by `executescript` with no version table (except admin and bot meta) | hard to roll forward or back | add real migrations before Stage C |
| TD-07 | Bot `audit_event` has no append-only triggers (the others do) | audit tampering possible by anyone with DB write access | consider triggers in a later phase |
| TD-08 | Older docs (Phase 4, 5, 8, 9 READMEs and ADR table text) contain superseded counts and statuses | confusion | kept for history; root README corrected; later documents supersede earlier ones |
| TD-09 | Dashboard `/act` and export routes are covered by unit tests, not browser-tested | UI defects possible | manual test before deploying |
| TD-10 | SQLite file shared by bot, worker and dashboard, journal `delete` | lock contention | PostgreSQL decision (ADR 0004, OD-26) |
| TD-11 | `create-owner` prints password to stdout | leakage into logs if captured | operator procedure (doc 15) |
| TD-12 | Git history contains the owner's gmail address as commit author for 2 commits | privacy (OD-20) | owner decision; no rewrite performed |

Not defects: mocked-only coverage is a documented limitation, not a bug.
