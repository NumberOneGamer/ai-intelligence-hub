# PHASE 3 REPORT - AI Research Engine & Real-World Content Validation

Date: 2026-11-30 | Status: delivered for owner review; no approval implied | Author: Instinct agent under owner brief

## 1. Executive summary

Phase 3 built the first code in this repository: a research engine (`research-engine/`, Python 3 standard library + SQLite) that collects official sources, tracks claims with quote-level evidence, enforces verification states, detects duplicate tools, and generates drafts on the Phase 2 templates. It was exercised against 13 real AI tools and 27 official sources, producing 49 claims (42 PROPOSED, 5 UNKNOWN, 2 DISPUTED), 62 evidence excerpts and 9 unpublished drafts. 84 automated tests run and pass. Nothing is VERIFIED (human review only), nothing is published, and no Phase 4 functionality exists. All 18 mandatory acceptance criteria pass, two in a stated limited form; details in [10](10-phase-3-acceptance-criteria.md). Work stops here and waits for explicit owner authorization.

## 2. Repository audit (as required by brief section 1)

- Phase 1 (`docs/01-business-foundation.md`) and Phase 2 (`docs/02-content-infrastructure/`, 12 docs + report) were read before design. ADR 0001 is accepted; ADRs 0002-0005 are Proposed and unanswered.
- No OWNER-REVIEW.md exists in the repo.
- Open owner decisions carried over: ADRs 0002-0005, D-5 (publish time), D-11 (public cadence), D-9 (archive retention, from Phase 2). None was treated as approved; temporary assumptions are labeled where used (section 14).
- Phase 2 item R-6 (verified-claim uniqueness vs multi-source evidence) was resolved additively with a `claim_evidence` junction table; no Phase 2 text was modified. See [04](04-claim-and-evidence-verification.md) and proposed ADR 0007.

## 3. Architecture implemented

Modular, per brief section 5: `urlsafe` (fetch, SSRF guard, robots, pacing), `sources` (registry, S-2 domain rule, shared-host rule), `dedupe`, `claims` (states, evidence, history, confidence), `llm` (OpenAI-compatible provider interface, spending cap), `extraction` (AI or manual input to PROPOSED claims), `drafts` (9 Phase 2 templates), `db` (SQLite, schema from Phase 2 spec), `cli` (operator commands). Full description: [02](02-research-engine-architecture.md).

## 4. Files created / modified

Created: `research-engine/` (12 engine modules, 6 test files, README, 3 research-data scripts, 13 tool JSON exports, 9 draft files), `docs/03-ai-research-engine/` (docs 01-10 plus this report), `docs/decisions/0006`, `0007`, `0008` (all Proposed). Modified: `README.md` (status line and doc table) and `.gitignore` (archive and database exclusions). No Phase 1 or Phase 2 document was changed.

## 5. Technology decisions

- Python 3 standard library + SQLite: temporary assumption (proposed ADR 0006), because proposed ADR 0004 (PostgreSQL) is not yet approved and the owner has not answered. The schema mirrors the Phase 2 spec so a Postgres port is mechanical.
- OpenAI-compatible HTTP provider interface, configurable by environment, never called live; the owner rule "free or low-cost only, no paid API without documented cost and OK" is enforced by a spending cap that defaults to zero (proposed ADR 0008).
- Raw page archive kept local and gitignored (copyright); exports carry quotes and hashes instead.

## 6. Research capabilities

Manual research fully works without an LLM (all seeding was manual-assisted). AI-assisted extraction is implemented and tested against a stub, including failure handling, hallucinated-quote rejection and fabricated-URL rejection. Live AI extraction is untested (no provider key used; advisory AC-A3).

## 7. Real tools researched

13 tools across 9 categories: ChatGPT, Claude, ComfyUI, Leonardo.Ai, Runway, ElevenLabs, OpenAI Whisper, Cursor, Perplexity, n8n, Zapier, Notion, Gamma. Full table with categories, pricing models and claim counts: [09](09-real-world-research-results.md) section 2.

## 8. Sources collected

27 official sources retrieved 2026-11-30: 11 documentation, 11 pricing, 5 legal/license. Each carries URL, type, retrieval timestamp, SHA-256 hash and archive reference. List: [09](09-real-world-research-results.md) section 3 and the tool exports.

## 9. Verification statistics

Claims: 49 (PROPOSED 42, UNKNOWN 5, DISPUTED 2, VERIFIED 0). Evidence excerpts: 62. Tools: 12 UNVERIFIED, 1 DISPUTED (Cursor, section 13). Research sessions: 13, mode AI_ASSISTED. Audit events: 95. Verification events: 51, none a human verification. Confidence: Claude MEDIUM, others LOW. Numbers from `research-data/stats.py`, run 2026-11-30.

## 10. Evaluation results

Seven protocols defined in [01](01-evaluation-test-protocols.md) (writing, image, video, audio, coding, research, automation). All evaluations: NOT PERFORMED. No tool accounts were created and no spending was approved, so "access permits" was false. No result is fabricated.

## 11. Workflow validation

One complete workflow documented (interview recording to draft package: Whisper local transcription, Claude free-plan summarization, optional ElevenLabs voice). Status: documented but NOT executed; time and cost are labeled estimates; every factual step links a PROPOSED claim. See [09](09-real-world-research-results.md) section 9.

## 12. Test results

`python -m unittest discover -s tests` from `research-engine/`: **84 tests, OK**, run 2026-11-30. Breakdown: urlsafe 22, dedupe 9, claims 26, extraction/drafts 14, real-data validation 13. Bugs found by tests or live runs and fixed: IPv6 host parsing, decimal/hex IP-literal bypass, trailing-slash redirect loop. The quote rule rejected 5 overstated seed statements, which were fixed with exact quotes ([09](09-real-world-research-results.md) section 5).

## 13. Security results

SSRF guard refuses loopback, private, link-local and IP-literal hosts (including decimal and hex forms, and IPv6), non-http(s) schemes and credentials-in-URL; DNS resolution is checked before connect; redirects are re-validated; size, timeout and pacing are enforced; robots.txt is read and respected. Live: 127.0.0.1 refused, 404 recorded as BROKEN, n8n.io/pricing fetched cleanly. Anomaly: on 2026-11-30 cursor.com/pricing and docs.cursor.com returned Grok/X (xAI) page text; both Cursor claims are DISPUTED and the tool is DISPUTED pending human review ([09](09-real-world-research-results.md) section 7). No secrets in the repo; the provider key, if ever set, is environment-only and redacted from logs (tested).

## 14. Known limitations

- No VERIFIED claims; human review is the designed next step.
- JS-rendered pricing pages (ChatGPT, Zapier, Gamma) yield no prices; recorded UNKNOWN, not guessed.
- Engine fetcher is plain HTTP; the 13 tools were seeded from platform-fetched text (AC-A2).
- Record completeness 0.14 to 0.57; missing fields are marked missing.
- The `human:<name>` reviewer identity is a procedural label, not authentication.
- SQLite, single-operator, CLI-only; no concurrency model beyond single-user assumptions.

## 15. Deferred decisions (owner)

- ADRs 0002-0005 (Phase 2) and new ADRs 0006-0008: all Proposed, awaiting owner.
- D-5 (publish time), D-11 (public cadence): unanswered; irrelevant to this phase's unpublished drafts.
- D-9 (archive retention): archive kept local, gitignored, pending decision.
- Temporary assumptions used: categories `design` and `education` as allowed enum values (from proposed ADR 0002); Python+SQLite stack (ADR 0006).

## 16. Acceptance criteria

Full table with IDs, statuses, evidence and validation methods: [10](10-phase-3-acceptance-criteria.md). Summary: 18/18 mandatory PASS (AC-M4 and AC-M14 limited, as documented), 0 FAIL; advisory items NOT VERIFIED where untested, and reported as such.

## 17. Phase 4 readiness

The engine produces research records and drafts an editor could review by hand today. What is missing before any Phase 4 work: owner approval of ADRs 0002-0008, human verification of at least the claims intended for first posts, decisions D-5/D-9/D-11, a decision on the persistence stack (ADR 0004 vs 0006), and explicit owner authorization to begin Phase 4. Per the brief, no Phase 4 functionality was built and none is proposed here beyond listing the gates.

## 18. Recommended next steps

1. Owner reviews this report and the exports, then answers ADRs 0002-0008 and D-5, D-9, D-11.
2. Human-verify a small first batch of claims (the CLI attestation flow is ready) before any draft leaves DRAFT_UNPUBLISHED.
3. Re-fetch Cursor in a browser and resolve the DISPUTED state.
4. Capture JS-rendered pricing pages manually or with a browser-capable fetcher to clear the 5 UNKNOWN claims.
5. Decide the persistence stack before tool count grows past the SQLite comfort zone.
