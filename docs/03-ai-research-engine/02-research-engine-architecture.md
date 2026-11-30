# 02 - Research Engine Architecture

Status: Phase 3 draft v1.0 | Depends on: Phase 2 docs [01](../02-content-infrastructure/01-content-architecture.md), [02](../02-content-infrastructure/02-tool-data-model.md), [06](../02-content-infrastructure/06-source-registry-and-verification.md), [07](../02-content-infrastructure/07-editorial-workflow.md), [12](../02-content-infrastructure/12-database-and-implementation-spec.md) | Code: [`research-engine/`](../../research-engine/)

## 1. Purpose and boundary

The engine prepares research. It does not decide truth, approve content or publish. It never turns a model output into a `VERIFIED` fact.

Built in Phase 3: discovery, source collection, claim and evidence storage, extraction (manual and AI-assisted), duplicate detection, verification state rules, research confidence, draft generation, a CLI.

Not built (owner scope limits): Telegram bot, payments, Telegram Stars, membership management, channel automation, admin dashboard, user frontend, autonomous publishing, autonomous approval.

## 2. Technology decision (temporary, not owner-approved)

Phase 2 deferred language, framework, ORM, migration tool and hosting (D-1, D-2). ADR 0004 proposes PostgreSQL but is **not accepted**. No approved stack exists, so Phase 3 uses the minimum stack below under [ADR 0006](../decisions/0006-phase-3-research-engine-stack.md) (Proposed).

| Option | Cost | Complexity | Ecosystem | Maintainability for one operator | Deployment |
| --- | --- | --- | --- | --- | --- |
| **Python 3 standard library plus SQLite (chosen as temporary)** | $0 | Lowest: no packages, one file DB | Python has the best AI/data libraries for later phases | High: tiny surface, tests run with `unittest` | Runs on a laptop; the DB is one file |
| Python + PostgreSQL + SQLAlchemy/Alembic | $0 software; server cost $5 to $10 per month (Phase 1 budget) | Medium: server, migrations, driver | Strong | Medium | Needs a server |
| TypeScript/Node + PostgreSQL + Prisma/Drizzle | $0 software; same server cost | Medium | Strong for the bot phase (Telegram libraries) | Medium | Needs a server |
| No code, spreadsheet only | $0 | Low | Weak: no constraints, no state rules | Low: cannot enforce CL-1 | None |

Recommendation: keep Python + SQLite for the research prototype; decide the production stack together with ADR 0004 before Phase 4. The storage layer is isolated in `aih/db.py` and `aih/schema.sql`, and the schema keeps the Phase 2 logical model, so a move to PostgreSQL changes types and migrations, not rules. This is a recommendation and **not owner approval**.

Cost: $0. No paid API is used by default. See [05](05-ai-extraction-and-draft-generation.md) section 5 for the spending guard.

## 3. Components

```mermaid
flowchart LR
  A[Candidate input: name, URL] --> B[Discovery: normalize, dedupe]
  B -->|NEW| C[Tool record: RESEARCHING]
  C --> D[Source collection: SafeFetcher or manual text]
  D --> E[(source + evidence)]
  E --> F[Extraction: manual or AI]
  F -->|validated, PROPOSED| G[(claim + claim_evidence)]
  G --> H[Human review: verify or dispute]
  H -->|VERIFIED by human| G
  G --> I[Research confidence + tool status]
  G --> J[Draft generation: DRAFT_UNPUBLISHED]
  J --> K[Editorial workflow, Phase 2 doc 07: human gates]
```

| Module | File | Responsibility |
| --- | --- | --- |
| Enums | `aih/enums.py` | Phase 2 enumerations, volatility classes, which source types may support which field |
| URL safety and fetch | `aih/urlsafe.py` | Normalise URLs, SSRF checks, safe HTTPS fetch, robots.txt, pacing, HTML to text |
| Storage | `aih/schema.sql`, `aih/db.py` | Tables, constraints, triggers, audit and log helpers, tool validation |
| Discovery | `aih/dedupe.py` | Name and domain normalisation, duplicate outcome |
| Sources | `aih/sources.py` | Register sources, official-domain rule S-2, failure rows |
| Claims | `aih/claims.py` | Claim proposal, evidence rules, state transitions, human-only verification, expiry, tool status, research confidence |
| Providers | `aih/llm.py` | Provider interface, null and mock providers, OpenAI-compatible provider with spending cap |
| Extraction | `aih/extraction.py` | Schema and evidence validation of AI or manual output |
| Drafts | `aih/drafts.py` | Deterministic drafts from claims for templates 1 to 9 |
| CLI | `aih/cli.py` | Operator commands ([06](06-research-operations-guide.md)) |

## 4. Data model (research subset)

Implemented tables: `candidate`, `tool`, `source`, `evidence`, `claim`, `claim_evidence`, `verification_event`, `pricing_plan`, `research_session`, `extraction_result`, `draft_version`, `draft_claim_use`, `research_log`, `audit_event`, `counters`. Phase 2 tables for evaluations, workflows, content items, calendar and metrics are **not** implemented (not needed for research).

Differences from the Phase 2 PostgreSQL spec, each deliberate:

| Difference | Reason | Impact |
| --- | --- | --- |
| SQLite types and `GLOB` checks instead of PostgreSQL regex and enums | Temporary stack | Rewrite types at migration |
| `tool` keeps non-column Doc 02 fields in `record_json` | Avoid wide table for a prototype | Promote to columns at migration |
| New `evidence` and `claim_evidence` tables | Claim-level evidence for many sources and excerpts ([04](04-claim-and-evidence-verification.md), ADR 0007) | Additive; Phase 2 `claim.source_id` kept as primary source |
| New `candidate`, `research_session`, `extraction_result`, `draft_version`, `draft_claim_use`, `research_log` | Required by the Phase 3 brief | Additive |
| `claim.volatility` stored | Keeps expiry rule traceable | Additive |
| `pricing_plan.amount_status` adds `UNVERIFIED_OBSERVED` | A price seen on a page but not yet verified must not be marked `VERIFIED` | Additive value; flagged for owner |

## 5. Identifier scheme

`TL-0001`, `SRC-0001`, `CLM-000001` follow the Phase 2 patterns. IDs come from the `counters` table inside the same transaction, so a rolled-back transaction does not leave gaps in committed data.

## 6. Constraints that enforce the rules (tested)

| Rule | Enforcement |
| --- | --- |
| CL-1 only a human sets `VERIFIED` | `CHECK` on `claim`: `verified_by` required and not `AI_ASSISTANT`; code requires `human:<name>` plus attestation |
| CL-2 reviewer opened the source | `verify_claim` requires the attestation flag |
| VERIFIED needs evidence | Trigger `claim_verified_needs_evidence` |
| One verified claim per field | `claim_one_verified_idx` (Phase 2 index kept); the older claim becomes `SUPERSEDED` (CL-3) |
| S-1 sources immutable | Trigger blocks update of url, hash and text |
| Append-only history | Triggers on `verification_event` and `audit_event` |
| Drafts stay unpublished | `CHECK (status = 'DRAFT_UNPUBLISHED')` on `draft_version` |
| R5 never evidence | `AI_GENERATED_NOTE` rejected by `add_source`; R5 rejected by `propose_claim` |

## 7. Transactions and errors

Every CLI command runs in one transaction (`with connection:`). A failed command rolls back. A fetch failure is recorded as a source row with status `BROKEN` or `INACCESSIBLE` and a log line, so failures are part of the history. A blocked URL raises an error, writes a log line and creates no source row.

## 8. What the engine can never do

- Set a claim to `VERIFIED` (needs a human identity and attestation).
- Create content with a status other than `DRAFT_UNPUBLISHED`.
- Change `editorial_status` beyond `RESEARCHING`. The Phase 2 workflow (doc 07) with its human gates is not implemented here.
- Publish, schedule or send anything.
- Delete history (soft rules and triggers; no delete commands exist).

## 9. Known limits

1. The engine cannot prove that the person typing `human:<name>` is a person. This is procedural. In a one-person project, the owner is accountable (ADR 0005, Proposed).
2. `registrable_domain` uses a short suffix list, not the full Public Suffix List.
3. HTML to text drops scripts; values rendered by JavaScript (many pricing selectors) are absent from fetched text. This happened for three real tools (see [09](09-real-world-research-results.md)).
4. SQLite has one writer. This is fine for one operator.
