# 05 - Evaluation and Rating System

Status: Phase 2 draft v1.0 | Depends on: [02](02-tool-data-model.md), [06](06-source-registry-and-verification.md) | Used by: [07](07-editorial-workflow.md), [08](08-content-templates.md), [12](12-database-and-implementation-spec.md)

Purpose: give each recommended tool a transparent, repeatable score that a reader can trace to evidence. Phase 1 promise: "tested before recommended". This document turns that into rules.

## 1. Four things that must never be mixed

| Concept | Meaning | Stored in | Shown as | Can be bought? |
| --- | --- | --- | --- | --- |
| **Editorial rating** | Our scored judgement under this framework | `evaluation`, `evaluation_score` | "Editorial score 3.7 / 5 (confidence: high)" | Never |
| **User rating** | Opinions from members | `user_feedback` | "Member feedback", clearly separate | Never |
| **Popularity** | Usage or traffic numbers from third parties | A `claim` with source and date, if used at all | A fact with date and source, never as a quality score | Never |
| **Sponsored placement** | Paid promotion | `disclosure` on a content item | Label "Sponsored" | Yes, but it has no link to scores |

Rule R-1: Sponsorship, affiliate commission, free accounts, free credits, partnerships and relationships with vendors cannot change any score, weight, evidence requirement, wording of limitations, or the ranking in lists. Rule R-2: If a payment or free benefit is received, it is recorded in `disclosure` and in the evaluation's `conflict_of_interest` field (section 9). Rule R-3: User ratings and popularity are never averaged into the editorial score.

## 2. Dimensions and default weights

Weights sum to 100. Version label: `weights_version = "W1"`.

| Code | Dimension | Weight | What it measures | Typical evidence |
| --- | --- | --- | --- | --- |
| `OQ` | Output quality | 25 | Is the result correct and usable for the stated use cases | Direct test (E3) |
| `EU` | Ease of use | 10 | Time and effort for a new user to get a first good result | Direct test (E3) |
| `FD` | Feature depth | 10 | Range of verified capabilities relevant to the use cases | Official docs (E2) plus test |
| `RL` | Reliability | 10 | Errors, outages, consistency across repeated runs | Direct test across 2 or more sessions (E3), status page (E2) |
| `VM` | Value for money | 15 | Usefulness relative to price on the plan a typical audience member needs | Verified pricing (E2) plus test |
| `FT` | Free-tier usefulness | 5 | Whether the free plan alone does real work. `N/A` if there is no free plan | Verified limits (E2) plus test |
| `WP` | Workflow practicality | 10 | Fit in a repeatable workflow: export formats, speed, steps saved | Direct test inside a workflow (E3) |
| `IC` | Integration capabilities | 5 | Verified integrations and API access relevant to the audience | Official docs (E2) |
| `PT` | Privacy and transparency | 10 | Clarity of data handling, terms, pricing, limits and changelog | Official policy and terms (E2) |

Category-specific weights (all sum to 100). A tool uses its primary category's column. Categories not listed use the default.

| Code | Default | `image-generation`, `video-generation`, `audio-voice` | `coding-development` | `research-knowledge` |
| --- | --- | --- | --- | --- |
| OQ | 25 | 30 | 25 | 30 |
| EU | 10 | 10 | 5 | 5 |
| FD | 10 | 10 | 10 | 5 |
| RL | 10 | 5 | 15 | 15 |
| VM | 15 | 15 | 10 | 10 |
| FT | 5 | 5 | 5 | 5 |
| WP | 10 | 10 | 10 | 10 |
| IC | 5 | 5 | 10 | 5 |
| PT | 10 | 10 | 10 | 15 |
| **Total** | 100 | 100 | 100 | 100 |

Reasons: generative media quality dominates; coding values reliability and integration; research values accuracy and transparency (citations, data handling). Changing weights is a policy change by the Owner. It creates a new `weights_version` (W2...). Old evaluations keep their version and are never silently recalculated (rule 8, audit history).

## 3. Scale and anchors

Each dimension gets a score from 1.0 to 5.0 in steps of 0.5, or one of two non-scores: `NOT_RATED` (evidence missing) or `N/A` (dimension does not apply).

| Score | Anchor (generic) |
| --- | --- |
| 5.0 | Clearly strong on this dimension in direct testing or verified facts; no material weakness found for the target audience |
| 4.0 | Good; minor weaknesses that rarely block the use case |
| 3.0 | Acceptable; weaknesses that sometimes need workarounds |
| 2.0 | Weak; frequent problems or a clear gap against the stated use case |
| 1.0 | Fails the use case or is misleading on this dimension |

Dimension-specific anchors (5 / 3 / 1):

| Dim | 5 | 3 | 1 |
| --- | --- | --- | --- |
| OQ | At least 9 of 10 test prompts usable with light edit | 5-6 of 10 usable | 2 or fewer of 10 usable |
| EU | First good result in 10 minutes or less with no docs | 10-30 minutes, needs some docs | Over 60 minutes or fails |
| FD | Covers all stated use cases plus useful extras, all verified | Covers main use cases only | Covers fewer than half of the stated use cases |
| RL | No failures in 20 runs over 2 sessions | 1-3 failures in 20 runs | More than 6 failures in 20 runs |
| VM | Paid plan covers a typical need at a clearly lower cost than alternatives of equal quality | Comparable to alternatives | Clearly more expensive than alternatives of equal quality |
| FT | Free plan completes a real task end to end | Free plan only demonstrates | Free plan is unusable or deceptively labelled |
| WP | Output flows into the next workflow step with no manual conversion | One manual conversion | Needs repeated manual rework |
| IC | Verified integrations or API cover the main audience needs | Some, with gaps | None where the audience clearly needs them |
| PT | Clear privacy terms, stated retention, clear pricing and limits | Partial or hard to find | Unclear or contradictory on data use or pricing |

"Test prompts" means a fixed set of 10 tasks per category, stored as a `test_protocol` (version string, task list, pass rule), so two evaluations can be compared. Protocols are written before testing.

## 4. Calculation

Let `w_i` be the weight and `s_i` the score of rated dimension i. Let `R` be the set of rated dimensions and `A` the set of applicable dimensions (all except `N/A`).

```
rated_weight   = sum(w_i for i in R)
applicable_weight = sum(w_i for i in A)
coverage       = rated_weight / applicable_weight           (0 to 1)
overall        = sum(w_i * s_i for i in R) / rated_weight   (1.0 to 5.0)
overall_shown  = round half up to 1 decimal
```

Rules:

- **C-1** `NOT_RATED` dimensions are excluded from both sums. They are never scored 3 ("average") and never scored high by default. Missing evidence does not help or hurt silently; it lowers coverage and confidence.
- **C-2** If `coverage < 0.70`, no overall score is shown. The tool gets the label "Not enough evidence to rate" and may appear in discovery posts (without a score) but not in premium recommendations or comparisons.
- **C-3** `OQ` must be rated, or no overall score is shown, regardless of coverage.
- **C-4** `N/A` is allowed only for `FT` (no free plan, or free plan is not a concept such as `PAID_ONE_TIME`) and `IC` (when `product_type = MODEL_OR_LIBRARY` and no integration claims are relevant). Any other `N/A` is invalid.
- **C-5** An open-source tool with no vendor plan is not "free tier": `FT` is `N/A`.
- **C-6** Every rated score stores: score, evidence level, `claim_ids` or `test_record_id`, one-sentence rationale.

Score labels (words only; no stars, no "best"):

| Overall | Label |
| --- | --- |
| 4.5 to 5.0 | Excellent for the stated use cases |
| 3.5 to 4.4 | Good, with limits |
| 2.5 to 3.4 | Mixed |
| 1.0 to 2.4 | Weak |

## 5. Evidence levels and minimum evidence

| Level | Definition | Counts for |
| --- | --- | --- |
| `E3` | Direct test by an editor with a `test_record` (date, product version or plan, protocol version, raw results) | Any dimension |
| `E2` | Official documentation, pricing page, terms, status page or changelog | `FD`, `VM`, `FT`, `IC`, `PT`; supports `RL` |
| `E1` | Reputable independent review or benchmark with named author and date | Supports but cannot be the sole basis for `OQ`, `EU`, `RL`, `WP` |
| `E0` | Community feedback, AI-generated summary, vendor marketing claim | Never scores a dimension alone; may prompt a test |

Minimum evidence to rate a dimension:

| Dim | Minimum |
| --- | --- |
| `OQ`, `EU`, `WP` | E3 |
| `RL` | E3 across at least 2 sessions on different days, or E3 plus an E2 status history |
| `FD`, `IC`, `PT` | E2 |
| `VM`, `FT` | E2 for price and limits, plus E3 use of the plan if the score is 4.0 or higher |

A dimension without the minimum is `NOT_RATED`.

## 6. Confidence

| Confidence | Conditions (all) |
| --- | --- |
| `HIGH` | coverage = 100% of applicable weight, `OQ` at E3, at least 80% of applicable weight at E2 or E3, no dimension older than 90 days |
| `MEDIUM` | coverage 85% or more, `OQ` at E3, no dimension older than 180 days |
| `LOW` | coverage 70% to 84%, or any dimension older than 180 days |
| none | coverage below 70% (see C-2) |

Premium recommendation requires overall 3.5 or more and confidence `MEDIUM` or `HIGH`. A `LOW` confidence evaluation can support a "worth watching" note with the confidence stated.

## 7. Comparison rules

1. Compare only tools with the same primary category and a shared use case.
2. Both must have an approved evaluation under the same `weights_version`, the same `test_protocol` version and confidence `MEDIUM` or `HIGH`.
3. Compare by dimension, not only by overall score. A difference of less than 0.3 overall is reported as "similar".
4. State the plan tested for each tool. A paid plan is not compared against a free plan without saying so.
5. Never rank on a dimension that is `NOT_RATED` for either tool; write "not rated".
6. Both tools receive the same space for limitations.

## 8. Re-evaluation rules

| Trigger | Action |
| --- | --- |
| Scheduled: 180 days since latest evaluation | Re-test `OQ`, `EU`, `RL`, `WP` if the product has changed; otherwise re-confirm and set a new date |
| Significant product update (see [10](10-content-lifecycle-and-maintenance.md) section 4) | Re-rate the affected dimensions within 14 days |
| Price or free-tier change | Re-rate `VM` and `FT` within 7 days |
| Privacy or terms change | Re-rate `PT` within 14 days |
| Evidence contradicts a published score | Mark evaluation `UNDER_REVIEW`, correct within 3 days (emergency rules in [07](07-editorial-workflow.md)) |

Each re-evaluation creates a new `evaluation` row with `supersedes_id`. Old ones remain.

## 9. Conflict-of-interest policy

1. The evaluator records `conflict_of_interest` for each evaluation: `NONE`, or a description (affiliate link, free account or credits, sponsor relationship, ownership, employment, friendship).
2. A free account for testing is not a conflict if it is also available to the public. A vendor-provided account or credits with extra features must be disclosed and the review must say so.
3. If a conflict exists, a different person (or the Owner on a separate day, recorded in the audit) reviews the scores before approval.
4. An evaluation of a tool owned by or paid by the project owner cannot be approved as an editorial rating. It may be published only as "Sponsored" or "Own product" with no score.
5. Affiliate links appear only after the evaluation is approved. Scores cannot be edited after an affiliate relationship starts, except by the re-evaluation process.

## 10. Evaluation record fields

| Field | Type | Req | Validation | Example |
| --- | --- | --- | --- | --- |
| `evaluation_id` | string | R | `^EV-[0-9]{4,6}$` | `EV-0001` |
| `tool_id` | string | R | FK | `TL-0002` |
| `weights_version` | string | R | Existing version | `W1` |
| `test_protocol` | string | R | Existing protocol id | `PROTO-WRITING-1` |
| `overall_score` | decimal(2,1) or null | R | Matches calculation in section 4; null if C-2 or C-3 applies | `3.7` |
| `coverage` | decimal(3,2) | R | 0.00 to 1.00 | `1.00` |
| `confidence` | enum | R | `HIGH`, `MEDIUM`, `LOW`, `NONE` | `HIGH` |
| `conflict_of_interest` | string | R | `NONE` or text | `NONE` |
| `evaluator` | string | R | Editor account | `editor-1` |
| `evaluated_at` | datetime | R | UTC | `2026-11-30T09:00:00Z` |
| `status` | enum | R | `DRAFT`, `APPROVED`, `UNDER_REVIEW`, `SUPERSEDED` | `APPROVED` |
| `supersedes_id` | string | O | FK to earlier evaluation | `null` |

Score rows (`evaluation_score`): `evaluation_id`, `dimension_code`, `score` (null if `NOT_RATED` or `N/A`), `state` (`RATED`, `NOT_RATED`, `NA`), `evidence_level`, `claim_ids[]`, `test_record_id`, `rationale`.

## 11. Worked examples (ILLUSTRATIVE)

Tools are fictional ([02](02-tool-data-model.md) section 6). Scores are invented to show the arithmetic. They are not test results about any real product. All three use default weights W1 (writing, audio-voice and design have no category override).

### Example A: DraftPilot (freemium writing tool), all dimensions rated

| Dim | Weight | Score | Weight x score |
| --- | --- | --- | --- |
| OQ | 25 | 4.0 | 100.0 |
| EU | 10 | 4.5 | 45.0 |
| FD | 10 | 3.5 | 35.0 |
| RL | 10 | 4.0 | 40.0 |
| VM | 15 | 3.5 | 52.5 |
| FT | 5 | 3.0 | 15.0 |
| WP | 10 | 4.0 | 40.0 |
| IC | 5 | 3.0 | 15.0 |
| PT | 10 | 3.0 | 30.0 |
| Total | 100 | | 372.5 |

`rated_weight = 100`, `coverage = 1.00`, `overall = 372.5 / 100 = 3.725`, shown **3.7** (half up). Label: Good, with limits. Confidence: `HIGH` if `OQ` is E3, at least 80 weight is E2 or E3 and nothing is older than 90 days. Premium recommendation allowed (3.7 is at least 3.5).

### Example B: LocalScribe (open-source transcription), `FT` not applicable

| Dim | Weight | Score | Weight x score |
| --- | --- | --- | --- |
| OQ | 25 | 3.5 | 87.5 |
| EU | 10 | 2.5 | 25.0 |
| FD | 10 | 3.0 | 30.0 |
| RL | 10 | 3.5 | 35.0 |
| VM | 15 | 5.0 | 75.0 |
| FT | 5 | N/A (rule C-5) | excluded |
| WP | 10 | 3.5 | 35.0 |
| IC | 5 | 3.0 | 15.0 |
| PT | 10 | 5.0 | 50.0 |
| Total rated | 95 | | 352.5 |

`applicable_weight = 95`, `rated_weight = 95`, `coverage = 1.00`. `overall = 352.5 / 95 = 3.7105...`, shown **3.7**. Note that `VM` of 5.0 is allowed only because price is E2 (open licence) and the editor tested it on a real machine (E3); the rationale must mention hardware cost. Confidence `HIGH` under the conditions in section 6.

### Example C: SlideForge (paid), two dimensions not rated

| Dim | Weight | Score | Weight x score |
| --- | --- | --- | --- |
| OQ | 25 | 4.5 | 112.5 |
| EU | 10 | 4.0 | 40.0 |
| FD | 10 | 4.0 | 40.0 |
| RL | 10 | NOT_RATED (tested on one day only) | excluded |
| VM | 15 | 2.5 | 37.5 |
| FT | 5 | 1.5 | 7.5 |
| WP | 10 | 4.0 | 40.0 |
| IC | 5 | NOT_RATED (no integration docs checked) | excluded |
| PT | 10 | 2.0 | 20.0 |
| Total rated | 85 | | 297.5 |

`applicable_weight = 100`, `rated_weight = 85`, `coverage = 0.85`. `overall = 297.5 / 85 = 3.5`, shown **3.5**. Rule C-1 says the two missing dimensions are not filled with a default. Confidence `MEDIUM` (coverage 85%, `OQ` at E3). If the editor had scored the missing dimensions 3.0 "to be neutral", the overall would be `(297.5 + 30 + 15) / 100 = 3.425`, shown 3.4, a number that is not backed by evidence. The framework forbids that. Premium recommendation is allowed at exactly 3.5 with `MEDIUM` confidence, and the post must say that reliability and integrations were not rated.

### Example D: insufficient evidence (shows rule C-2)

A new tool "NoteHarbor" (fictional) has only vendor marketing pages and one community thread. Rated: `FD` 3.0 (E2), `PT` 2.5 (E2), `FT` 3.0 (E2 plus a short test). `OQ` is `NOT_RATED`.

`rated_weight = 25`, `coverage = 0.25`. Rule C-3 (no `OQ`) and C-2 (below 0.70) apply: no overall score, label "Not enough evidence to rate", confidence `NONE`. It stays out of premium recommendations. It may appear in a Free Tool/Resource post without a score.

## 12. Checks that must pass for any evaluation

1. Weights sum to 100 for the chosen `weights_version`.
2. Overall equals the formula for the stored scores (recomputed by anyone from the table).
3. Every `RATED` dimension meets the minimum evidence in section 5.
4. `OQ` is rated if an overall score exists.
5. Coverage and confidence match sections 4 and 6.
6. `conflict_of_interest` is filled in and the reviewer differs from the evaluator when it is not `NONE`.
7. `affiliate_status` of the tool did not influence any score (the reviewer confirms in the checklist in [07](07-editorial-workflow.md)).
