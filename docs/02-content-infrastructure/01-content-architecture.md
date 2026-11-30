# 01 - Content Architecture

Status: Phase 2 draft v1.0 | Depends on: [Phase 1 baseline](../01-business-foundation.md) | Next: [02-tool-data-model.md](02-tool-data-model.md)

All example names, prices and test results in Phase 2 documents are **ILLUSTRATIVE** unless a record carries a source and a verification date. See [06-source-registry-and-verification.md](06-source-registry-and-verification.md).

## 1. Purpose and scope

This document defines what the content system holds, who owns each kind of record, and how information moves from raw research to a published post. It is a specification. No bot, dashboard, backend or database is built in Phase 2.

Phase 1 constraints that this architecture implements (section numbers refer to the Phase 1 document):

| Phase 1 rule | Where enforced here |
| --- | --- |
| Never invent features or pricing (s6) | Claim layer (section 4), [06](06-source-registry-and-verification.md) |
| Separate verified facts from opinion (s6) | Four-layer separation (section 3) |
| Never auto-publish unreviewed AI content (s6) | Human gates, [07](07-editorial-workflow.md) |
| Label affiliate/sponsored content (s6) | `disclosure` entity, [09](09-content-quality-standards.md) |
| Task-based discovery, quality over volume (s5) | Taxonomy, [04](04-categories-and-taxonomy.md) |
| One meaningful publication per day (s7) | Calendar, [11](11-content-operations-and-calendar.md) |
| Self-hosted PostgreSQL, budget $5-10/month (s12) | Persistence approach, [12](12-database-and-implementation-spec.md) |

## 2. Definition: what is an "AI tool" in this system

A record qualifies as a **tool** only if all five tests pass:

1. **Product, not a post.** It is a named product, model, app, library or service that a user can access (sign up, install, call or download).
2. **AI is core.** Its main value comes from machine-learning or generative capability. A tool that only added a chatbot button to an unrelated product fails, unless the AI feature is separately usable and is the reason we recommend it. In that case the feature is recorded as the tool (e.g. "X Assistant"), with the parent in `developer_name`.
3. **Task-relevant.** It maps to at least one primary category in [04](04-categories-and-taxonomy.md) and at least one use case for a Phase 1 audience (freelancer, solopreneur, creator, independent developer).
4. **Verifiable.** An official website or repository exists, so every product fact can get an official source.
5. **Available.** It is publicly accessible, or has a documented waitlist. Vaporware, "coming soon" pages and demo-only products stay at `DISCOVERED` and are never recommended.

A record that fails test 2 or 3 is rejected with reason code `OUT_OF_SCOPE`. A record that fails 4 or 5 is held at `DISCOVERED` or `SUSPENDED` with a reason.

Related but different things:

| Thing | Entity | Why separate |
| --- | --- | --- |
| A repeatable method that uses one or more tools to reach an outcome | `workflow` | Premium value is in the method ([03](03-workflow-data-model.md)) |
| A post in the public or premium channel | `content_item` | Has its own approval and audit trail |
| An evidence record (page, doc, test) | `source` | Reused by many claims |
| A single checked statement about a tool or workflow | `claim` | Carries evidence, date and expiry |

## 3. Four-layer separation

Information passes through four layers. A layer may only read from the layer below it. Nothing is promoted to a higher layer without the gate shown.

```mermaid
flowchart TB
    L1["Layer 1: RAW RESEARCH<br/>AI or human notes, scraped text, snippets<br/>Trust: none"]
    L2["Layer 2: VERIFIED FACTS<br/>claims linked to sources, with evidence level, date, expiry<br/>Trust: only after human check"]
    L3["Layer 3: EDITORIAL CONTENT<br/>tool/workflow records, evaluations, opinions, drafts<br/>Trust: after editorial review"]
    L4["Layer 4: PUBLISHED CONTENT<br/>immutable approved revisions sent to channels and bot<br/>Trust: approved version only"]
    L1 -- "Gate A: human verification (claim status VERIFIED)" --> L2
    L2 -- "Gate B: editorial review (editorial_status APPROVED)" --> L3
    L3 -- "Gate C: human approval and scheduling" --> L4
```

| Layer | Stored as | Who may write | May contain | Must not contain |
| --- | --- | --- | --- | --- |
| 1 Raw research | `research_note` (free text, URL list, AI output) | AI, researcher, owner | Anything, flagged `UNTRUSTED` | Never shown to users, never cited as evidence |
| 2 Verified facts | `claim` rows pointing to `source` rows | Verifier (human) sets status; AI may propose rows with status `PROPOSED` | One statement per row, with value, source, evidence level, `verified_at`, `expires_at` | Opinions, ratings, predictions |
| 3 Editorial content | `tool`, `workflow`, `evaluation`, `content_item` drafts | Editor, AI (drafts only) | Facts (by claim reference) and clearly marked opinions | Facts with no claim, AI text marked as human-tested |
| 4 Published content | `content_revision` rows with `published_at` | Publisher action by human approval only | The exact approved text, links, disclosures | Edits after approval. A change is a new revision. |

Rule L-1: A fact shown to users must trace through Layer 2 to a source. Rule L-2: Layer 4 rows are append-only. Rule L-3: user opinions (reviews, replies) are stored in their own `user_feedback` space and never enter Layer 2.

## 4. Core entities

```mermaid
erDiagram
    CATEGORY ||--o{ TOOL : "primary category"
    TOOL }o--o{ CATEGORY : "secondary"
    TOOL }o--o{ TAG : "tagged"
    TOOL ||--o{ PRICING_PLAN : "has"
    TOOL ||--o{ CLAIM : "described by"
    WORKFLOW ||--o{ CLAIM : "described by"
    SOURCE ||--o{ CLAIM : "supports"
    TOOL ||--o{ EVALUATION : "rated by"
    EVALUATION ||--|{ EVALUATION_SCORE : "has"
    WORKFLOW }o--o{ TOOL : "uses (workflow_tool)"
    CONTENT_ITEM ||--|{ CONTENT_REVISION : "versions"
    CONTENT_ITEM }o--o{ TOOL : "about (content_subject)"
    CONTENT_ITEM }o--o{ WORKFLOW : "about (content_subject)"
    CONTENT_ITEM ||--o{ DISCLOSURE : "declares"
    CONTENT_ITEM ||--o{ WORKFLOW_EVENT : "audited by"
    TOOL ||--o{ WORKFLOW_EVENT : "audited by"
    EDITOR_ACCOUNT ||--o{ WORKFLOW_EVENT : "acts"
    CALENDAR_SLOT ||--o| CONTENT_ITEM : "holds"
    CONTENT_ITEM ||--o{ CONTENT_METRIC : "measured by"
```

Full column-level design is in [12](12-database-and-implementation-spec.md).

| Entity | Defined in | Owner (accountable role) | Authoritative record |
| --- | --- | --- | --- |
| `tool` | [02](02-tool-data-model.md) | Editor | The tool row plus its `claim` rows |
| `pricing_plan` | [02](02-tool-data-model.md) | Verifier | Plan rows; each amount needs a claim |
| `workflow`, `workflow_step`, `workflow_tool` | [03](03-workflow-data-model.md) | Editor | Workflow rows |
| `category`, `tag` | [04](04-categories-and-taxonomy.md) | Owner | Taxonomy tables, changed by taxonomy change process |
| `evaluation`, `evaluation_score` | [05](05-evaluation-and-rating-system.md) | Editor (scores), Verifier (evidence) | Latest `APPROVED` evaluation |
| `source`, `claim` | [06](06-source-registry-and-verification.md) | Verifier | Source and claim rows |
| `content_item`, `content_revision` | [07](07-editorial-workflow.md), [08](08-content-templates.md) | Editor, approved by Approver | Revision marked `is_published` |
| `disclosure` | [09](09-content-quality-standards.md) | Editor | Disclosure rows attached to content |
| `calendar_slot`, `content_metric` | [11](11-content-operations-and-calendar.md) | Owner | Slot rows |
| `workflow_event` (audit) | [07](07-editorial-workflow.md) | System (append-only) | Event log |
| `editor_account` | [12](12-database-and-implementation-spec.md) | Owner | Account rows |

**Source of truth rule.** For any product fact, the authoritative value is the `claim` with status `VERIFIED` and the latest `verified_at`. Columns on `tool` (for example `free_plan_available`) are a denormalised copy that must always equal the verified claim value. If they differ, the claim wins and the tool row is marked `verification_status = DISPUTED` until fixed (check DM-9 in [13](13-phase-2-acceptance-criteria.md)).

## 5. Lifecycle overview

```mermaid
flowchart LR
    A[Discover] --> B[Research]
    B --> C[Draft]
    C --> D[Verify claims]
    D --> E[Editorial review]
    E --> F[Approve]
    F --> G[Schedule]
    G --> H[Publish]
    H --> I[Monitor and re-verify]
    I -- "change detected or expiry" --> D
    I -- "end of life" --> J[Archive]
```

The states and rules are in [07](07-editorial-workflow.md). Maintenance is in [10](10-content-lifecycle-and-maintenance.md).

## 6. Roles

Phase 1 does not define a team, so Phase 2 defines roles, not people. One human may hold several roles in the MVP (decision recorded in [ADR 0005](../decisions/0005-solo-operator-role-separation.md)).

| Role | Kind | May do | May not do |
| --- | --- | --- | --- |
| AI Assistant | System | Propose claims, extract data, summarise, write drafts, run link checks | Set a claim to `VERIFIED`, approve, schedule, publish, delete audit rows |
| Researcher | Human or AI | Create `DISCOVERED`/`RESEARCHING` records, add sources | Verify own proposed claims |
| Editor | Human | Write and edit drafts, request verification, submit for review | Approve own draft without a separate recorded review step (see ADR 0005) |
| Verifier | Human | Verify claims, mark sources, record direct tests | Verify a claim from a source they cannot open |
| Approver | Human (Owner in MVP) | Approve, schedule, publish, suspend, roll back | Approve content with open verification failures |
| Owner | Human | Everything above, plus taxonomy, weights and policy changes | Change published history |

## 7. Dependencies on future components

Phase 2 defines data and rules only. Each future component consumes them as follows. None is built in Phase 2.

| Future component | Reads | Writes | Constraint from this phase |
| --- | --- | --- | --- |
| Telegram bot | Published tools, workflows, evaluations, content revisions | `user_feedback`, usage events | Reads only `APPROVED`/`PUBLISHED` rows and only published revisions; shows `last_verified_at` with any price |
| Public channel / premium channel publisher | `SCHEDULED` revisions with `audience_tier` | `published_at`, message IDs | Publishes only the exact approved revision hash |
| Admin dashboard | Everything | State transitions via defined actions | Cannot bypass gates; every action writes `workflow_event` |
| AI research engine | Taxonomy, source types, claim schema | `research_note`, `claim` with `PROPOSED` | Output enters Layer 1/2 only |
| Scheduler | `calendar_slot`, `SCHEDULED` items | Slot status | Obeys minimum publishing requirements ([11](11-content-operations-and-calendar.md)) |

## 8. Design principles and constraints

1. **Evidence before assertion.** No published fact without a claim and source.
2. **Small first.** MVP target is 10-15 paying members, so the library target is tens of tools, not thousands. Phase 1 says not to compete on count. Initial scope: **40 to 60 verified tools and 15 workflows** by the end of the first quarter after launch (planning figure, not a Phase 1 requirement).
3. **Append, do not overwrite.** Facts that change create a new claim and supersede the old one ([06](06-source-registry-and-verification.md)).
4. **Human gate at every outward step.** AI never crosses Gate A, B or C.
5. **One decision, one place.** Each rule lives in one document; others link to it.
6. **No unrequested infrastructure.** Redis, search engines, queues and microservices are out of scope. Phase 1 allows "Redis if required"; Phase 2 does not require it ([12](12-database-and-implementation-spec.md)).
7. **Growth path.** Growth is handled by indexes, revision snapshots and a review queue sorted by `next_review_at`, not by new components. Concrete triggers for change are listed in [12](12-database-and-implementation-spec.md) section 12.

## 9. Naming conventions (inherited and set here)

- Documents: `NN-kebab-case.md`, ADRs: `NNNN-kebab-case.md`, `Status:` line at the top of each.
- Identifiers: `TL-0001` (tool), `WF-0001` (workflow), `SRC-0001`, `CLM-000001`, `EV-0001`, `CI-0001` (content item).
- Enumerations: `UPPER_SNAKE_CASE`. Fields: `lower_snake_case`. Slugs: `lower-kebab-case`.
- Dates: ISO 8601, UTC. Date-only fields use `YYYY-MM-DD`.
- Terms: "tool", "workflow", "claim", "source", "evaluation", "content item". Do not use "article" or "review" as entity names; "Full Tool Review" is a template name only.
