# 13 - Phase 2 Acceptance Criteria

Status: Phase 2 draft v1.0 | Depends on: all Phase 2 documents | Results are recorded in [PHASE-2-REPORT.md](PHASE-2-REPORT.md)

Phase 2 is not complete because files exist. It is complete only when **every mandatory criterion below is PASS**. Each criterion has an ID, a method and a pass rule. A criterion that cannot be checked in the Phase 2 environment is `NOT VERIFIED`, which is not a PASS: if it is mandatory, Phase 2 is not COMPLETE (completion rule, brief section 11). Criteria marked (M) are mandatory exit criteria; criteria marked (A) are advisory.

Result values: `PASS`, `FAIL`, `NOT VERIFIED`.

## 1. Required documentation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| DOC-1 | Files 01 to 13 exist in `docs/02-content-infrastructure/` with the names in the brief | File listing | 13 of 13 present, non-empty | M |
| DOC-2 | `PHASE-2-REPORT.md` exists with the sections required by the brief (work completed, files, decisions, validation, limitations, deferred decisions, exit criteria, status) | Read | All 8 sections present | M |
| DOC-3 | Repository README and decision index updated, ADRs written for every Phase 1 clarification | Read | README links Phase 2 files; each conflict in the report has an ADR | M |

## 2. Data model completeness

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| DM-1 | Every tool field required by brief 5.2 appears in [02](02-tool-data-model.md) | Checklist against the brief field list | 100% of listed fields present | M |
| DM-2 | Each tool field has name, type, required level, validation, allowed values, example, explanation | Table scan | No empty cell in those columns (a documented "Free text" counts as allowed values) | M |
| DM-3 | Every workflow field required by brief 5.3 appears in [03](03-workflow-data-model.md) with the workflow-tool many-to-many relation | Checklist | 100% | M |
| DM-4 | Facts and opinions are distinguished (class column F/E/S; rules E-1 to E-5) | Read | Present for all fields | M |
| DM-5 | Example records exist for a free, a freemium, a paid and an open-source tool, and a workflow | Read | 5 of 5 | M |
| DM-6 | Pricing consistency rules cover each pricing model value | Cross-check enum vs rules | Every `pricing_model` value has a rule or is covered by P-1 to P-5 | A |
| DM-7 | Entities referenced in any document exist in the data model or database spec | Script: extract entity names | No unresolved entity | M |
| DM-8 | Example JSON conforms to the tool field rules (required fields present; enums valid; consistent pricing) | Script | 0 violations | M |
| DM-9 | Tool columns equal verified claim values (rule in [01](01-content-architecture.md) section 4) is specified as a constraint or job | Read | Specified in [12](12-database-and-implementation-spec.md) I-6 | M |

## 3. Taxonomy validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| TX-1 | The 11 required primary categories exist | Script | 11 of 11 present with slugs | M |
| TX-2 | Each subcategory belongs to exactly one primary; all subcategories used in examples exist | Script | 0 orphan or unknown values | M |
| TX-3 | Rules T-1 to T-10 present; use case, audience, difficulty, pricing and tool type classification defined | Read | All present | M |
| TX-4 | Placement consistency: two independent classifiers (or one editor on two days) place a sample of 10 real tools into the same primary category | Human test in Phase 3 with real tools | At least 8 of 10 agree | A, NOT VERIFIED in Phase 2 (no real tools classified) |
| TX-5 | Pricing classes cover every `pricing_model` value | Script | 9 of 9 mapped | M |

## 4. Scoring methodology validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| SC-1 | Default weights and each category profile sum to 100 | Script | 4 of 4 profiles = 100 | M |
| SC-2 | Worked examples A to D reproduce the stated overall, coverage and confidence | Script recompute | Exact match after rounding half up | M |
| SC-3 | At least three worked examples, including a missing dimension and an insufficient-evidence case | Read | Present | M |
| SC-4 | A missing dimension is never scored positive by default (rule C-1) and the example shows the effect of a forbidden neutral fill | Read plus script | Present and arithmetic correct | M |
| SC-5 | Editorial rating, user rating, popularity and sponsored placement are separated; sponsorship cannot change scores (R-1 to R-3) | Read | Present | M |
| SC-6 | Minimum evidence, confidence levels, re-evaluation and conflict-of-interest policies defined | Read | All four present | M |

## 5. Source verification policy validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| SV-1 | All source types in the brief are defined with reliability class | Read | 8 of 8 plus 2 added types | M |
| SV-2 | Source record has every field required by the brief 5.6 | Checklist | 100% | M |
| SV-3 | Evidence rules exist for pricing, free-tier limits, features, API, integrations, privacy, commercial use, availability | Read | 8 of 8 | M |
| SV-4 | Conflicting, broken, inaccessible and outdated sources have procedures | Read | 4 of 4 | M |
| SV-5 | No example presents a price, test result or citation as real: every example is labelled ILLUSTRATIVE, uses fictional names and placeholder amounts | Script: scan for currency amounts and "tested" claims in examples | 0 unlabelled amounts | M |

## 6. Editorial workflow validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| ED-1 | All 13 states defined with meaning, entry, transitions, role, evidence, exit | Table scan | 13 of 13, no empty cell | M |
| ED-2 | Transitions in the diagram equal transitions in the table | Script | Sets equal | M |
| ED-3 | Every state name used anywhere in the docs is one of the 13 | Script | 0 unknown states | M |
| ED-4 | AI cannot approve or publish: stated in policy and enforced in the audit table spec | Read | Present in [07](07-editorial-workflow.md) and [12](12-database-and-implementation-spec.md) | M |
| ED-5 | Checklists, rejection criteria, revision, ownership, audit, emergency correction and rollback exist | Read | 7 of 7 | M |
| ED-6 | Every transition in the example timeline is allowed | Script | 0 violations | A |

## 7. Template completeness

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| TP-1 | All 11 templates are defined | Count | 11 of 11 | M |
| TP-2 | Each has required and optional sections, evidence, length, audience, tone, formatting, CTA | Read | No gap (templates 10 and 11 inherit evidence from their carried template) | M |
| TP-3 | Templates avoid hype wording | Script: banned phrase scan outside the "banned" lists | 0 matches | M |

## 8. Content quality validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| CQ-1 | Standards are measurable (metric and threshold) for the 9 areas of the brief | Read | 9 of 9 plus 3 extra | M |
| CQ-2 | Minimum publication requirements and pre-publication checklist exist | Read | Present | M |
| CQ-3 | All 8 unacceptable content types of the brief are listed with detection and action | Read | 8 of 8 | M |

## 9. Lifecycle validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| LC-1 | Review frequency by volatility is defined and equals the claim expiry in [06](06-source-registry-and-verification.md) | Compare | Equal (30, 90, 180, 365 days) | M |
| LC-2 | Price-change, feature-change, shutdown, broken link, removed feature, major update, outdated tutorial, expired promotion, archive and re-verification are handled | Read | 10 of 10 | M |
| LC-3 | The expired-information label is defined | Read | Present | M |
| LC-4 | The calendar matches the Phase 1 weekly schedule and defines the items in brief 5.11 | Compare | 7 of 7 days; ADR for the Friday clarification | M |

## 10. Database specification validation

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| DB-1 | SQL blocks parse as PostgreSQL | Parser (pglast) | 0 syntax errors | M if a parser is available, else NOT VERIFIED |
| DB-2 | SQL executes in a PostgreSQL instance in the stated order | Run on a scratch database | 0 errors | A, NOT VERIFIED unless a server is available |
| DB-3 | Every field in documents 02 and 03 maps to a column or a derived view | Script | 0 unmapped fields | M |
| DB-4 | Every enum in the DB equals the enum in the data model documents | Script | 0 differences | M |
| DB-5 | ER diagram, example records, indexes, unique constraints, audit, versioning, soft delete, migration and API considerations are present | Read | All present | M |
| DB-6 | No technology is assumed beyond Phase 1 or an accepted ADR; each open choice is listed as deferred | Read | PostgreSQL recommended through a Proposed ADR; D-1, D-2, D-3 deferred | M |

## 11. Cross-document consistency

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| XD-1 | All internal Markdown links resolve to existing files and headings | Script | 0 broken links | M |
| XD-2 | Mermaid diagrams parse | Mermaid parser | 0 errors | M if a parser is available, else NOT VERIFIED |
| XD-3 | ID formats (TL-, WF-, SRC-, CLM-, EV-, CI-, TST-, PLN-, WFS-) are used consistently | Script | 0 inconsistent IDs in examples | M |
| XD-4 | Terms follow section 9 of [01](01-content-architecture.md) | Read | No conflicting terms | A |
| XD-5 | Open decisions have IDs and appear in the report | Compare | Every `D-n` in the docs is in the report | M |

## 12. Phase 1 compatibility

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| P1-1 | `docs/01-business-foundation.md` is unchanged | `git diff` | 0 changes | M |
| P1-2 | ADR 0001 is unchanged | `git diff` | 0 changes | M |
| P1-3 | Every deviation or extension of Phase 1 is recorded in a new ADR with status Proposed | Compare | Categories (0002), Friday (0003) recorded | M |
| P1-4 | Phase 1 rules (no invention, official sources, links verified, fact vs opinion, affiliate labels, no auto-publish) are enforced in Phase 2 | Read | All 6 mapped in [01](01-content-architecture.md) section 1 | M |
| P1-5 | The weekly schedule, the single paid tier and the Telegram-first model are unchanged | Compare | Unchanged | M |

## 13. Scope control

| ID | Criterion | Method | Pass rule | M/A |
| --- | --- | --- | --- | --- |
| SCOPE-1 | No application code, migrations, bot, dashboard, API or payment implementation in the repository | File listing | Only Markdown (and `.gitignore`) | M |
| SCOPE-2 | No Phase 3 work started | Read | No Phase 3 files | M |
| SCOPE-3 | SQL and JSON appear only as documentation inside Markdown | File listing | Yes | M |

## 14. Status rule

- **COMPLETE**: every (M) criterion is PASS.
- **COMPLETE WITH OPEN VERIFICATION**: not allowed. The brief forbids declaring COMPLETE with failing mandatory criteria; a mandatory `NOT VERIFIED` item blocks `COMPLETE`.
- **IN PROGRESS / BLOCKED**: otherwise; the report lists each failure, impact and next step.
- Advisory (A) items that fail or are not verified are listed as known limitations; they do not block COMPLETE.
