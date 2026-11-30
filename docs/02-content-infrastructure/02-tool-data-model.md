# 02 - Tool Data Model

Status: Phase 2 draft v1.0 | Depends on: [01](01-content-architecture.md) | Used by: [03](03-workflow-data-model.md), [05](05-evaluation-and-rating-system.md), [06](06-source-registry-and-verification.md), [12](12-database-and-implementation-spec.md)

## 1. How to read this model

Every field has a **class**:

- **F (fact)**: a statement about the real product. It needs at least one `claim` with status `VERIFIED` before the tool can reach `APPROVED`. Facts are never opinions.
- **E (editorial)**: written by the editor. May contain opinion. Must be labelled as opinion when shown to users.
- **S (system)**: set by the system or by the workflow.

"Req" values: **R** required at creation, **A** required before `APPROVED`, **P** required before `PUBLISHED`, **O** optional, **C** conditional (rule in the validation column).

Never store an assumption as a fact. If a fact is unknown, store `null` and set the field's claim state to `UNKNOWN` (see section 5). An absent value is not a "no". Example: unknown API availability is `UNKNOWN`, not `false`.

## 2. Field specification

### 2.1 Identity

| Field | Type | Req | Class | Validation | Allowed values | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `tool_id` | string | R | S | Regex `^TL-[0-9]{4,6}$`, unique, immutable | Generated | `TL-0007` | Public stable ID. Used in bot deep links. Never reused after archive. |
| `name` | string | R | F | 1-80 chars, trimmed, official spelling and casing | Free text | `DraftPilot` | Official product name. Not a tagline. |
| `slug` | string | R | S | Regex `^[a-z0-9]+(-[a-z0-9]+)*$`, 2-60 chars, unique | Generated from name | `draftpilot` | URL and bot key. Changing it keeps the old slug in `slug_history`. |
| `description` | string | R | E | 60-280 chars, plain text, no marketing adjectives from the banned list in [09](09-content-quality-standards.md), must state what the tool does and for whom | Free text | `Browser-based writing assistant that drafts and rewrites marketing copy from a short brief.` | One-sentence neutral description. Opinion goes to `editor_summary`. |
| `official_website_url` | string (URL) | R | F | HTTPS, resolves with status 200-399 at last check, host matches `developer_domain` of the source record | URL | `https://draftpilot.example` | Canonical product page. Link-checked per [10](10-content-lifecycle-and-maintenance.md). |
| `developer_name` | string | R | F | 1-120 chars | Free text | `DraftPilot Labs` | Company, organisation or individual maintainer. |
| `is_illustrative` | boolean | R | S | Default `false`. If `true`, the record can never be `APPROVED` or `PUBLISHED` | `true`, `false` | `true` | Marks example data in these documents. A production DB must contain zero rows with `true` outside the test fixture set. |

### 2.2 Classification (details in [04](04-categories-and-taxonomy.md))

| Field | Type | Req | Class | Validation | Allowed values | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `primary_category` | enum | R | E | Exactly 1, must exist in `category` with `level = 1` | The 11 primary slugs in [04](04-categories-and-taxonomy.md) | `writing` | The single best home. Decided by the main use case, not by the vendor's marketing. |
| `subcategory` | string | O | E | 0 or 1, must belong to the chosen primary | Subcategory slug | `marketing-copy` | Narrower filter in the bot. |
| `secondary_categories` | string[] | O | E | 0-2 items, each a primary slug, none equal to `primary_category`, no duplicates | Primary slugs | `["business-marketing"]` | Only when the tool is genuinely used in another domain. |
| `tags` | string[] | O | E | 0-8 items, each must exist in `tag` table, format `namespace:value` | See [04](04-categories-and-taxonomy.md) section 6 | `["use:write-ad-copy","feature:tone-control"]` | Free-form tags are not allowed; new tags go through the taxonomy process. |
| `product_type` | enum | R | F | Exactly 1 | `WEB_APP`, `DESKTOP_APP`, `MOBILE_APP`, `BROWSER_EXTENSION`, `API_SERVICE`, `CLI_TOOL`, `MODEL_OR_LIBRARY`, `PLUGIN_OR_INTEGRATION`, `AGENT_PLATFORM` | `WEB_APP` | How the user accesses it. |
| `supported_platforms` | enum[] | R | F | 1-8 items, no duplicates | `WEB`, `WINDOWS`, `MACOS`, `LINUX`, `IOS`, `ANDROID`, `CHROME_EXTENSION`, `API`, `SELF_HOSTED` | `["WEB","CHROME_EXTENSION"]` | Where it runs. |
| `target_audiences` | enum[] | R | E | 1-4 items | `FREELANCER`, `SOLOPRENEUR`, `CREATOR`, `DEVELOPER`, `GENERAL` | `["FREELANCER","SOLOPRENEUR"]` | The Phase 1 segments plus `GENERAL`. |

### 2.3 Content of the product

| Field | Type | Req | Class | Validation | Allowed values | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `main_use_cases` | object[] | A | F | 1-5 items. Each: `{use_case_key, summary}`. `use_case_key` matches `^[a-z]+(-[a-z0-9]+)+$` and exists as a `use:` tag. `summary` 10-140 chars | See tags | `[{"use_case_key":"write-ad-copy","summary":"Generates ad headline and body variants from a brief."}]` | What users can do, framed as tasks (Phase 1 task-based discovery). |
| `key_features` | object[] | A | F | 2-8 items. Each: `{feature, claim_id}`. Each `claim_id` must point to a `VERIFIED` claim | Free text | `[{"feature":"Tone presets","claim_id":"CLM-000012"}]` | Only features with evidence. |
| `limitations` | object[] | A | F or E | 1-6 items. Each: `{text, basis}` where `basis` is `VERIFIED_FACT` (needs `claim_id`) or `EDITORIAL_OBSERVATION` (needs `evaluation_id` of a direct test) | Free text | `[{"text":"Free plan caps monthly generations.","basis":"VERIFIED_FACT","claim_id":"CLM-000014"}]` | Phase 1 requires limitations on every recommendation. Zero limitations is invalid. If none are known the record is not ready. |
| `integrations` | object[] | O | F | 0-15 items. Each: `{name, kind, claim_id}`; `kind` in `NATIVE`, `ZAPIER`, `MAKE`, `API`, `PLUGIN`, `OTHER` | Free text name | `[{"name":"Google Docs","kind":"NATIVE","claim_id":"CLM-000019"}]` | Only integrations documented by an official source. |
| `supported_languages` | string[] | C | F | Required if the tool processes text, speech or captions. ISO 639-1 codes, 1-60 items. For `UNKNOWN` use `null` | `en`, `ar`, ... | `["en","es","ar"]` | Relevant to a global audience; do not claim "multilingual" without a list or an official statement. |
| `launch_date` | date | O | F | `YYYY-MM-DD`, not in the future. Month-only dates are stored as the first of the month with `launch_date_precision = MONTH` | Date | `2024-03-01` | Only when an official source states it. |
| `last_significant_update_date` | date | O | F | Not in the future; at or after `launch_date` | Date | `2026-10-12` | Date of the last official changelog entry judged significant (see [10](10-content-lifecycle-and-maintenance.md) section 4). |
| `availability_status` | enum | R | F | Exactly 1 | `GENERALLY_AVAILABLE`, `BETA`, `WAITLIST`, `REGION_LIMITED`, `DEPRECATED`, `SHUT_DOWN`, `UNKNOWN` | `GENERALLY_AVAILABLE` | `REGION_LIMITED` needs a note in `availability_notes`. `SHUT_DOWN` forces `SUSPENDED` or `ARCHIVED`. |
| `availability_notes` | string | C | F | Required when status is `REGION_LIMITED`, `BETA` or `WAITLIST`; max 280 chars | Free text | `Not available in the EU as of the stated date.` | Explains the limit. |

### 2.4 Pricing (a tool has 1 to N plans; see section 3)

| Field | Type | Req | Class | Validation | Allowed values | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `pricing_model` | enum | R | F | Exactly 1. Must be consistent with `free_plan_available` and plans (rules P-1 to P-5 below) | `FREE`, `FREEMIUM`, `FREE_TRIAL_THEN_PAID`, `PAID_SUBSCRIPTION`, `PAID_ONE_TIME`, `USAGE_BASED`, `OPEN_SOURCE_FREE`, `OPEN_SOURCE_WITH_PAID_HOSTING`, `CONTACT_SALES` | `FREEMIUM` | Matches the pricing classification in [04](04-categories-and-taxonomy.md) section 9. |
| `free_plan_available` | tri-state | R | F | `true`, `false` or `UNKNOWN` | `true`, `false`, `UNKNOWN` | `true` | A free trial is not a free plan. |
| `free_plan_limitations` | string[] | C | F | Required if `free_plan_available = true`. 1-6 items, each a measurable limit when the vendor states one (number and unit) | Free text | `["Monthly generation cap stated on pricing page (value to verify)"]` | Do not write "limited" with no number if a number is published. |
| `trial_available` | tri-state | R | F | `true`, `false` or `UNKNOWN` | `true`, `false`, `UNKNOWN` | `false` | A free trial is time-limited access to paid features. It is not a free plan. |
| `trial_details` | object | C | F | Required if `trial_available = true`: `{length_days, requires_card}` | Object with `length_days` (integer or null) and `requires_card` (boolean or null) | `{"length_days":14,"requires_card":false}` | Trial length and whether a payment card is required, as published. |
| `pricing_details` | object[] | A | F | Derived from `pricing_plan` rows, see section 3 | Array of `pricing_plan` objects (section 3) | `[{"plan_id":"PLN-000012","plan_name":"Pro","plan_type":"PAID"}]` | Summary of plans. |
| `paid_plan_info` | string | C | F | Required if any plan has `price_amount > 0`; derived from plan rows; max 400 chars | Free text, max 400 chars | `Paid plans billed monthly or yearly; see plan table.` | Short text for bot display. |
| `pricing_verified_at` | datetime (UTC) | A | S | Must equal the `verified_at` of the newest pricing claim. Shown to users with the price (rule P-7) | UTC datetime | `2026-11-30T09:00:00Z` | Mandatory architectural rule 4. |
| `open_source_status` | enum | R | F | Exactly 1 | `PROPRIETARY`, `OPEN_SOURCE`, `OPEN_WEIGHTS`, `SOURCE_AVAILABLE`, `UNKNOWN` | `PROPRIETARY` | `OPEN_SOURCE` requires an OSI-listed licence in `licence_spdx`. Otherwise use `SOURCE_AVAILABLE` or `OPEN_WEIGHTS`. |
| `licence_spdx` | string | C | F | Required if `open_source_status` is `OPEN_SOURCE`; SPDX identifier | SPDX id | `Apache-2.0` | See validation rule. |
| `repository_url` | string (URL) | C | F | Required if open source or source available; HTTPS | URL | `https://github.com/example/localscribe` | See validation rule. |
| `api_availability` | enum | R | F | Exactly 1 | `PUBLIC_API`, `PAID_API_ONLY`, `WAITLIST`, `NONE`, `UNKNOWN` | `PUBLIC_API` | Needs an official docs source for any value other than `UNKNOWN`. |
| `privacy_notes` | object | A | F | `{trains_on_user_data: tri-state, data_location: string or null, retention_summary: string or null, claim_id}`; at least one non-`UNKNOWN` field or all three marked `UNKNOWN` with a note | Object; `trains_on_user_data` in `true`, `false`, `UNKNOWN` | `{"trains_on_user_data":"UNKNOWN","data_location":null,"retention_summary":null,"claim_id":null}` | Only what the vendor's privacy policy or terms state. Never infer. "Not stated" is a valid, honest entry. |
| `commercial_use_notes` | object | C | F | Required for categories `image-generation`, `video-generation`, `audio-voice`, `coding-development`. `{allowed: tri-state, conditions: string or null, claim_id}` | Object; `allowed` in `true`, `false`, `UNKNOWN` | `{"allowed":true,"conditions":"Check plan terms.","claim_id":"CLM-000022"}` | Output usage rights come from official terms. Not legal advice. |

### 2.5 Evidence and status

| Field | Type | Req | Class | Validation | Allowed values | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `source_refs` | string[] | A | S | Derived list of distinct `source_id` values behind the tool's claims; at least 1 `OFFICIAL_*` source | `SRC-0001` | `["SRC-0001","SRC-0002"]` | Read-only view. Truth is in `claim.source_id`. |
| `research_status` | enum | R | S | Exactly 1 | `NOT_STARTED`, `IN_PROGRESS`, `COMPLETE`, `BLOCKED` | `COMPLETE` | `COMPLETE` means all required fields have been looked up, not that they are verified. |
| `verification_status` | enum | R | S | Exactly 1. Derived by rules in section 5 | `UNVERIFIED`, `PARTIALLY_VERIFIED`, `VERIFIED`, `EXPIRED`, `DISPUTED` | `VERIFIED` | Aggregate of claim statuses. |
| `last_verified_at` | datetime (UTC) | A | S | Oldest `verified_at` among required-claim set (the weakest link, not the newest) | UTC datetime | `2026-11-30T09:00:00Z` | Shown to users. Using the oldest date prevents overstating freshness. |
| `next_review_at` | datetime (UTC) | A | S | Earliest `expires_at` among claims, never later than `last_verified_at` + 90 days | UTC datetime | `2026-12-30T09:00:00Z` | Drives the review queue ([10](10-content-lifecycle-and-maintenance.md)). |
| `editorial_status` | enum | R | S | One of the pipeline states, see [07](07-editorial-workflow.md) | `DISCOVERED`, `RESEARCHING`, `DRAFT`, `VERIFICATION`, `EDITORIAL_REVIEW`, `APPROVED`, `SCHEDULED`, `PUBLISHED`, `REJECTED`, `NEEDS_REVISION`, `ARCHIVED`, `OUTDATED`, `SUSPENDED` | `PUBLISHED` | For tools, `PUBLISHED` means "listed in the bot database". `SCHEDULED` is not used for tool records. |
| `created_at` | datetime (UTC) | R | S | Set once | UTC datetime | `2026-11-02T08:15:00Z` | When the record was created. Never changes. |
| `updated_at` | datetime (UTC) | R | S | Updated on every change; never earlier than `created_at` | UTC datetime | `2026-11-30T09:05:00Z` | When the record last changed. Used for sync and audit. |
| `archived_at` | datetime (UTC) | O | S | Soft delete marker. Set only with `editorial_status = ARCHIVED` | UTC datetime or null | `null` | Rows are never hard-deleted ([12](12-database-and-implementation-spec.md)). |

### 2.6 Editorial opinion block (kept apart from facts)

Allowed values for these fields: free text within the stated length limits, except `affiliate_status`, which is an enum (`NONE`, `AFFILIATE`, `SPONSORED`, `PARTNER`) and `latest_evaluation_id`, which is an evaluation ID.

| Field | Type | Req | Class | Validation | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- |
| `editor_summary` | string | P | E | 80-600 chars. Must start with who it suits, and state at least one limitation. Shown with the label "Editorial view" | `Useful for freelancers who write short marketing copy; weaker on long-form structure in our tests.` | Opinion. Allowed only if an approved `evaluation` exists (rule E-1). |
| `best_for` | string[] | P | E | 1-3 items, each 5-100 chars | `["Short ad copy","Rewrites of existing copy"]` | |
| `not_ideal_for` | string[] | P | E | 1-3 items | `["Long reports with citations"]` | |
| `latest_evaluation_id` | string | P | S | Points to the newest `APPROVED` evaluation, see [05](05-evaluation-and-rating-system.md) | `EV-0003` | Ratings live in `evaluation`, never on the tool row as free numbers. |
| `affiliate_status` | enum | R | S | `NONE`, `AFFILIATE`, `SPONSORED`, `PARTNER` | `NONE` | Drives disclosure. Must not affect `latest_evaluation_id` (rule E-2). |

## 3. Pricing plan sub-model

A tool has 1 to 12 `pricing_plan` rows. One row per publicly listed plan.

| Field | Type | Req | Validation | Example |
| --- | --- | --- | --- | --- |
| `plan_id` | string | R | `PLN-` + 6 digits, unique | `PLN-000031` |
| `tool_id` | string | R | FK to tool | `TL-0007` |
| `plan_name` | string | R | 1-60 chars, vendor's name | `Pro` |
| `plan_type` | enum | R | `FREE`, `TRIAL`, `PAID`, `USAGE`, `CUSTOM` | `PAID` |
| `price_amount` | decimal(10,2) or null | C | Required for `PAID` if the vendor publishes a price. `null` with `amount_status = NOT_PUBLISHED` otherwise. Never an estimate | `null` in illustrative records |
| `price_currency` | char(3) | C | ISO 4217, required if `price_amount` is not null | `USD` |
| `billing_period` | enum | C | `MONTH`, `YEAR`, `ONE_TIME`, `USAGE`, `NONE` | `MONTH` |
| `amount_status` | enum | R | `VERIFIED`, `NOT_PUBLISHED`, `PLACEHOLDER` | `PLACEHOLDER` |
| `limits` | object[] | O | `{metric, value, unit}` as published | `[{"metric":"generations","value":null,"unit":"per month"}]` |
| `claim_id` | string | R | FK to a `VERIFIED` claim unless `amount_status = PLACEHOLDER` | `CLM-000013` |
| `verified_at` | datetime | R | Equals the claim's `verified_at` | `2026-11-30T09:00:00Z` |
| `valid_until` | date | O | For promotions; the plan is hidden and the claim expires after this date | `null` |

Consistency rules:

- **P-1** `FREE` model: all plans are `FREE`, no plan has `price_amount > 0`.
- **P-2** `FREEMIUM`: at least one `FREE` plan and at least one `PAID` plan.
- **P-3** `FREE_TRIAL_THEN_PAID`: a `TRIAL` plan, at least one `PAID` plan, no `FREE` plan.
- **P-4** `PAID_SUBSCRIPTION` / `PAID_ONE_TIME`: no `FREE` plan; `billing_period` is `MONTH`/`YEAR` or `ONE_TIME`.
- **P-5** `OPEN_SOURCE_FREE`: `open_source_status` is `OPEN_SOURCE`, and no plan has `price_amount > 0` (hosting costs of the user are not a vendor plan).
- **P-6** A plan with `amount_status = PLACEHOLDER` makes the tool ineligible for `APPROVED` (`is_illustrative` must be `true`).
- **P-7** A price shown to users must come with `verified_at` (mandatory rule 4).
- **P-8** Prices are stored in the vendor's currency. The system does not convert currencies. A USD figure appears only when the vendor publishes USD.

## 4. Fact vs opinion rules

- **E-1** `editor_summary`, `best_for`, `not_ideal_for` and ratings are opinions. They need an approved `evaluation` (at least `LOW` confidence) before publication.
- **E-2** Sponsorship, affiliate status or payment must not change scores, order in "best for" lists, or the decision to list a limitation. A reviewer checks this in the checklist ([07](07-editorial-workflow.md)).
- **E-3** A sentence such as "fast" or "easy" is an opinion unless it states a measured value and method (for example "median 38 s for a 10-minute file on our test machine, see test record EV-0003-T2").
- **E-4** User comments never populate fact fields. They live in `user_feedback`.
- **E-5** AI-generated text in an editorial field must have `authored_by = AI_ASSISTED` in the revision, and a human editor must change status to `EDITORIAL_REVIEW`. The published text must not claim human testing unless a test record exists (see [09](09-content-quality-standards.md)).

## 5. Verification status derivation

Each fact field maps to one or more claims. Claim states: `PROPOSED`, `VERIFIED`, `UNKNOWN`, `DISPUTED`, `EXPIRED`, `SUPERSEDED` (see [06](06-source-registry-and-verification.md)).

| Tool `verification_status` | Rule |
| --- | --- |
| `VERIFIED` | Every field marked `A` or `P` in `F` class has a `VERIFIED` claim or an explicit `UNKNOWN` with a note, and none is expired or disputed |
| `PARTIALLY_VERIFIED` | At least one required claim is `VERIFIED`, at least one is `PROPOSED` or missing |
| `UNVERIFIED` | No `VERIFIED` claims |
| `EXPIRED` | At least one required claim has passed `expires_at` and has not been re-verified |
| `DISPUTED` | Two valid sources conflict, or a column differs from its claim |

Precedence when several apply: `DISPUTED` > `EXPIRED` > `PARTIALLY_VERIFIED` > `VERIFIED`; `UNVERIFIED` only if nothing is verified.

## 6. Example records (ILLUSTRATIVE)

These four records show different pricing models. Names are fictional. Amounts are placeholders. Before any real tool is added, each fact must be sourced under [06](06-source-registry-and-verification.md).

### 6.1 Free tool: QuickCaption (`FREE`)

```json
{
  "tool_id": "TL-0001",
  "name": "QuickCaption",
  "slug": "quickcaption",
  "description": "Browser-based tool that adds burned-in captions to short videos using automatic speech recognition.",
  "official_website_url": "https://quickcaption.example",
  "developer_name": "QuickCaption Team",
  "is_illustrative": true,
  "primary_category": "video-generation",
  "subcategory": "video-editing-assist",
  "secondary_categories": ["audio-voice"],
  "tags": ["use:add-captions", "feature:auto-transcription"],
  "product_type": "WEB_APP",
  "supported_platforms": ["WEB"],
  "target_audiences": ["CREATOR"],
  "pricing_model": "FREE",
  "free_plan_available": true,
  "free_plan_limitations": ["Output limits as published on the vendor page (values to verify)"],
  "trial_available": false,
  "open_source_status": "PROPRIETARY",
  "api_availability": "UNKNOWN",
  "availability_status": "GENERALLY_AVAILABLE",
  "research_status": "COMPLETE",
  "verification_status": "PARTIALLY_VERIFIED",
  "editorial_status": "DRAFT",
  "affiliate_status": "NONE"
}
```

### 6.2 Freemium tool: DraftPilot (`FREEMIUM`)

```json
{
  "tool_id": "TL-0002",
  "name": "DraftPilot",
  "slug": "draftpilot",
  "description": "Browser-based writing assistant that drafts and rewrites marketing copy from a short brief.",
  "official_website_url": "https://draftpilot.example",
  "developer_name": "DraftPilot Labs",
  "is_illustrative": true,
  "primary_category": "writing",
  "subcategory": "marketing-copy",
  "secondary_categories": ["business-marketing"],
  "tags": ["use:write-ad-copy", "feature:tone-control"],
  "product_type": "WEB_APP",
  "supported_platforms": ["WEB", "CHROME_EXTENSION"],
  "target_audiences": ["FREELANCER", "SOLOPRENEUR"],
  "pricing_model": "FREEMIUM",
  "free_plan_available": true,
  "free_plan_limitations": ["Monthly generation cap (value to verify)"],
  "trial_available": false,
  "pricing_details": [
    {"plan_id": "PLN-000011", "plan_name": "Free", "plan_type": "FREE", "price_amount": null, "amount_status": "PLACEHOLDER"},
    {"plan_id": "PLN-000012", "plan_name": "Pro", "plan_type": "PAID", "price_amount": null, "price_currency": "USD", "billing_period": "MONTH", "amount_status": "PLACEHOLDER"}
  ],
  "open_source_status": "PROPRIETARY",
  "api_availability": "PAID_API_ONLY",
  "privacy_notes": {"trains_on_user_data": "UNKNOWN", "data_location": null, "retention_summary": null, "claim_id": null},
  "availability_status": "GENERALLY_AVAILABLE",
  "research_status": "COMPLETE",
  "verification_status": "VERIFIED",
  "last_verified_at": "2026-10-20T09:00:00Z",
  "next_review_at": "2026-11-19T09:00:00Z",
  "editorial_status": "OUTDATED",
  "latest_evaluation_id": "EV-0001",
  "affiliate_status": "NONE"
}
```

This record is also the **outdated tool** example: `next_review_at` has passed, so the daily job sets `verification_status = EXPIRED` and `editorial_status = OUTDATED` (see [10](10-content-lifecycle-and-maintenance.md) section 6). The `VERIFIED` value above shows the state before the job ran; after the job it reads `EXPIRED`.

### 6.3 Paid tool: SlideForge (`PAID_SUBSCRIPTION`)

```json
{
  "tool_id": "TL-0003",
  "name": "SlideForge",
  "slug": "slideforge",
  "description": "Web app that generates editable presentation decks from an outline or a document.",
  "official_website_url": "https://slideforge.example",
  "developer_name": "SlideForge Inc.",
  "is_illustrative": true,
  "primary_category": "design",
  "subcategory": "presentations",
  "secondary_categories": ["business-marketing"],
  "tags": ["use:create-presentation"],
  "product_type": "WEB_APP",
  "supported_platforms": ["WEB"],
  "target_audiences": ["FREELANCER", "SOLOPRENEUR"],
  "pricing_model": "PAID_SUBSCRIPTION",
  "free_plan_available": false,
  "trial_available": true,
  "trial_details": {"length_days": null, "requires_card": null},
  "pricing_details": [
    {"plan_id": "PLN-000021", "plan_name": "Standard", "plan_type": "PAID", "price_amount": null, "price_currency": "USD", "billing_period": "MONTH", "amount_status": "PLACEHOLDER"}
  ],
  "open_source_status": "PROPRIETARY",
  "api_availability": "NONE",
  "availability_status": "GENERALLY_AVAILABLE",
  "research_status": "COMPLETE",
  "verification_status": "PARTIALLY_VERIFIED",
  "editorial_status": "DRAFT",
  "affiliate_status": "NONE"
}
```

### 6.4 Open-source tool: LocalScribe (`OPEN_SOURCE_FREE`)

```json
{
  "tool_id": "TL-0004",
  "name": "LocalScribe",
  "slug": "localscribe",
  "description": "Command-line speech-to-text tool that transcribes audio files on the user's own machine.",
  "official_website_url": "https://localscribe.example",
  "developer_name": "LocalScribe contributors",
  "is_illustrative": true,
  "primary_category": "audio-voice",
  "subcategory": "transcription",
  "secondary_categories": ["productivity"],
  "tags": ["use:transcribe-audio", "feature:runs-locally"],
  "product_type": "CLI_TOOL",
  "supported_platforms": ["WINDOWS", "MACOS", "LINUX", "SELF_HOSTED"],
  "target_audiences": ["DEVELOPER", "CREATOR"],
  "pricing_model": "OPEN_SOURCE_FREE",
  "free_plan_available": true,
  "free_plan_limitations": ["Runs on user hardware; speed depends on the machine"],
  "trial_available": false,
  "open_source_status": "OPEN_SOURCE",
  "licence_spdx": "Apache-2.0",
  "repository_url": "https://github.com/example/localscribe",
  "api_availability": "NONE",
  "supported_languages": ["en"],
  "availability_status": "GENERALLY_AVAILABLE",
  "research_status": "COMPLETE",
  "verification_status": "PARTIALLY_VERIFIED",
  "editorial_status": "DRAFT",
  "affiliate_status": "NONE"
}
```

The licence shown is an example value. A real record would copy the licence from the repository's licence file and cite it.

## 7. Validation requirements (summary)

A tool may enter `EDITORIAL_REVIEW` only if: all `R` and `A` fields are populated; consistency rules P-1 to P-8 hold; `is_illustrative = false`; at least one official source exists. A tool may enter `PUBLISHED` only if additionally: `verification_status = VERIFIED`, `pricing_verified_at` is within 30 days, `latest_evaluation_id` is set, and affiliate disclosure state is recorded. The numbered check list used for acceptance is in [13](13-phase-2-acceptance-criteria.md).
