# 10 - Analytics Event Specification

Status: Phase 4 foundation for Phase 7 | Code: `analytics.py` | Table: `bot_event`

Row: `ts` (UTC), `name`, `user_hash` (salted, 16 hex, null if no user), `props_json`. Unknown event names are dropped. Properties outside the allowed set, non-scalar values and values over 40 characters are dropped.

| Event | When | Allowed properties |
| --- | --- | --- |
| bot_started | first /start by a new user | none |
| onboarding_completed | first tap on Home by a user | none |
| search_performed | any search | result_count, query_length (never the text) |
| category_opened | category list opened | category (Phase 2 slug) |
| tool_viewed | tool detail shown | category |
| workflow_viewed | workflow detail shown | access (PUBLIC or PREMIUM), full (true or false) |
| premium_preview_opened | preview list, preview item or premium workflow | kind |
| support_opened | support, terms or membership shown | topic |

Aggregation: `Analytics.daily_counts()` returns events and distinct users per day. No dashboard in this phase and no external analytics service.

Tests: `test_analytics_events_have_no_personal_text`.

Phase 7 notes: add a retention period, and consider moving events to the production database once ADR 0004 is decided.
