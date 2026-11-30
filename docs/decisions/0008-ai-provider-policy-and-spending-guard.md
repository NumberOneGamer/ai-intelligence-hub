# 0008 - AI provider policy and spending guard

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 (owner-delegated: the owner asked the assistant to decide what research can settle; see docs/06-channel-publishing/16-owner-delegated-decisions-2026-12-01.md)

## Context

The owner's standing rule: free or low-cost tools only; no paid API without documented cost and explicit approval. Phase 3 adds an AI extraction path that could call a paid LLM API. The brief forbids hardcoded keys and automatic publishing.

## Decision proposed

The provider interface is OpenAI-compatible HTTP, configured only through environment variables (`AIH_LLM_BASE_URL`, `AIH_LLM_MODEL`, `AIH_LLM_API_KEY`). A spending cap (`AIH_LLM_MAX_COST_USD`) defaults to 0, which means no live call is made unless the owner sets a budget. Estimated cost per call is logged before the request; the run aborts when the cap would be exceeded. Keys never appear in logs, exports, drafts or commits.

## Consequences

- Default behavior cannot spend money; a live AI call is impossible without explicit configuration.
- Manual research without any LLM remains a first-class path and was the path used for the Phase 3 seed data.
- A local or free provider (for example a self-hosted model) works through the same interface at zero cost.
- The cap is an estimate-based guard, not a billing guarantee; the real protection is that no key exists until the owner provides one.

## If rejected

Remove the provider module and keep only the manual research path; drafts continue to work from manually entered claims.
