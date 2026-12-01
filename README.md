# AI Intelligence Hub

Curated AI tools. Practical workflows. Real productivity.

A planned Telegram-first membership business for discovering useful AI tools and learning how to apply them. **This repository is a prototype and a set of plans. Nothing is deployed, published, launched or selling.** Final audit and handover: [docs/10-final-audit-documentation/](docs/10-final-audit-documentation/01-final-project-overview.md).

## Who it serves

Freelancers, solopreneurs, creators and independent developers, worldwide, in English (Phase 1, [docs/01-business-foundation.md](docs/01-business-foundation.md)).

## Product surfaces and current implementation status

| Surface | Status at audit commit `e6156d5` |
| --- | --- |
| Research engine (`research-engine/`) | Implemented, 84 tests. 13 tools researched, 0 verified claims |
| Free Telegram bot (`telegram-bot/`) | Implemented, 159 tests (mocked Telegram). Shows no tools until claims are verified |
| Premium and Stars billing (`telegram-bot/aihbot/billing*.py` etc.) | Offline, mock-tested, **not wired to the bot, not production ready** |
| Publishing (`publishing/`) | Mock-tested, disabled by default, nothing posted |
| Admin dashboard (`admin-dashboard/`) | Tested with synthetic data, never deployed |
| Public and private Telegram channels | Exist (per project records); no content published |

Phase 4 is accepted by the owner. Phases 5 to 9 are not accepted. Commercial launch is blocked ([readiness](docs/10-final-audit-documentation/18-production-readiness-assessment.md), [owner decisions](docs/10-final-audit-documentation/17-owner-decision-register.md)).

## Architecture

Four Python programs share one SQLite file. See [04 architecture](docs/10-final-audit-documentation/04-final-system-architecture.md), [08 schema](docs/10-final-audit-documentation/08-database-schema-reference.md), [09 ERD](docs/10-final-audit-documentation/09-entity-relationship-diagram.md).

## Technology stack

Python 3.10+ standard library only, SQLite, Telegram Bot API (outbound only), optional OpenAI-compatible LLM endpoint (never run live). No third-party packages, no Docker, no CI.

## Repository structure

```
research-engine/   admin-dashboard/   telegram-bot/   publishing/   security-tests/   docs/
```
Details: [05 repository structure](docs/10-final-audit-documentation/05-repository-structure.md).

## Prerequisites, installation, configuration, database, running

Python 3.10+, git. No install step. Configuration is environment variables only ([07 reference](docs/10-final-audit-documentation/07-environment-configuration-reference.md)); never commit a real `.env`. Databases are created on first use; set one `AIH_DB` for all components. Step-by-step commands: [06 developer setup](docs/10-final-audit-documentation/06-developer-setup-guide.md).

## Running tests

```bash
(cd research-engine && python3 -m unittest discover -s tests)    # 84 (13 skipped without the real research db)
(cd telegram-bot && python3 -m unittest discover -s tests)       # 159
(cd publishing && python3 -m unittest discover -s tests)         # 81
(cd admin-dashboard && python3 -m unittest discover -s tests)    # 126
python3 -m unittest discover -s security-tests                   # 16
```
Results and classification: [13 testing baseline](docs/10-final-audit-documentation/13-testing-and-quality-baseline.md). These are mocked or synthetic; none used real Telegram, payments or an LLM.

## Research engine usage and administrative operations

[research-engine/README.md](research-engine/README.md) and doc 06. Admin operations: dashboard ([11 routes](docs/10-final-audit-documentation/11-api-reference.md)) and the CLIs; handbook in [15](docs/10-final-audit-documentation/15-operations-and-recovery-handbook.md).

## Deployment, security and known limitations

No deployment configuration exists. Security status and open findings: [14](docs/10-final-audit-documentation/14-final-security-review.md). Known issues: [19](docs/10-final-audit-documentation/19-known-issues-and-technical-debt.md). Main limits: no payment receipt handling (L-01), no verified content, no backups or monitoring, no legal review of terms.

## Documentation index

| Doc | Contents |
| --- | --- |
| [docs/10-final-audit-documentation/](docs/10-final-audit-documentation/01-final-project-overview.md) | Final audit, handover and report ([PHASE-10-REPORT.md](docs/10-final-audit-documentation/PHASE-10-REPORT.md)) |
| [docs/01-business-foundation.md](docs/01-business-foundation.md) | Phase 1 business baseline |
| [docs/02-content-infrastructure/](docs/02-content-infrastructure/README.md) | Phase 2 content system specs |
| [docs/03-ai-research-engine/](docs/03-ai-research-engine/PHASE-3-REPORT.md) | Phase 3 |
| [docs/04-telegram-bot-core/](docs/04-telegram-bot-core/PHASE-4-REPORT.md) | Phase 4 |
| [docs/05-premium-monetization/](docs/05-premium-monetization/PHASE-5-REPORT.md) | Phase 5 |
| [docs/06-channel-publishing/](docs/06-channel-publishing/PHASE-6-REPORT.md) | Phase 6 |
| [docs/07-admin-analytics/](docs/07-admin-analytics/PHASE-7-REPORT.md) | Phase 7 |
| [docs/08-security-quality-assurance/](docs/08-security-quality-assurance/PHASE-8-REPORT.md) | Phase 8 |
| [docs/09-launch-growth/](docs/09-launch-growth/PHASE-9-REPORT.md) | Phase 9 |
| [docs/11-owner-policies/](docs/11-owner-policies/01-owner-answers-2026-12-01-monetisation-support-hosting.md) | Owner answers: price, refund, terms, privacy, free hosting (drafts, not legal advice) |
| [docs/decisions/](docs/decisions/) | ADRs 0001 to 0016. Statuses are in each file; the table in [owner register](docs/10-final-audit-documentation/17-owner-decision-register.md) is current |

Earlier phase documents are kept as written. Where they disagree with doc 10, doc 10 supersedes them ([03 consistency audit](docs/10-final-audit-documentation/03-cross-phase-consistency-audit.md)).

## Support and contribution

Single owner and operator. First commercial goal: 10 to 15 paying members, not started. No contribution process exists; open an issue or contact the owner. The repository is public until the remaining work is finished; do not add secrets, channel invite links or real user data.

## Phase 11: Cloudflare Workers + D1 (PARTIAL, not deployed)
See `docs/hosting/PHASE_11_FINAL_REPORT.md`. Worker code: `telegram-bot/cloudflare/`. Run its tests with `(cd telegram-bot/cloudflare && python3 -m unittest discover -s tests)` (51).
