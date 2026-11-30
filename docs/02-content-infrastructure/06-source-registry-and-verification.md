# 06 - Source Registry and Verification

Status: Phase 2 draft v1.0 | Depends on: [01](01-content-architecture.md), [02](02-tool-data-model.md) | Used by: [05](05-evaluation-and-rating-system.md), [07](07-editorial-workflow.md), [10](10-content-lifecycle-and-maintenance.md), [12](12-database-and-implementation-spec.md)

Phase 1 rules implemented here: prefer official docs, verify links before publishing, never invent features or pricing, separate fact from opinion.

## 1. Source types

| Type code | Description | Default reliability |
| --- | --- | --- |
| `OFFICIAL_WEBSITE` | Vendor marketing or product pages | R2 (good for existence and positioning; not enough alone for limits) |
| `OFFICIAL_DOCS` | Vendor documentation, help centre, API reference | R1 |
| `OFFICIAL_PRICING` | Vendor pricing page or in-app plan page | R1 for current price and limits |
| `OFFICIAL_CHANGELOG` | Release notes, changelog, status page | R1 |
| `OFFICIAL_ANNOUNCEMENT` | Vendor blog post, press release, official social account | R2 |
| `OFFICIAL_LEGAL` | Terms of service, privacy policy, licence file | R1 |
| `INDEPENDENT_REVIEW` | Named reviewer or outlet with date and method | R3 |
| `DIRECT_TEST` | Our own test, recorded in a `test_record` | R1 for what was tested, on the date and plan tested |
| `COMMUNITY_FEEDBACK` | Forum, social post, user review | R4 |
| `AI_GENERATED_NOTE` | Output of an AI assistant | R5, never evidence by itself |

Reliability classes: **R1** primary and authoritative for its subject. **R2** primary but promotional. **R3** secondary, independent. **R4** anecdotal. **R5** untrusted.

## 2. Source record

| Field | Type | Req | Validation | Example |
| --- | --- | --- | --- | --- |
| `source_id` | string | R | `^SRC-[0-9]{4,6}$`, unique | `SRC-0001` |
| `related_type` | enum | R | `TOOL`, `WORKFLOW`, `CONTENT_ITEM`, `GENERAL` | `TOOL` |
| `related_id` | string | C | FK for the related type, null only for `GENERAL` | `TL-0002` |
| `url` | string | C | HTTPS preferred; required unless type is `DIRECT_TEST` or `AI_GENERATED_NOTE` | `https://draftpilot.example/pricing` |
| `source_type` | enum | R | Section 1 codes | `OFFICIAL_PRICING` |
| `publisher` | string | R | 1-120 chars. For official types it must be the developer of the tool | `DraftPilot Labs` |
| `accessed_at` | datetime | R | UTC, when a human or the system last opened it successfully | `2026-11-30T09:00:00Z` |
| `published_at` | date | O | Date on the page if shown. Never guessed | `null` |
| `information_supported` | string[] | R | Field paths the source supports, e.g. `pricing_plans`, `free_plan_limitations` | `["pricing_plans"]` |
| `reliability` | enum | R | `R1`..`R5`, default from type, can be lowered, never raised without a note | `R1` |
| `verification_status` | enum | R | `UNCHECKED`, `CHECKED`, `BROKEN`, `INACCESSIBLE`, `OUTDATED` | `CHECKED` |
| `archive_ref` | string | O | A saved copy: archive URL or file reference. Required for `OFFICIAL_PRICING` and `OFFICIAL_LEGAL` | `archive:2026-11-30-draftpilot-pricing.pdf` |
| `content_hash` | string | O | Hash of the saved copy | `sha256:...` |
| `notes` | string | O | Max 500 chars | `Prices shown in USD only.` |
| `created_at`, `updated_at` | datetime | R | UTC | |

Rules: **S-1** A source row is never edited to point to a different page; a new row is created. **S-2** `publisher` for official types must match the domain owner stated on the vendor's site. **S-3** A saved copy (`archive_ref`) is mandatory for pricing and legal pages because those change without notice; without it, pricing cannot be re-audited.

## 3. Claim record (the checked statement)

A claim connects a statement about a tool or workflow to one or more sources.

| Field | Type | Req | Validation | Example |
| --- | --- | --- | --- | --- |
| `claim_id` | string | R | `^CLM-[0-9]{6}$` | `CLM-000013` |
| `subject_type`, `subject_id` | enum, string | R | `TOOL` or `WORKFLOW`, FK | `TOOL`, `TL-0002` |
| `field_path` | string | R | A fact field from [02](02-tool-data-model.md) or [03](03-workflow-data-model.md) | `pricing_details.PLN-000012` |
| `statement` | string | R | 10-300 chars. One checkable statement, no opinion | `The Pro plan is listed as paid and billed monthly.` |
| `value_json` | json | R | The structured value that the tool column holds | `{"plan_type":"PAID","billing_period":"MONTH"}` |
| `source_id` | string | R | FK to source (one source per claim; corroboration uses additional claim rows for the same field) | `SRC-0001` |
| `evidence_level` | enum | R | `E1`, `E2`, `E3` (see [05](05-evaluation-and-rating-system.md)); `E0` cannot be `VERIFIED` | `E2` |
| `state` | enum | R | `PROPOSED`, `VERIFIED`, `UNKNOWN`, `DISPUTED`, `EXPIRED`, `SUPERSEDED` | `VERIFIED` |
| `proposed_by` | string | R | Account or `AI_ASSISTANT` | `AI_ASSISTANT` |
| `verified_by` | string | C | Human account; required for `VERIFIED`; must differ from `AI_ASSISTANT` | `editor-1` |
| `verified_at` | datetime | C | Required for `VERIFIED` | `2026-11-30T09:00:00Z` |
| `expires_at` | datetime | C | Required for `VERIFIED`; set from volatility class (section 5) | `2026-12-30T09:00:00Z` |
| `supersedes_id` | string | O | The previous claim for the same field | `CLM-000008` |

Rules: **CL-1** Only a human sets `VERIFIED`. **CL-2** The verifier must open the source and see the statement; reading an AI summary is not verification. **CL-3** A new value creates a new claim and sets the old one to `SUPERSEDED` (history kept). **CL-4** `UNKNOWN` is a valid claim state: "we looked and the vendor does not say". It is shown honestly ("Not stated by the vendor").

## 4. Evidence rules by information type

| Information | Minimum source | Corroboration | Must record | Never |
| --- | --- | --- | --- | --- |
| Pricing (amount, currency, period) | `OFFICIAL_PRICING` (R1), with saved copy | None needed if the page is clear; if the page needs a login or region, record the region and plan view used | `verified_at`, region, currency, tax-inclusive or not | Convert currencies, estimate, use a price from a review or an AI note |
| Free-tier limits | `OFFICIAL_PRICING` or `OFFICIAL_DOCS` | A direct test (`E3`) if the vendor wording is vague | The exact numbers and units as published | Say "unlimited" unless the vendor says it, with its fair-use note |
| Feature availability | `OFFICIAL_DOCS` (R1) or `DIRECT_TEST` | Marketing page alone is not enough for a feature that affects a recommendation | Plan that includes the feature | Treat a roadmap or "coming soon" as available |
| API access | `OFFICIAL_DOCS` | A docs page that shows endpoints, auth and pricing | Plan or access conditions | Claim API access from a marketing mention |
| Integrations | `OFFICIAL_DOCS` or integration directory of the vendor | Partner page if the integration is built by a partner | Whether native or third-party | List an integration from a review only |
| Privacy claims | `OFFICIAL_LEGAL` (policy, terms, DPA) with saved copy | None; quote exact clause location | Policy date or version | Infer "does not train on your data" from silence. Silence is `UNKNOWN` |
| Commercial-use rights | `OFFICIAL_LEGAL` | Vendor FAQ as support | Plan and clause location | Give legal advice. Always link the terms |
| Product availability | `OFFICIAL_WEBSITE`, `OFFICIAL_DOCS`, or `OFFICIAL_CHANGELOG`; sign-up test | A direct sign-up attempt for `GENERALLY_AVAILABLE` | Region limits | Call a waitlist "available" |
| Open-source status and licence | Licence file in the official repository | Repository page | Licence id and commit or release checked | Call it open source from marketing text |
| Launch or update dates | Official changelog or release page | | Page and date | Guess from a social post |
| Performance, quality, speed | `DIRECT_TEST` with `test_record` | Independent benchmark as E1 context only | Protocol, date, plan, product version | Repeat vendor performance numbers as our results |
| Popularity (users, funding) | Official statement or reputable report | Not needed if clearly attributed | Source, date, attribution in the text | Use as a quality signal |

**Official sources are preferred for product facts.** Independent reviews and community feedback may supplement, and must be labelled as such wherever shown (for example "A third-party review reports ..."). They cannot replace an official source for pricing, limits, privacy or licence.

## 5. Verification expiry (volatility classes)

| Class | Applies to | `expires_at` = `verified_at` + |
| --- | --- | --- |
| V1 high | Pricing, free-tier limits, trials, promotions | 30 days (promotions: also the end date) |
| V2 medium | Feature availability, API, integrations, availability status | 90 days |
| V3 low | Privacy, commercial-use terms, open-source licence, developer info | 180 days |
| V4 static | Description, launch date, developer name | 365 days |

A claim past `expires_at` is `EXPIRED`; the tool or workflow inherits `EXPIRED` verification status ([02](02-tool-data-model.md) section 5). Maintenance steps are in [10](10-content-lifecycle-and-maintenance.md).

## 6. Direct testing (`test_record`)

| Field | Type | Req | Example |
| --- | --- | --- | --- |
| `test_id` | string | R | `TST-0001` (`^TST-[0-9]{4,6}$`) |
| `subject_type`, `subject_id` | enum, string | R | `TOOL`, `TL-0004` |
| `tester` | string | R | `editor-1` |
| `tested_at` | datetime | R | UTC |
| `plan_tested` | string | R | `Free plan`, `Pro plan`, `self-hosted v1.2` |
| `product_version_or_date` | string | R | Version or the day the interface was used |
| `protocol_id` | string | R | `PROTO-AUDIO-1` |
| `inputs_summary` | string | R | What was used, without private data |
| `results` | json | R | Raw outcomes per task (pass, fail, time) |
| `notes` | string | O | Problems seen |
| `evidence_files` | string[] | O | Screenshots or logs, no secrets or personal data |

Rules: **TR-1** Only a human can create a `DIRECT_TEST` record. **TR-2** An AI assistant can help run or summarise a test but the human tester is the one who attests. **TR-3** A test record applies only to the plan and version tested. **TR-4** Never invent test results. A published statement such as "we tested X" must link to a `test_record`. If there is no record, the statement is not allowed (see [09](09-content-quality-standards.md)).

## 7. Handling problems

### 7.1 Conflicting sources

1. Compare source types. An R1 official source wins over R3 and R4. Two R1 sources that disagree (for example pricing page vs docs) are a conflict.
2. Compare dates. The newer verified R1 wins only if the older one is shown to be outdated (for example a changelog entry).
3. If it is not clear, set the claim `DISPUTED`; the tool becomes `DISPUTED`; the content that uses it moves to `NEEDS_REVISION` or is blocked from approval.
4. Test directly if possible (`E3`), then record the result as a new claim; keep both source rows.
5. If the vendor can be asked, record the contact date and reply as a note. A vendor reply by email is `OFFICIAL_ANNOUNCEMENT` type only if saved and attributable.
6. A disputed fact that cannot be resolved is written as "Sources differ" or left out. It is never averaged or guessed.

### 7.2 Broken or inaccessible sources

| Situation | Action | Time limit |
| --- | --- | --- |
| HTTP 404 or domain gone | Source `BROKEN`. Claims depending only on it become `EXPIRED`. Look for the new URL on the vendor's site. If the product page is gone: check shutdown (see [10](10-content-lifecycle-and-maintenance.md) section 7) | 3 days |
| Temporary error (5xx, timeout) | Retry on three separate days. If still failing, `INACCESSIBLE` | 3 retries |
| Login or region wall | Record in `notes`. Use another official source or a human with access. Never use account sharing or private credentials from others | Before next review |
| Paywalled third-party review | Do not cite what you cannot read | n/a |
| Page changed content | Compare saved copy with the live page. If different, new source row and re-verify claims | At detection |

### 7.3 Outdated information

A source is `OUTDATED` when a newer official source contradicts it or when its date is older than the volatility class allows. Outdated sources cannot support a `VERIFIED` claim. See [10](10-content-lifecycle-and-maintenance.md).

### 7.4 AI-assisted research limits

The AI assistant may find candidate sources, extract values and draft statements. Every AI-extracted value enters as `PROPOSED` with `proposed_by = AI_ASSISTANT`. AI output is never itself a source (`AI_GENERATED_NOTE`, R5). If an AI assistant cannot show the URL and the text, the claim cannot be verified. A fabricated citation found at any stage is a quality incident ([09](09-content-quality-standards.md) section 6).

## 7.5 Example (ILLUSTRATIVE): a pricing claim with its source

Source:

```json
{
  "source_id": "SRC-0001",
  "related_type": "TOOL",
  "related_id": "TL-0002",
  "url": "https://draftpilot.example/pricing",
  "source_type": "OFFICIAL_PRICING",
  "publisher": "DraftPilot Labs",
  "accessed_at": "2026-10-20T09:00:00Z",
  "published_at": null,
  "information_supported": ["pricing_details", "free_plan_limitations"],
  "reliability": "R1",
  "verification_status": "CHECKED",
  "archive_ref": "archive:ILLUSTRATIVE-draftpilot-pricing-2026-10-20",
  "notes": "ILLUSTRATIVE. Example domain; no real product."
}
```

Claim:

```json
{
  "claim_id": "CLM-000013",
  "subject_type": "TOOL",
  "subject_id": "TL-0002",
  "field_path": "pricing_details.PLN-000012",
  "statement": "The Pro plan is listed as paid and billed monthly (amount placeholder in this example).",
  "value_json": {"plan_type": "PAID", "billing_period": "MONTH"},
  "source_id": "SRC-0001",
  "evidence_level": "E2",
  "state": "EXPIRED",
  "proposed_by": "AI_ASSISTANT",
  "verified_by": "editor-1",
  "verified_at": "2026-10-20T09:00:00Z",
  "expires_at": "2026-11-19T09:00:00Z"
}
```

`expires_at` = `verified_at` + 30 days (V1). On 2026-11-30 the claim is past expiry, so the state is `EXPIRED`, which causes the DraftPilot outdated-tool example in [02](02-tool-data-model.md). The correct fix is to re-open the pricing page, compare with the saved copy, and either re-verify (new `verified_at`) or supersede the claim.

## 8. Verification checklist (per claim)

1. The source is open and the statement is visible in it.
2. The statement matches the value in `value_json` exactly (numbers, units, plan, region).
3. The source type is allowed for this information type (section 4).
4. The `publisher` is the vendor for official types.
5. A saved copy exists for pricing and legal.
6. `evidence_level`, `verified_by`, `verified_at`, `expires_at` are set; the verifier is human.
7. If another source disagrees, the conflict procedure (7.1) was run.
