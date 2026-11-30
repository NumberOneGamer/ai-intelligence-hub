# 05 - AI Extraction and Draft Generation

Status: Phase 3 draft v1.0 | Implements: Phase 2 doc 06 section 7.4, doc 08, doc 09 | Code: `aih/llm.py`, `aih/extraction.py`, `aih/drafts.py`

## 1. Principle

AI output is a proposal. It is never evidence, never `VERIFIED`, never approved, never published. The engine works with no AI provider at all.

## 2. Provider interface

`LLMProvider.complete_json(system, user, schema, timeout)` returns parsed JSON plus usage (tokens in, tokens out, cost if known).

| Provider | Use |
| --- | --- |
| `NullProvider` | Default when nothing is configured. Raises a provider error; the operator uses manual extraction. |
| `MockProvider` | Tests only. |
| `OpenAICompatibleProvider` | Any HTTPS chat-completions endpoint. Configured by environment: `AIH_LLM_BASE_URL`, `AIH_LLM_API_KEY`, `AIH_LLM_MODEL`, `AIH_LLM_MAX_USD` (required), optional `AIH_LLM_PRICE_IN_PER_MTOK`, `AIH_LLM_PRICE_OUT_PER_MTOK`. |

Handled: missing configuration, non-HTTPS base URL, timeouts (default 60 s), retries (2 retries, then a provider error), malformed JSON, spending cap. Error text never includes the key (tested). Credentials are read from the environment only and the logger drops keys named `api_key`, `authorization`, `token` or `password`.

**Status:** the OpenAI-compatible provider was tested with an injected transport. It was **never called against a real endpoint**, so live behaviour is `NOT VERIFIED`.

## 3. What the AI may and may not do

| May | May not |
| --- | --- |
| Summarise a stored source | Invent a feature, price, limit, test result or URL |
| Extract structured claims with a verbatim quote | Mark anything `VERIFIED` |
| Flag inconsistencies between sources | Approve, schedule or publish |
| Suggest category and tags | Create a `DIRECT_TEST` or claim that something was tested |
| Draft text for the editor | Be used as a source (type `AI_GENERATED_NOTE` is refused) |

## 4. Extraction validation (applies to AI and manual input)

Each proposed claim passes these checks before it is stored (`validate_extraction`, `propose_claim`):

1. `field_path` is a known fact field.
2. Statement is 10 to 300 characters.
3. The source belongs to the tool, is `CHECKED`, is not R5, and its type is allowed for the field.
4. **The quote appears in the stored source text.** A hallucinated quote is rejected.
5. Any URL inside the value must appear in the source text.
6. Result state is `PROPOSED` with `proposed_by = AI_ASSISTANT`.

Every AI call is recorded in `extraction_result` (provider, input hash, output, valid flag, errors, tokens, cost). A provider failure is logged and returned as a result; it does not crash the session or write claims.

Tested cases: valid output, fabricated quote, fabricated URL, malformed output (five shapes), provider error, no provider, retry then fail without leaking the key, spending cap.

**Limit:** the quote check proves the words exist in the source. It does not prove the statement means what the quote says. A reviewer must still read it. In Phase 3 the checks caught five statements of mine that quoted a number not present in the quote (see [09](09-real-world-research-results.md) section 6).

## 5. Spending guard

No paid call happens unless `AIH_LLM_MAX_USD` is set and a provider is configured. The provider tracks spend from reported tokens and the configured prices and stops at the cap. If the endpoint does not return usage, cost is `None` and the cap cannot work, so the operator should set a spending limit on the provider side too. Expected cost in Phase 3: $0 (no paid model was used; claims in the seed data were extracted by an AI assistant in the research session and checked by the engine).

## 6. Draft generation

Drafts are built from stored claims by fixed rules, not by a model, so a draft cannot add facts. All nine Phase 2 templates are implemented: Tool Discovery, Full Tool Review, Tool Comparison, Practical Workflow Tutorial, Weekly Digest, Product Update, Free Resource, Pricing Change Alert, Premium Recommendation.

Each draft contains: a header comment (template, subjects, status, author), a banner saying it is unapproved, one section per required label from Phase 2 doc 08 (checked by `validate_draft`), each fact followed by `[claim id, state, source type, URL, access date]`, an explicit `MISSING` marker where no claim exists, and a final "Missing facts" line. `draft_version` stores the version number, the tool record version and the missing facts; `draft_claim_use` stores the state of every claim used, at the moment of drafting. The `status` column accepts only `DRAFT_UNPUBLISHED`.

Rules enforced by content, not by hope:

- Price lines come only from claims. A tool with no price claim produces no `$` in the draft (tested).
- Editorial sections (Editorial view, Recommendation, When to pick which) are written as `NOT WRITTEN` or `NOT AVAILABLE`, because no approved evaluation exists (rule E-1).
- Workflow steps say `UNTESTED` and test status `NOT PERFORMED`.
- The Pricing Change Alert is `BLOCKED` until two dated snapshots exist.

Nine sample drafts for real tools are in `research-engine/research-data/drafts/`. They are **not approved content** and none is publishable: every fact is `PROPOSED`.

Limits: drafts are plain structured text, not final Telegram copy. Length targets from doc 08 are not enforced. Disclosure lines are not generated because affiliate status is not recorded in Phase 3 (all tools: none known, not checked). An editor must write the final wording.

## 7. Optional AI step for later

An AI-written editorial draft (prose) can be added behind the same provider interface with `authored_by = AI_ASSISTED` (rule E-5). It was not built: the draft would need the same quote and claim checks, and the value for a 10 to 15 member product is low until real claims are verified.
