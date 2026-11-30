# 08 - Test Strategy

Status: Phase 3 draft v1.0 | Runner: `python -m unittest discover -s tests` (from `research-engine/`) | No packages needed

## 1. Principles

Tests are executable and repeatable. A criterion is marked PASS only if a test ran and passed in the Phase 3 run, and the number is taken from that run (see [PHASE-3-REPORT](PHASE-3-REPORT.md) section 12). Tests that need the local archive skip with a clear message when it is missing; a skipped test is not a pass.

## 2. Layers and coverage

| Layer | File | Tests | What it covers |
| --- | --- | --- | --- |
| Unit: URL, security, fetch | `tests/test_urlsafe.py` | 22 | Normalisation, rejected schemes and credentials, registrable domain, IP literal and DNS checks, redirects, size, timeout, access denied, robots, pacing, HTTP errors, HTML to text, failure rows |
| Unit: duplicate detection | `tests/test_dedupe.py` | 9 | Name normalisation, new, suspected duplicate, same domain different name, same name different domain, aliases, several matches, unsupported URL, slug uniqueness |
| Unit and integration: claims | `tests/test_claims.py` | 26 | Quote rule, field/source rules, S-2 domain rule, shared hosts, AI cannot verify, attestation, SQL-level constraints, expiry by volatility, transitions, supersede and history, one-verified index, corroboration, contradiction, sweep, tool status, unknown claims, immutability, append-only, confidence, tool validation, record versioning, rollback |
| Unit and integration: extraction, provider, drafts | `tests/test_extraction_drafts.py` | 14 | AI output to PROPOSED, hallucinated quote, fabricated URL, malformed output, provider failure, no provider, manual path, env config and spending cap, retry without leaking key, log redaction, nine templates, claim states in drafts, no invented price, versions, status lock, comparison input rule |
| Data validation: real research | `tests/test_real_data.py` | 13 | 10 to 15 tools, category and pricing-model spread, no verified-by-AI, official source and timestamp per tool, quote in archived text, hashes, pricing claims from pricing pages with numbers present in evidence, unknowns stay unknown, conflict flagged, no status beyond research, licence evidence for open-source records, no secrets, audit trail |

Total: **84** tests.

## 3. Mapping to the brief's required tests

| Required | Covered by |
| --- | --- |
| URL normalization, duplicate detection | `NormalizeTests`, `DedupeTests` |
| Tool schema validation | `test_tool_validation` |
| Source validation | wrong source type, S-2, shared host, AI note, broken source tests |
| Claim extraction validation | `test_malformed_outputs`, quote tests |
| Verification state transitions | `test_invalid_transitions`, SQL constraint tests |
| Confidence calculation | `test_confidence_is_transparent_and_conservative` (limited: two cases) |
| Draft generation, template validation | `DraftTests`, `validate_draft` |
| Integration: session creation, source collection, evidence persistence, claim-to-source, draft persistence, errors, versions | session row in `ExtractionTests.setUp`; `test_collect_*`; corroboration tests; draft tests; `test_record_update_keeps_history_and_version` |
| Security: invalid URLs, private IPs, redirects, missing credentials, malformed provider output, oversized responses, timeouts | `NormalizeTests`, `SSRFTests`, `FetchTests`, provider tests |
| Data validation: 10 to 15 records, source refs, categories, price timestamps, no invented values, no invalid transitions | `RealDataTests` |

## 4. Not covered

- Live HTTP in automated tests (only a manual live run, documented in [03](03-source-collection-spec.md) section 7).
- Real LLM endpoints.
- CLI argument handling beyond the manual live run (no CLI unit tests).
- Concurrency.
- Confidence labels beyond two cases (a table-driven test is a good next step).
- Prompt-injection corpus.

## 5. Bugs the tests or the live run found during Phase 3

| Found by | Bug | Fix |
| --- | --- | --- |
| Security test | `[::1]`-style hosts crashed validation with an exception instead of a refusal | IP literals refused in `normalize_url` |
| Dedupe test | `https://127.0.0.1` was accepted as a candidate domain | Same fix |
| Live run | `/pricing` redirected to `/pricing/` and the normaliser stripped the slash again, looping until the redirect limit | Slash kept; regression test added |
| Data test | Five statements in the seed data contained a price not present in their quote (Claude Free and Pro, Runway Pro and Max, ElevenLabs Starter and Creator, Notion Free) | Quotes extended to include the number |
| Seed run | A claim for a licence was proposed from a README (docs) source | Engine rejected it; claim moved to the licence file |

## 6. How to extend

Add a test for each new rule before the rule. Keep the real-data test strict: it is the guard against invented values.
