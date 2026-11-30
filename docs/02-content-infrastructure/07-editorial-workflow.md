# 07 - Editorial Workflow

Status: Phase 2 draft v1.0 | Depends on: [01](01-content-architecture.md), [06](06-source-registry-and-verification.md), [05](05-evaluation-and-rating-system.md) | Used by: [08](08-content-templates.md), [10](10-content-lifecycle-and-maintenance.md), [12](12-database-and-implementation-spec.md)

Phase 1 workflow: research -> AI-assisted preparation -> human verification -> editorial approval -> scheduling -> publishing -> performance analysis. This document maps those steps onto states and gates.

## 1. Subjects of the pipeline

The same 13 states apply to `tool`, `workflow` and `content_item`. Differences:

| Subject | `SCHEDULED` | `PUBLISHED` means |
| --- | --- | --- |
| `content_item` | Used | A revision was sent to a channel or the bot |
| `tool`, `workflow` | Not used (`APPROVED` goes straight to `PUBLISHED`) | Visible in the bot library |

## 2. State diagram

```mermaid
stateDiagram-v2
    [*] --> DISCOVERED
    DISCOVERED --> RESEARCHING
    DISCOVERED --> REJECTED
    RESEARCHING --> DRAFT
    RESEARCHING --> REJECTED
    DRAFT --> VERIFICATION
    DRAFT --> REJECTED
    VERIFICATION --> EDITORIAL_REVIEW
    VERIFICATION --> NEEDS_REVISION
    VERIFICATION --> REJECTED
    EDITORIAL_REVIEW --> APPROVED
    EDITORIAL_REVIEW --> NEEDS_REVISION
    EDITORIAL_REVIEW --> REJECTED
    NEEDS_REVISION --> DRAFT
    APPROVED --> SCHEDULED
    APPROVED --> PUBLISHED
    APPROVED --> NEEDS_REVISION
    APPROVED --> SUSPENDED
    SCHEDULED --> PUBLISHED
    SCHEDULED --> APPROVED
    SCHEDULED --> SUSPENDED
    PUBLISHED --> OUTDATED
    PUBLISHED --> SUSPENDED
    PUBLISHED --> ARCHIVED
    OUTDATED --> VERIFICATION
    OUTDATED --> SUSPENDED
    OUTDATED --> ARCHIVED
    SUSPENDED --> VERIFICATION
    SUSPENDED --> ARCHIVED
    REJECTED --> DISCOVERED
    REJECTED --> ARCHIVED
    ARCHIVED --> [*]
```

## 3. State definitions

Roles: R = Researcher, E = Editor, V = Verifier, A = Approver, O = Owner, AI = AI Assistant ([01](01-content-architecture.md) section 6). "May enter" means the role that is allowed to perform the transition.

| State | Meaning | Entry requirements | Allowed next states | Responsible role | Required evidence | Exit conditions |
| --- | --- | --- | --- | --- | --- | --- |
| `DISCOVERED` | Candidate noticed; nothing trusted yet | Name, one URL, discovery note, passes tool definition tests 1 and 2 in [01](01-content-architecture.md) section 2 | `RESEARCHING`, `REJECTED` | R (AI may create) | One URL | Researcher accepts for research and records why it fits Phase 1 audience |
| `RESEARCHING` | Gathering sources and proposed claims | Accepted candidate | `DRAFT`, `REJECTED` | R, AI assists | Source rows for each required fact; AI output stays `PROPOSED` | All required fields looked up (`research_status = COMPLETE`) or marked `UNKNOWN` |
| `DRAFT` | Record or post being written | Research complete | `VERIFICATION`, `REJECTED` | E | Draft text; each fact refers to a claim | Editor submits; template required sections complete ([08](08-content-templates.md)) |
| `VERIFICATION` | Human checks claims and tests | Draft submitted | `EDITORIAL_REVIEW`, `NEEDS_REVISION`, `REJECTED` | V | Every claim `VERIFIED` or `UNKNOWN` with note; test record where a "we tested" statement exists; links checked | No claim is `PROPOSED`, `DISPUTED` or expired; verification checklist (section 5.1) signed |
| `EDITORIAL_REVIEW` | Editorial and quality check | Verification passed | `APPROVED`, `NEEDS_REVISION`, `REJECTED` | E (reviewer, see ADR 0005) | Editorial checklist (5.2), evaluation approved if scores or opinions are used | Reviewer signs checklist; conflict-of-interest check done |
| `APPROVED` | Cleared for release; text frozen | Human approval by Approver recorded in `workflow_event` | `SCHEDULED`, `PUBLISHED`, `NEEDS_REVISION`, `SUSPENDED` | A | Signed checklists, revision hash | Scheduled, published, or pulled back |
| `SCHEDULED` | Locked to a slot | Slot in [11](11-content-operations-and-calendar.md); pre-publish freshness check passed | `PUBLISHED`, `APPROVED`, `SUSPENDED` | A | Slot, audience tier, revision hash | Published at slot time, or unscheduled |
| `PUBLISHED` | Live | Publisher action sent the approved revision hash | `OUTDATED`, `SUSPENDED`, `ARCHIVED` | A (O for archive) | Message IDs, published time | Review date reached, change detected, correction needed |
| `REJECTED` | Will not proceed | Reason code and note | `DISCOVERED` (O only), `ARCHIVED` | Role that rejects | Reason code ([section 6](#6-rejection-criteria)) | Owner reopens or archives |
| `NEEDS_REVISION` | Returned with specific changes | Reviewer note listing each required change | `DRAFT` | Role that returns | Change list | Editor addresses each item |
| `ARCHIVED` | Retired, kept for history | Reason; replacement noted if any | none (terminal) | O | Reason | Never deleted; cannot be republished (create a new record instead) |
| `OUTDATED` | Information no longer reliably current | Claim expired, change detected, or link broken | `VERIFICATION`, `SUSPENDED`, `ARCHIVED` | V | Expiry date or change source | Re-verified, suspended or archived |
| `SUSPENDED` | Pulled from users because of a risk | Reason (inaccuracy, shutdown, legal, safety, dispute) | `VERIFICATION`, `ARCHIVED` | A | Reason, time, scope | Issue fixed and verification passes, or archived |

## 4. Gates and human approval

| Gate | Between | What must be true | Who decides |
| --- | --- | --- | --- |
| A: verification | `DRAFT` to `EDITORIAL_REVIEW` | Section 5.1 checklist passed | V (human) |
| B: editorial approval | `EDITORIAL_REVIEW` to `APPROVED` | Section 5.2 checklist passed | A (human) |
| C: release | `APPROVED` or `SCHEDULED` to `PUBLISHED` | Pre-release check (section 5.3) passed and the revision hash equals the approved hash | A (human), or the scheduler acting on a human-scheduled item |

AI rules:

1. AI may research, extract, summarise and prepare drafts.
2. AI may not set a claim to `VERIFIED`, approve, schedule, publish, suspend, archive, or edit a published revision.
3. AI output is flagged `authored_by = AI_ASSISTED` and stays so after human edits unless the editor rewrites it and attests.
4. If AI-assisted text reaches publication, the template's disclosure rule applies ([09](09-content-quality-standards.md) section 5).
5. The scheduler (future component) may publish only items a human put in `SCHEDULED`, and only the stored hash.

## 5. Review checklists

### 5.1 Verification checklist (Gate A)

| # | Check | Pass rule |
| --- | --- | --- |
| V1 | Every product fact has a claim | 100% |
| V2 | Every claim is `VERIFIED` or `UNKNOWN` with a note | 100%, none `PROPOSED` or `DISPUTED` |
| V3 | Claims not expired at the planned publish time | 100% |
| V4 | Pricing claims have a saved copy and a `verified_at` shown in the text | 100% |
| V5 | Every link opens (status 200-399) and goes to the intended page | 100% |
| V6 | Any "we tested" statement has a `test_record` | 100% |
| V7 | No citation, quote or number exists only in AI output | 100% |
| V8 | Conflicting sources handled per [06](06-source-registry-and-verification.md) 7.1 | Resolved or stated as "Sources differ" |

### 5.2 Editorial checklist (Gate B)

| # | Check | Pass rule |
| --- | --- | --- |
| E1 | Template required sections present | All |
| E2 | Opinions are labelled and match an approved evaluation | All |
| E3 | At least one limitation, who it is for and who it is not for | Present |
| E4 | No banned claims or hype words ([09](09-content-quality-standards.md)) | None |
| E5 | Affiliate or sponsor status recorded; disclosure text present when needed | Yes |
| E6 | Sponsorship did not change scores, order or limitations | Reviewer confirms |
| E7 | Tone and length within template limits | Yes |
| E8 | Audience tier is right (public vs premium) and premium-only material is not in a public post | Yes |
| E9 | Phase 1 consistency: no conflict with accepted ADRs or Phase 1 text | Yes |
| E10 | AI disclosure rule applied | Yes |

### 5.3 Pre-release check (Gate C)

1. Revision hash matches the approved hash.
2. Freshness: no claim in the text expires before publication; pricing `verified_at` is within 30 days.
3. All links re-checked within 24 hours.
4. Slot and audience tier are correct.
5. Disclosures present.

If any check fails, the item returns to `APPROVED` (unscheduled) or `NEEDS_REVISION`.

## 6. Rejection criteria

Reason codes: `OUT_OF_SCOPE`, `NOT_AVAILABLE`, `NOT_VERIFIABLE`, `LOW_QUALITY`, `UNSAFE_OR_DECEPTIVE` (scam, misleading, harmful), `DUPLICATE`, `CONFLICT_OF_INTEREST`, `LEGAL_RISK`, `NOT_USEFUL` (does not help a Phase 1 audience). A rejection needs a code and a one-sentence note. Rejected records are kept to prevent re-research of the same candidate.

## 7. Revision procedure

1. Reviewer sets `NEEDS_REVISION` with a numbered change list.
2. Editor addresses each item, notes how, and sets `DRAFT`.
3. A changed fact repeats verification of that claim; a changed opinion repeats the editorial checklist; unchanged parts keep prior sign-offs only if the diff is shown.
4. Each cycle writes a new `content_revision` (never overwrites).
5. Limit: after 3 cycles, the Owner decides to continue, reduce scope or reject.

## 8. Editorial ownership

- Every record has one `owner_account` (the Editor responsible). Reassignment is logged.
- The Approver of record is stored for each approval.
- A record without an active owner is shown in the weekly "orphan" list in [11](11-content-operations-and-calendar.md).

## 9. Audit history

Every state change, claim verification, approval, edit of a published item, suspension and rollback writes one `workflow_event` row (append-only):

| Field | Type | Example |
| --- | --- | --- |
| `event_id` | bigint | `10231` |
| `subject_type`, `subject_id` | enum, string | `CONTENT_ITEM`, `CI-0042` |
| `from_state`, `to_state` | enum | `EDITORIAL_REVIEW`, `APPROVED` |
| `actor_account` | string | `owner-1` |
| `actor_kind` | enum | `HUMAN`, `AI_ASSISTANT`, `SYSTEM` |
| `reason_code` | string, nullable | `null` |
| `note` | string | `Checklist 5.2 passed` |
| `revision_hash` | string | `sha256:...` |
| `occurred_at` | datetime (UTC) | `2026-11-30T12:00:00Z` |

Rules: no update or delete on this table; an AI assistant may not be the `actor_account` for `APPROVED`, `SCHEDULED`, `PUBLISHED`, `SUSPENDED` or `ARCHIVED`; every transition must appear in the allowed list in section 3 or the write is refused.

## 10. Emergency correction procedure

Trigger: a published item contains a wrong price, wrong claim, safety issue, undisclosed relationship, or broken or unsafe link.

| Step | Action | Target time (from detection) |
| --- | --- | --- |
| 1 | Approver sets `SUSPENDED` for the item or the affected claim; bot stops showing it | 2 hours |
| 2 | Write an incident note: what was wrong, how found, who saw it (channels, times) | 4 hours |
| 3 | Fix: re-verify the claim, correct the text in a new revision | 24 hours |
| 4 | Fast review: Gate A for changed claims, E-checks 4, 5, 6 | Before re-release |
| 5 | Publish a visible correction in the same channels: "Correction: ... (date)" stating what changed. No silent edits to a published message when a user could have acted on it | With the fix |
| 6 | Log the event; Owner decides if a policy or checklist change is needed | 7 days |

For a harmful link or a scam suspicion, step 1 happens immediately and the correction states that the link was removed.

## 11. Content rollback procedure

Rollback replaces the live version with an earlier approved revision.

1. Choose the target: the latest earlier revision that has `is_approved = true`.
2. Check that its facts are still fresh (Gate C freshness). If not, rollback is not allowed; use suspension.
3. The Approver performs `rollback`: a new revision is created that copies the target text, marked `rollback_of = <revision_id>`. History is never deleted.
4. For a channel post that cannot be edited by a bot (Telegram message edit limits), the old message is deleted or marked in a follow-up message following the correction rule in step 5 of section 10. Which Telegram operations the bot can use is deferred to the bot phase ([12](12-database-and-implementation-spec.md) section 13).
5. Write the `workflow_event` with `reason_code = ROLLBACK`.

## 12. Example (ILLUSTRATIVE): a Tool Discovery post moves through the pipeline

| Time (UTC) | Event | Actor | State change |
| --- | --- | --- | --- |
| Wed 06:00 | Candidate "QuickCaption" found | AI Assistant | (new) `DISCOVERED` |
| Wed 06:30 | Accepted for research | Researcher | `RESEARCHING` |
| Wed 07:30 | Sources and proposed claims added by AI, all `PROPOSED` | AI Assistant | no change |
| Thu 09:00 | Draft written from the Tool Discovery template | Editor | `DRAFT` |
| Fri 10:00 | Claims checked at the source; 1 claim `UNKNOWN` (API) | Verifier | `VERIFICATION` |
| Fri 11:00 | Gate A passed | Verifier | `EDITORIAL_REVIEW` |
| Sat 12:00 | Checklist 5.2 passed | Approver | `APPROVED` |
| Sat 12:05 | Scheduled for Monday 08:00 slot | Approver | `SCHEDULED` |
| Mon 08:00 | Pre-release check passed, published with hash check | Scheduler (human-scheduled) | `PUBLISHED` |
