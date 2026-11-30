# 11 - Content Operations and Calendar

Status: Phase 2 draft v1.0 | Depends on: [Phase 1 s7](../01-business-foundation.md), [07](07-editorial-workflow.md), [08](08-content-templates.md), [09](09-content-quality-standards.md), [ADR 0003](../decisions/0003-friday-deals-and-free-resources.md) | Used by: [12](12-database-and-implementation-spec.md), [13](13-phase-2-acceptance-criteria.md)

Phase 1 sets one meaningful publication per day with a fixed weekly structure. This document turns it into daily objectives, deadlines and rules. Quality comes before the calendar: a day with no item that passes the gates is skipped or shortened, never filled with weak content.

## 1. Weekly structure

Phase 1 names are kept. Friday is clarified in ADR 0003 (Proposed): "Verified Deals" stays, and genuinely free tools and resources are included.

| Day | Phase 1 name | Primary template ([08](08-content-templates.md)) | Daily objective | Public channel | Premium channel |
| --- | --- | --- | --- | --- | --- |
| Mon | AI Tool Discovery | 1 (and 9 when a recommendation is ready) | Introduce one verified tool by the task it solves | Short version (template 1 public) | Full version with cost, evidence and limitations (template 1 premium or 9) |
| Tue | Practical Workflow | 4 | Teach one workflow with a verified result | Teaser: outcome, tools, step 1 | Full workflow |
| Wed | AI Updates | 6 (and 8 when a price changes) | Report verified changes that affect the audience | Only changes affecting many readers, short | Update with effect on our records |
| Thu | Tool Comparison | 3 | Help choose between two tools for one use case | Two-line summary | Full comparison |
| Fri | Verified Deals (and Free Resources) | 7 or a verified deal (see section 7) | Show one verified saving or genuinely free resource | Full post (Phase 1 acquisition) | Same item plus the premium-only deal if any |
| Sat | Tutorial | 4 (single-tool variant) | Show how to do one task step by step in one tool | None (optional teaser) | Full tutorial |
| Sun | Weekly Digest | 5 | Summarise the week and corrections | Short digest (3 items) | Full digest |

Phase 1 also says Free Explorer gets "weekly public discoveries" and the premium tier gets "daily curated discoveries". The split above satisfies both: public posts are 3 to 4 per week (Mon, Wed when relevant, Fri, Sun); premium is every day. The public cadence is an operating choice that the Owner may change without a Phase 1 amendment (it is not a Phase 1 requirement). Whether public posts can also be daily is open (D-11 in [PHASE-2-REPORT.md](PHASE-2-REPORT.md)).

Publication time of day is not fixed by Phase 1 and depends on where the audience is (global). It is deferred (D-5 in the report). This document uses `P` for the publish time of a slot.

## 2. Preparation and review deadlines (relative to `P`)

| Milestone | Deadline | Owner role | What must be true |
| --- | --- | --- | --- |
| Topic chosen and sources collected | `P` minus 5 days | Researcher | Candidate has at least one official source; `RESEARCHING` or later |
| Draft complete | `P` minus 3 days | Editor | State `DRAFT` and submitted |
| Verification complete (Gate A) | `P` minus 2 days | Verifier | State `EDITORIAL_REVIEW` |
| Editorial review complete (Gate B) | `P` minus 1 day | Approver | State `APPROVED` |
| Scheduled and pre-release check done (Gate C, first pass) | `P` minus 12 hours | Approver | State `SCHEDULED` |
| Final freshness and link check | `P` minus 2 hours | System or Verifier | Passed, or item unscheduled |
| Publication | `P` | Scheduler | Revision hash matches |

News-type items (Wednesday updates, pricing alerts) use a compressed schedule: draft by `P` minus 6 hours, verification and approval by `P` minus 1 hour. Compression never removes a gate.

## 3. Buffer and capacity

For 10-15 members and a one-person to small team operation, the plan assumes about 3 to 4 hours of production per post. Weekly capacity is therefore about 20 to 28 hours if all seven days are produced. If less time is available, reduce frequency, not verification. The Owner may reduce the schedule to 5 days (keep Mon, Tue, Thu, Fri, Sun) as a temporary mode; this is a calendar change, not a Phase 1 change, and is recorded in the operating log.

Maintain a buffer of at least 3 `APPROVED` items at all times (evergreen items such as tutorials and workflows) so a failed verification does not leave a gap.

## 4. Scheduling rules

1. One primary publication per day per audience tier (Phase 1). Event-driven alerts (pricing change, safety, correction) are additional and do not count against the calendar.
2. Only `SCHEDULED` items publish. The scheduler publishes the stored revision hash only.
3. No scheduling an item whose claims expire before `P` plus 7 days (V1) without a note.
4. Do not publish two items about the same tool within 7 days unless it is an alert or correction.
5. Do not publish a comparison before both tools have a published record.
6. Premium posts that share a subject with a public post must add information (template 11 rule).
7. Affiliate posts must not be placed in more than 2 of 7 daily slots in a week, so recommendations stay driven by usefulness (guideline; the Owner may change it).
8. Holiday or outage: the Owner moves the slot; no catch-up flooding.

## 5. Content reuse rules

| Case | Rule |
| --- | --- |
| Public version from premium | Create a separate revision. Remove premium-only content. Approve separately |
| Weekly digest items | Only items already published and approved; digest adds no new unverified facts |
| Republishing an old post | Allowed only after re-verification (new `verified_at`) and a visible "Updated [date]" label |
| Evergreen tutorials | Republish at most once per 90 days, after re-test |
| Vendor text | No copying of vendor marketing copy. Short factual quotes with attribution only |
| Cross-posting to other platforms (Phase 1 acquisition channels) | Only the public version; same disclosure; links to official sources |
| AI-generated drafts reused across tools | Not allowed to be pasted with names swapped. Each post must be based on that tool's own claims |

## 6. Minimum publishing requirements

An item may fill a slot only if it passes the minimum publication requirements in [09](09-content-quality-standards.md) section 2. Specific minimums:

| Day | Additional minimum |
| --- | --- |
| Mon | One tool with `VERIFIED` pricing (dated within 30 days) and one limitation |
| Tue, Sat | Workflow has a `test_record` for premium; otherwise label "not tested" and publish under the Free Resource template only |
| Wed | The change has an official source |
| Thu | Both tools have approved evaluations with confidence `MEDIUM` or higher |
| Fri | Deal or free status verified on the vendor page within 48 hours before `P`; expiry date shown |
| Sun | At least 3 qualifying items, or the short digest rule in section 7 |

## 7. Missed or weak slots

| Situation | Decision rule |
| --- | --- |
| Item fails Gate A or B by the deadline | Replace with a buffer item (section 3). If none, skip the public post, post a short premium note |
| No buffer item | Skip the slot. Do not publish unverified content. Add one line in the Sunday digest if members could have expected the post |
| Item approved but publication fails (technical) | Retry within 2 hours; then publish at the next slot and log the miss |
| Verified deal missing (Friday) | Publish a free tool or resource (template 7); if none, skip |
| Too few items for Sunday | Publish a "short digest" with the items that exist and the corrections, no padding |
| Error found after publication | Emergency correction ([07](07-editorial-workflow.md) section 10) |

Tracking: `calendar_slot.status` values are `PLANNED`, `FILLED`, `SKIPPED`, `MISSED` (with reason code). A skipped slot is not a failure; publishing weak content is.

Friday definition (ADR 0003): a **verified deal** is a discount, credit or extended trial from the vendor with a stated end date that we checked on the vendor page; a **free resource** is a free tool, free plan, open-source tool, or a free template or guide with a licence that permits linking. Affiliate deals follow disclosure rules in [09](09-content-quality-standards.md).

## 8. Performance feedback loop

Phase 1 asks for "performance analysis" as the last pipeline step and lists success metrics (bot users, weekly active, paying members, weekly publications, free-to-paid rate, support response). Privacy-conscious analytics: no personal data in content metrics.

| Metric (`content_metric`) | Source | Used for |
| --- | --- | --- |
| Views or reach per post | Channel statistics (when available) | Topic interest |
| Reactions, saves | Channel or bot events | Usefulness (Q4 target) |
| Link clicks | Tracked links with no personal ID | Which tools or workflows get interest |
| Bot searches by task | Bot events | Gaps in coverage; new tool candidates |
| Free-to-paid conversion events | Bot funnel | Public content effect |
| Unsubscribes and refunds after a post | Channel and payment data (aggregate) | Quality and trust problems |
| Corrections and incidents | Editorial log | Quality |
| Weekly publications | Calendar | Phase 1 target of 7 |

Loop:

1. **Weekly (Sunday or Monday, 30 minutes):** review the previous week's metrics next to the calendar.
2. **Monthly:** run the quality review ([09](09-content-quality-standards.md) section 7), look at the top and bottom three items by saves and clicks, adjust the topic list.
3. **Decisions allowed from metrics:** topic and format choice, timing, depth. **Not allowed:** changing scores, hiding limitations, or choosing tools by commission.
4. **Search gaps:** the bot's most common unmatched task searches become `DISCOVERED` candidates.
5. Metrics are stored with the content item ID so later phases can build the dashboard.
