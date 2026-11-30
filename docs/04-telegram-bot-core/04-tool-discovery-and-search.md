# 04 - Tool Discovery and Search

Status: Phase 4 | Code: `content.py`, `search.py`, `taxonomy.py`

## 1. Publication rule (temporary assumption TA-1)

The owner brief says only approved, publishable content may appear and Phase 3 has zero VERIFIED claims. Phase 2 does not define one exact bot-eligibility query, so this rule is assumed and labelled temporary. It is deliberately strict.

A tool is public only if all of these hold:

| # | Condition | Source |
| --- | --- | --- |
| 1 | `editorial_status` is APPROVED or PUBLISHED | Phase 2 doc 07 states |
| 2 | `is_illustrative` is 0 | Phase 2 doc 02 |
| 3 | `verification_status` is VERIFIED or PARTIALLY_VERIFIED | Phase 2 doc 06 |
| 4 | A claim with field `description` is VERIFIED and not expired | claim table |
| 5 | A claim with field `pricing_details*` or `free_plan_available` is VERIFIED and not expired | claim table |
| 6 | `record_json.pricing_model` is a Phase 2 pricing model | enums |

Every fact on a tool page is the statement of a VERIFIED, unexpired claim. PROPOSED, UNKNOWN, DISPUTED, EXPIRED and SUPERSEDED claims are never shown. A field with no verified claim is simply left out, never replaced by a guess. Internal ids (TL-, SRC-, CLM-) are not shown. Evidence excerpts, research notes and drafts are never read by the bot.

The pricing model label and the free, freemium and open source filters come from `record_json.pricing_model`, and only for tools that already passed rule 5, so a filter cannot expose an unverified price class.

Result today: the 13 researched tools all fail rules 1, 3, 4 or 5, so the bot shows the honest empty state ("The tool library is being prepared"). Test: `test_real_research_data`.

Dependency: the Phase 3 CLI has no command that sets `editorial_status` to APPROVED, so no tool can become public through supported tooling yet. See [PHASE-4-REPORT](PHASE-4-REPORT.md) section 14.

## 2. Discovery views

| View | Definition |
| --- | --- |
| Featured | `record_json.featured` is true (an editor flag). Empty until an editor sets it |
| Recently verified | Eligible tools ordered by latest `verified_at` of their verified claims |
| Free | pricing model FREE |
| Free plan | FREEMIUM |
| Open source | OPEN_SOURCE_FREE or OPEN_SOURCE_WITH_PAID_HOSTING |
| Recommended for you | Eligible tools matching the user's chosen categories and pricing preference. Empty without preferences |
| Popular categories | Categories ordered by number of publishable tools (not by traffic) |
| By use case | `use:` tags in `record_json.tags` of eligible tools |

## 3. Tool detail

Name, category, pricing class label, developer, last verified date, description, key features, pricing statements, free plan statement and limits, open source status, integrations, use cases, subcategory (only if valid in the taxonomy), editorial rating (only if score is 1 to 5 and a rating date exists), related workflows, official website button. A line states that facts were checked by a person on the date shown.

## 4. Categories

Labels and the 11 slugs come from Phase 2 doc 04 (parsed at start, with the engine's `PRIMARY_CATEGORIES` as the slug check). They are not copied into bot code. Category pages support the pricing filters All, Free, Free plan, Open source. Subcategory names are parsed and shown on tool pages; subcategory filtering is not implemented.

## 5. Search

Local only, no external API. User text never reaches SQL: eligible tools are loaded through parameterised queries and scored in Python.

Normalisation: Unicode NFKC, control characters removed, lowercase, whitespace collapsed, 80 characters, 8 words. Fewer than 2 characters returns a prompt, not a search.

Scoring (highest first, ties by name): exact name 100, alias 80, name prefix 70, name contains 50, per word in name 30, alias 25, use-case tag 18, description 10, features 6, category label 8, category word match 20, pricing word match 12. "free X" excludes tools whose pricing class is not free, freemium or open source free. "open source" is read as a pricing class. Up to 50 results, 5 per page. The query is kept in memory for pagination for up to one hour and is not written to the database.

Words understood: category words (writing, image, video, audio, coding, research, automation, productivity, marketing, design, education and close variants) and pricing words (free, freemium, open source, paid). This is vocabulary mapping to Phase 2 slugs, not a second taxonomy.

Examples from the brief that are covered by tests against the fixture: "AI tools for coding", "image generators", "free ..." filtering, partial names, case and width variants. Examples such as "Automation tools for freelancers" rely on category words and are not tested with real content because none is public.
