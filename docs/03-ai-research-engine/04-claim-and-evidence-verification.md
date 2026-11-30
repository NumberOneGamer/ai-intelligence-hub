# 04 - Claim and Evidence Verification

Status: Phase 3 draft v1.0 | Implements: Phase 2 doc 06 sections 3 to 5, doc 02 section 5 | Code: `aih/claims.py`, `aih/schema.sql`

## 1. Traceability chain

tool -> claim -> evidence excerpt -> source (URL, hash, retrieval time) -> verification events (who, when, from, to) -> reviewer -> content version.

| Link | Where stored |
| --- | --- |
| Tool and its record version | `tool.tool_id`, `tool.record_version` |
| Claim | `claim` (statement, `value_json`, `field_path`, state, evidence level, volatility) |
| Evidence | `evidence` (verbatim excerpt, SHA-256 of the normalised excerpt) joined by `claim_evidence` with role `PRIMARY`, `CORROBORATING` or `CONTRADICTING` |
| Source | `source` (type, publisher, URL, final URL, accessed_at, content hash) |
| Verification result and timestamp | `claim.state`, `verified_at`, `expires_at`; every change in append-only `verification_event` |
| Reviewer | `claim.verified_by` and event `actor` |
| Content version | `draft_version.tool_record_version` and `draft_claim_use` (claim state at the moment the draft was made) |

One source supports many claims (many `claim.source_id` rows, many evidence rows). One claim can need several sources (many `claim_evidence` rows pointing at different sources).

## 2. Resolving Phase 2 risk R-6 (one verified claim per field)

Phase 2 kept `claim_one_verified_idx` (one `VERIFIED` claim per tool and field) and noted that corroboration by a second source then needs a convention (suffix `#2`, or a `PROPOSED` row). Phase 3 resolves it without removing the index and without destroying the evidence model ([ADR 0007](../decisions/0007-claim-evidence-junction.md), Proposed):

- The index stays. It protects against two contradictory verified values for the same field.
- Corroboration is stored as extra `claim_evidence` rows (role `CORROBORATING`) on the same claim, each pointing to its own source. No `#2` suffix rows.
- Contradicting evidence is stored as role `CONTRADICTING`. Adding it moves the claim to `DISPUTED` and blocks verification until a human resolves it.
- A new verified value for a field supersedes the old one in the same transaction (CL-3); the old row and its events stay.

**Schema change and migration impact.** Added: tables `evidence` and `claim_evidence`, column `claim.volatility`. Nothing from Phase 2 is dropped or renamed. Migration to the PostgreSQL spec: add the two tables and the column, keep the index. Existing Phase 2 claims (none exist in a production DB) would need one `claim_evidence` row each, created from `claim.source_id`. Tested in `tests/test_claims.py` (`test_corroboration_two_sources_one_claim`, `test_one_source_supports_many_claims`, `test_contradicting_evidence_blocks_verification_and_disputes`).

## 3. Claim states

Phase 2 states are used unchanged: `PROPOSED`, `VERIFIED`, `UNKNOWN`, `DISPUTED`, `EXPIRED`, `SUPERSEDED`. Allowed transitions (enforced, tested):

| From | To |
| --- | --- |
| PROPOSED | VERIFIED (human only), DISPUTED, UNKNOWN, SUPERSEDED |
| UNKNOWN | PROPOSED, SUPERSEDED |
| VERIFIED | EXPIRED (sweep), DISPUTED, SUPERSEDED |
| EXPIRED | VERIFIED (re-verified by a human), SUPERSEDED, DISPUTED |
| DISPUTED | PROPOSED, VERIFIED, SUPERSEDED |
| SUPERSEDED | none |

## 4. Mapping of the brief's outcome names to Phase 2 states (no new enums)

The brief lists VERIFIED, PARTIALLY_VERIFIED, UNVERIFIED, CONFLICTED, OUTDATED, UNAVAILABLE. Phase 2 already defines the equivalents, so **no new status was invented and no ADR is needed for statuses**.

| Brief outcome | Phase 2 representation |
| --- | --- |
| VERIFIED | claim `VERIFIED`; tool `VERIFIED` |
| PARTIALLY_VERIFIED | tool `PARTIALLY_VERIFIED` (some claims verified, some not) |
| UNVERIFIED | claim `PROPOSED`; tool `UNVERIFIED` |
| CONFLICTED | claim `DISPUTED`; tool `DISPUTED` |
| OUTDATED | claim `EXPIRED` (past `expires_at`); source `OUTDATED`; tool `EXPIRED` |
| UNAVAILABLE | source `BROKEN` or `INACCESSIBLE`; tool `availability_status` of `SHUT_DOWN` or `UNKNOWN` |
| (not stated by the vendor) | claim `UNKNOWN`: "we looked and the vendor does not say" |

## 5. Evidence rules by information type

Implemented as `FIELD_ALLOWED_SOURCES` and enforced when a claim is proposed:

| Claim about | Allowed source types |
| --- | --- |
| pricing_details, free_plan_available, trial_available | `OFFICIAL_PRICING` |
| free_plan_limitations | `OFFICIAL_PRICING`, `OFFICIAL_DOCS` |
| key_features | `OFFICIAL_DOCS`, `DIRECT_TEST` |
| api_availability, integrations | `OFFICIAL_DOCS` |
| privacy_notes, commercial_use_notes | `OFFICIAL_LEGAL` |
| open_source_status, licence_spdx | `OFFICIAL_LEGAL` (licence file) |
| availability_status | official website, docs, changelog or pricing |
| description, developer_name | official website, docs, pricing, legal |

A pricing page does not prove commercial-use rights: the engine rejects a `commercial_use_notes` claim from `OFFICIAL_PRICING`. A source's existence does not prove every claim: each claim needs its own verbatim quote.

Open item: Phase 2 requires that "has an API" be shown by docs with endpoints and auth. The engine only checks the source type and the quote, so a docs landing page can support a `PROPOSED` API claim. The human verifier must check that the page shows endpoints, auth and access conditions. Phase 3 seeded API claims are written to say what the page showed.

## 6. Research confidence (not the editorial rating)

Research confidence says how well the facts about a tool are backed. It is **not** the Phase 2 editorial rating and **not** a probability. No percentage is produced.

Factors reported separately: share of non-UNKNOWN claims on R1 sources (`source_authority_r1_share`), completeness (required fact fields with at least one claim), age in days of the oldest source, count of fields with two or more distinct sources, count of open conflicts, the list of missing required fields.

Required fact fields: `pricing_details`, `free_plan_available`, `key_features`, `api_availability`, `privacy_notes`, `availability_status`, `open_source_status`.

Label rules (fixed, in `research_confidence`):

| Label | Condition |
| --- | --- |
| LOW | any open conflict, or no real claim, or completeness below 0.5, or R1 share below 0.6 |
| MEDIUM | completeness at least 0.5 and R1 share at least 0.6, not HIGH |
| HIGH | completeness at least 0.85, R1 share at least 0.8, oldest source at most 30 days, no conflicts |

Limits: the thresholds are judgement, not calibrated against outcomes. Completeness counts presence of a claim, not truth. Freshness uses `accessed_at`, not the date on the page. Corroboration is shown but does not change the label yet. Human verification state is **not** an input: a tool with all claims `PROPOSED` can still be MEDIUM, which only means the evidence is well-sourced, not that anyone checked it. Use the tool's `verification_status` for that.

## 7. Verification procedure for the human reviewer

1. Run `claim-show <CLM-id>`: read the statement, quote and source URL.
2. Open the source URL yourself and find the quote (CL-2).
3. Check the statement against the quote: numbers, units, plan, region, tax note.
4. Check the source type is allowed for this field and the publisher is the vendor (checklist in Phase 2 doc 06 section 8).
5. Run `verify <CLM-id> --reviewer human:<name> --i-opened-the-source`. The engine sets `verified_at` and `expires_at` from the volatility class (30, 90, 180 or 365 days).
6. If the page differs, run `dispute <CLM-id> "<note>"`.

The 49 claims created in Phase 3 are all `PROPOSED`, `UNKNOWN` or `DISPUTED`. None was verified, because no human reviewed them.

## 8. Expiry

`expire-sweep` sets `VERIFIED` claims past `expires_at` to `EXPIRED` and refreshes tool status. It runs on demand. A scheduled run is not implemented (no scheduler in Phase 3).
