# 10 - Phase 3 Acceptance Criteria

Status: Phase 3 draft v1.0 | Method: each criterion has an ID, description, status (PASS / FAIL / NOT VERIFIED), evidence and validation method. Mandatory criteria come from the brief's "not complete unless" list; advisory criteria measure quality beyond that line. Per the brief, completion is not claimed while any mandatory criterion fails. None fails; two mandatory items pass only in a limited form and say so.

## 1. Mandatory criteria

| ID | Description | Status | Evidence | Validation method |
| --- | --- | --- | --- | --- |
| AC-M1 | Architecture documented | PASS | [02](02-research-engine-architecture.md); ADRs 0006, 0007 proposed | Read doc vs implemented modules; they match |
| AC-M2 | Evaluation protocols defined | PASS | [01](01-evaluation-test-protocols.md): 7 protocols with task, scoring, evidence rules | Doc review against brief section 8 |
| AC-M3 | Data model implemented consistent with Phase 2 | PASS | `aih/schema.sql`; R-6 resolution in [04](04-claim-and-evidence-verification.md) via `claim_evidence` junction; tested | `tests/test_claims.py` constraint tests (SQL-level), 26 tests |
| AC-M4 | Source collection works for supported sources | PASS (limited) | Engine fetcher live: n8n.io/pricing 200 with text + hash, 404 recorded BROKEN, 127.0.0.1 refused ([09](09-real-world-research-results.md) section 6). The 13 seeded tools were fetched with the platform fetch tool instead | Live run log; `tests/test_urlsafe.py` (22 tests) covers the fetcher paths offline |
| AC-M5 | Claim-level evidence traceable | PASS | 49 claims, 62 excerpts, each claim links tool, source, quote, reviewer fields; exports in `research-data/tools/*.json` | `tests/test_claims.py` quote rule and junction tests; manual inspection of exports |
| AC-M6 | Verification states work | PASS | State machine PROPOSED/VERIFIED/DISPUTED/REJECTED/SUPERSEDED/UNKNOWN with transitions, history, one-verified index | `tests/test_claims.py` transition, supersede, corroboration, contradiction tests |
| AC-M7 | Duplicate detection works | PASS | `aih/dedupe.py`: name normalisation, domain match, aliases, slug uniqueness | `tests/test_dedupe.py`, 9 tests |
| AC-M8 | Drafts follow Phase 2 templates | PASS | 9 drafts, one per Phase 2 template 1-9, all DRAFT_UNPUBLISHED with claim IDs and states inline | `tests/test_extraction_drafts.py` template tests; manual read of `research-data/drafts/*.md` |
| AC-M9 | AI provider failures handled | PASS | Provider interface with timeout/error/no-key paths; spending cap; no key material in logs | `tests/test_extraction_drafts.py` provider failure, no provider, env config, redaction tests |
| AC-M10 | Manual research works without an LLM | PASS | `propose_claim` CLI path used for all 49 claims; extraction ran with provider unset | `tests/test_extraction_drafts.py` manual path test; seed script used no LLM |
| AC-M11 | Security protections tested | PASS | SSRF (IP literals incl. decimal/hex, IPv6), scheme/credential rejection, robots, pacing, size, timeout | `tests/test_urlsafe.py`; live 127.0.0.1 refusal |
| AC-M12 | Automated tests execute successfully | PASS | 84 tests run 2026-11-30, all OK (`python -m unittest discover -s tests`) | Executed run, output in [PHASE-3-REPORT](PHASE-3-REPORT.md) section 12 |
| AC-M13 | Real tool research performed where access permits | PASS | 13 tools, 27 official sources, retrieval 2026-11-30 | [09](09-real-world-research-results.md); `tests/test_real_data.py` (13 tests) validate the records |
| AC-M14 | At least one practical workflow documented | PASS (documented, not executed) | Interview-to-draft workflow, [09](09-real-world-research-results.md) section 9; marked untested with estimates labeled | Doc review against brief section 9 |
| AC-M15 | Outputs inspectable by owner | PASS | JSON exports per tool, human-readable drafts, `stats.py` summary, CLI read commands | Exports committed; reviewer can diff quotes against live pages |
| AC-M16 | No unapproved content auto-published | PASS | Draft status locked DRAFT_UNPUBLISHED; no publish path exists in code | `tests/test_extraction_drafts.py` status lock test; code inspection |
| AC-M17 | Phase 1 and 2 compatible | PASS | No Phase 1/2 owner doc modified; enum extension only via proposed ADR 0002; R-6 resolved additively | `git status` shows changes confined to Phase 3 paths, README, decisions index, .gitignore |
| AC-M18 | No Phase 4 functionality | PASS | No bot, payments, membership, automation, dashboard, frontend, or publishing code | Repo inspection |

## 2. Advisory criteria

| ID | Description | Status | Evidence | Validation method |
| --- | --- | --- | --- | --- |
| AC-A1 | Evaluations actually performed (brief: "if access permits") | NOT VERIFIED | No accounts, inputs or spending approval; all protocols marked NOT PERFORMED | [01](01-evaluation-test-protocols.md) |
| AC-A2 | Seed research fetched by the engine's own fetcher | NOT VERIFIED | Platform fetch tool used; engine fetcher proven on 3 live targets only | [09](09-real-world-research-results.md) sections 1, 6 |
| AC-A3 | AI extraction path exercised live | NOT VERIFIED | OpenAI-compatible provider never called; contract covered by tests with a stub | `tests/test_extraction_drafts.py` |
| AC-A4 | Confidence above LOW for most tools | NOT VERIFIED | Only Claude reached MEDIUM (corroboration); single-source tools stay LOW by rule | [04](04-claim-and-evidence-verification.md) confidence rules |
| AC-A5 | Record completeness above 0.5 | NOT VERIFIED | Completeness 0.14 to 0.57; missing fields are marked, not fabricated | `research-data/stats.py` output |

## 3. Statement

All 18 mandatory criteria pass, two of them in a stated limited form (AC-M4, AC-M14). No advisory criterion is falsely claimed. The phase output is research infrastructure plus PROPOSED research, not verified content; per the brief, work stops at this report and waits for explicit owner authorization.
