# 10 - Content Lifecycle and Maintenance

Status: Phase 2 draft v1.0 | Depends on: [05](05-evaluation-and-rating-system.md), [06](06-source-registry-and-verification.md), [07](07-editorial-workflow.md) | Used by: [11](11-content-operations-and-calendar.md), [13](13-phase-2-acceptance-criteria.md)

Principle: never silently present outdated information as verified and current. Every time-sensitive fact has an expiry; expiry changes the state and the label.

## 1. Review schedule by volatility

Claim expiry is set by volatility class (see [06](06-source-registry-and-verification.md) section 5).

| Class | Information | Re-verify every | Review owner |
| --- | --- | --- | --- |
| V1 | Pricing, free-tier limits, trials, promotions | 30 days | Verifier |
| V2 | Features, API, integrations, availability | 90 days | Verifier |
| V3 | Privacy, commercial-use terms, licence, developer info | 180 days | Verifier |
| V4 | Description, launch date, developer name | 365 days | Editor |

Record-level dates ([02](02-tool-data-model.md)): `last_verified_at` is the oldest `verified_at` among required claims; `next_review_at` is the earliest `expires_at`, never more than 90 days after `last_verified_at`.

Workload estimate for the MVP library of 50 tools: V1 reviews are the largest at about 50 pricing checks per 30 days (about 12 per week, roughly 10 minutes each). Tools whose pricing has been stable for 3 consecutive checks may use 60 days if the Owner approves per tool and records why; the default stays 30 days.

## 2. Daily maintenance job (specification)

A scheduled job (to be built in a later phase; manual in the MVP) runs every day and performs:

1. **Expiry sweep:** set claims with `expires_at < now` to `EXPIRED`; recompute tool and workflow `verification_status`; move `PUBLISHED` items with expired required claims to `OUTDATED` (section 6).
2. **Link check:** check `official_website_url` and all source URLs weekly; check links in items scheduled in the next 48 hours daily.
3. **Review queue:** list records ordered by `next_review_at`; flag items due within 7 days.
4. **Orphan check:** records with no active owner.
5. **Dependency check:** workflows whose tools became `OUTDATED`, `SUSPENDED` or `ARCHIVED` ([03](03-workflow-data-model.md) W-3).
6. **Promotion check:** plans or content with `valid_until` in the past are hidden and flagged.

## 3. Pricing-change detection

| Method | Frequency | Note |
| --- | --- | --- |
| Re-open the official pricing page and compare it with the saved copy | At every V1 review (30 days) | Primary method |
| Compare saved copy hash with the live page hash (AI Assistant may do the fetch and diff, a human confirms) | Weekly for the top 20 most-referenced tools | Hash change means "look", not "price changed" |
| Vendor changelog or announcement feed, if any | Weekly | Record as `OFFICIAL_ANNOUNCEMENT` |
| Reader reports via the bot support command | When received | Treated as a lead (`E0`), verified at the source before any change |

On a confirmed change: supersede the pricing claim, update plan rows, mark `verification_status` and set `pricing_verified_at`; re-rate `VM` and `FT` within 7 days; publish a Pricing Change Alert ([08](08-content-templates.md) template 8) within 48 hours for tools that are in published recommendations; check workflows and comparisons that cite the price.

## 4. Feature-change and significant-update detection

A change is **significant** if it changes: an advertised feature used in a recommendation; a free-tier limit; supported platforms or languages; API access; data-handling terms; availability; or the output quality in a way the vendor announces. Minor bug fixes and UI tweaks are not significant.

Detection: changelog or release feed, vendor blog, status page, repository releases (open source), monthly re-test of key workflows for the top 10 tools. Response: set `last_significant_update_date`; mark affected claims `EXPIRED`; re-verify within 14 days; re-evaluate affected dimensions ([05](05-evaluation-and-rating-system.md) section 8); update or retire dependent workflows.

## 5. Special events

| Event | Detection | Immediate action | Follow-up |
| --- | --- | --- | --- |
| **Product shutdown or sunset announced** | Official announcement, `DEPRECATED`, site down 3 days in a row | Set `availability_status = DEPRECATED`; tool to `OUTDATED`; stop recommending; add "ending on [date]" to the record | Suggest verified alternatives; at shutdown set `SHUT_DOWN` and `ARCHIVED`; workflows using it become `OUTDATED` |
| **Removed feature** | Changelog, test failure | Expire the feature claim; revise `key_features` | Fix content that mentions it |
| **Major product update** | Section 4 | Re-verify, re-test, re-rate | Product Update post if audience-relevant |
| **Outdated tutorial** | Tool step no longer matches the product (test fails, UI change reported) | Workflow to `OUTDATED`; banner "Steps may have changed" until fixed | Re-test the workflow end to end; new `test_record` |
| **Expired promotion or deal** | `valid_until` passed | Hide; mark content "Expired"; no silent reuse | Archive deal posts after 7 days |
| **Broken link** | Link check | Source `BROKEN`, claims expire (see [06](06-source-registry-and-verification.md) 7.2) | Fix within 3 days or mark item `OUTDATED` |
| **Ownership change, acquisition or rename** | Announcement | Re-verify developer name, terms and privacy (V3 claims) | Keep slug; add alias |
| **Terms or privacy change** | Legal page diff | Expire V3 claims; re-rate `PT` | Alert if material |
| **Security or safety incident reported about a tool** | Official notice or reputable report | Owner decides to `SUSPENDED`; verify facts before posting | Post a verified notice only; no speculation |

## 6. How expired content is marked and shown

| State of the record | What users see in the bot | What happens to published channel posts |
| --- | --- | --- |
| Claims valid | Normal view with "Last verified: date" | none |
| One V1 claim expired (price) | Price hidden or shown as "Price last verified [date], check the vendor page" in grey text; record shows "Verification expired" | Posts that include the price are not edited silently; an update note is added if a user could be misled (follow-up message with date) |
| Any other required claim expired | Record shows "Needs re-verification since [date]"; not recommended in new posts | none |
| `OUTDATED` | Hidden from recommendations and rankings; visible by direct link with banner "Information may be out of date. Last verified [date]." | Added to the correction list |
| `SUSPENDED` | Hidden | Correction or removal per [07](07-editorial-workflow.md) section 10 |
| `ARCHIVED` | Hidden from lists; direct link shows "Archived on [date]: [reason]" | none |

The label text is fixed (a future bot must show it verbatim): "Last verified: YYYY-MM-DD" and "Information may be out of date. Last verified: YYYY-MM-DD."

## 7. Re-verification requirements

A record moves from `OUTDATED` or `SUSPENDED` back to `VERIFICATION` and then through Gate A again. Re-verification needs: the source opened on the day; saved copy refreshed for pricing and legal; claim superseded if the value changed, or `verified_at` and `expires_at` renewed if not; the `workflow_event` row recording who and when. Renewing without opening the source is not allowed.

## 8. Archiving

Archive when: a product is shut down; the topic is no longer relevant to the audience; a record has been `OUTDATED` for 60 days without an owner; a replacement exists. Archived records keep all claims, sources, evaluations, revisions and audit history. Slugs and IDs are never reused. Archived content is not deleted.

## 9. Example (ILLUSTRATIVE): the DraftPilot expiry

| Date | Event | System action |
| --- | --- | --- |
| 2026-10-20 | Pricing claim CLM-000013 verified | `expires_at` 2026-11-19 |
| 2026-11-12 | Review queue flags it as due within 7 days | Queue entry |
| 2026-11-19 | No re-verification done | Claim not yet shown as expired until the next sweep |
| 2026-11-20 | Daily sweep | Claim `EXPIRED`; tool `verification_status = EXPIRED`; tool `PUBLISHED` -> `OUTDATED` |
| 2026-11-20 | Bot shows banner | "Information may be out of date. Last verified: 2026-10-20." |
| later | Verifier opens the pricing page, compares with the saved copy | If unchanged: new `verified_at`; if changed: supersede, update plan, re-rate `VM`, publish alert |
