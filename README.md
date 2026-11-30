# AI Intelligence Hub

Curated AI tools. Practical workflows. Real productivity.

A global, Telegram-first membership platform for discovering useful AI tools and learning how to apply them.

- **Audience:** global (freelancers, solopreneurs, creators, independent developers)
- **Language:** English
- **Main interface:** Telegram Bot
- **Free surface:** public Telegram channel
- **Paid product:** private premium channel (Telegram Stars)
- **Content model:** hybrid (AI-assisted research + human verification + editorial approval)

## Status

Phase 1 (Business Foundation) complete. Phase 2 (Content Infrastructure and Editorial System) documentation delivered; see [PHASE-2-REPORT.md](docs/02-content-infrastructure/PHASE-2-REPORT.md). Phase 3 (AI Research Engine) delivered for owner review: research engine code plus 13 researched tools, unpublished drafts and full report in [PHASE-3-REPORT.md](docs/03-ai-research-engine/PHASE-3-REPORT.md); nothing is verified or published. Phase 4 (Telegram Bot Core) delivered for owner review: working bot code (tested with mocked Telegram only, never run against the real service) and the report in [PHASE-4-REPORT.md](docs/04-telegram-bot-core/PHASE-4-REPORT.md); the bot shows no tools yet because no claim is verified.

## Documentation

| Doc | Contents |
| --- | --- |
| [docs/01-business-foundation.md](docs/01-business-foundation.md) | Phase 1 baseline: business model, pricing hypothesis, audience, positioning, content strategy, product definition, MVP scope, financial model, acquisition, budget, compliance, success metrics |
| [docs/decisions/](docs/decisions/) | Decision records (0001 accepted; 0002 to 0012 proposed, awaiting owner approval) |
| [docs/02-content-infrastructure/](docs/02-content-infrastructure/README.md) | Phase 2: content architecture, tool and workflow data models, taxonomy, rating system, sources, editorial workflow, templates, quality, lifecycle, calendar, database spec, acceptance criteria |
| [docs/03-ai-research-engine/](docs/03-ai-research-engine/PHASE-3-REPORT.md) | Phase 3: evaluation protocols, research engine architecture, source collection, claim and evidence verification, extraction and drafts, operations, security, tests, real-world research results, acceptance criteria, phase report |
| [docs/04-telegram-bot-core/](docs/04-telegram-bot-core/PHASE-4-REPORT.md) | Phase 4: bot architecture, commands and navigation, onboarding, tool discovery and search, workflows and resources, access control, user data and privacy, message design, error handling, analytics events, testing, deployment, acceptance criteria, phase report |
| [telegram-bot/](telegram-bot/README.md) | Phase 4 code: Telegram bot (Python 3 standard library), 159 tests |
| [publishing/](publishing/README.md) | Phase 6 code: channel and publishing system (Python 3 standard library), 81 tests |
| [admin-dashboard/](admin-dashboard/README.md) | Phase 7 code: admin and analytics dashboard (Python 3 standard library), 126 tests |
| [research-engine/](research-engine/README.md) | Phase 3 code: research engine (Python 3 standard library, SQLite), 84 tests, research data exports and unpublished drafts |

## First commercial goal

10-15 paying members.


## Phase 5: offline premium foundations (PARTIAL, not launched)

See [Phase 5 report](docs/05-premium-monetization/PHASE-5-REPORT.md). Billing services and mock-only tests are in `telegram-bot/aihbot/`; no live checkout or production migration is enabled. `/paysupport` is available. Owner acceptance, policy decisions and payment-update recovery are still blockers.

## Phase 6: channel and publishing foundations (not live)

See [Phase 6 report](docs/06-channel-publishing/PHASE-6-REPORT.md). Publishing services and 81 mock-only tests are in `publishing/`; production publishing stays disabled (`AIH_PUB_ENABLED` unset), nothing was published, and all owner decisions (price, cadence, channels, terms) remain Pending.

## Owner answers, 2026-12-01

Phase 4 formally accepted by the owner. Channels created and verified read-only (bot is admin with post, invite and ban rights in both). Editors: owner only. Real publishing authorized in principle; no post goes out without the owner's separate OK for that post. Repo stays public until the remaining phases finish. Details: [doc 17](docs/06-channel-publishing/17-owner-answers-channels-editors-publishing-switch.md).

## Phase 8: security and quality assurance (audit complete, PASS WITH LIMITATIONS)

See [Phase 8 report](docs/08-security-quality-assurance/PHASE-8-REPORT.md). 8 defects fixed with 16 regression tests in `security-tests/`. Billing is NOT PRODUCTION READY (no durable receipt inbox). Nothing deployed or published.

## Phase 7: admin and analytics (not deployed)

See [Phase 7 report](docs/07-admin-analytics/PHASE-7-REPORT.md). Dashboard code is in `admin-dashboard/`, tested with synthetic data only. Not accepted by the owner. Nothing is deployed or published.

## Phase 9: launch and growth preparation (not launched)

See [Phase 9 report](docs/09-launch-growth/PHASE-9-REPORT.md). Docs 01 to 20 cover readiness, owner decisions, content, marketing copy, acquisition, economics, support, operations and risks. Commercial launch is BLOCKED (billing L-01 and others open, no verified content). Nothing launched, posted, sold or deployed. ADR statuses in the table above are out of date; see docs/09-launch-growth/02-dependency-and-owner-decision-register.md.
