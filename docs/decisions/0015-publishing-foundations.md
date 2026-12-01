# 0015 Phase 6 publishing foundations, not a live publishing deployment

Date: 2026-12-01
Status: Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it. Does not accept ADRs 0002-0014.

## Context
Phase 6 needs a publishing system now, while the persistence ADRs (0004 PostgreSQL, 0006 Python/SQLite) and the
bot-stack ADRs (0009-0012) remain Proposed, Phase 4 formal acceptance is PENDING, and Phase 5 is PARTIAL.

## Options
1. Wait for all acceptances before any publishing code. Lowest risk, no tested foundations.
2. Build additive, offline-testable publishing services on the actual existing seams (same SQLite file, same
   TelegramClient, existing admin identity list), with production publishing disabled by default. Recommended.
3. Wire live channel publishing immediately. Rejected: conflicts with the dependency gates and the ban on real
   publishing without explicit production authorization.

## Proposed approach and consequences
Option 2. Publishing code may only write `pub_*` tables (enforced in code and by a static test); it never writes
research, bot, billing, membership or entitlement tables. Audience routing is enforced in the backend service;
missing or invalid audience blocks instead of defaulting to PUBLIC. Telegram sends are plain text without
parse_mode. Approval is bound to content version and body hash; any material change invalidates it. Ambiguous
Telegram outcomes are preserved for operator reconciliation instead of resent blindly; no exactly-once delivery is
claimed. The owner must decide: production persistence, channel identities, publishing cadence and time zone,
editorial staffing, and explicit production-publishing authorization before `AIH_PUB_ENABLED` is set.

## If rejected
The `publishing/` package and `pub_*` tables drop without touching earlier phases; research, bot and billing code
have no dependency on them.
