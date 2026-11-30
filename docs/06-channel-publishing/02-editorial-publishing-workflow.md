# 02 Editorial publishing workflow

Stages (brief section 6), each enforced in the backend service:

1. **Research record selection** - subjects reference Phase 3 tool records and/or Phase 4 workflow records by id.
2. **Evidence validation** - `eligibility.evaluate` runs at approval time (not only at drafting).
3. **Drafting/generation** - `create_draft`; AI actors (`ai_assistant`) may draft. Template scaffolds exist per
   content type; every body passes quality checks before it can even be stored.
4. **Human editing** - `edit` bumps `content_version`, recomputes the body hash, invalidates all ACTIVE approvals
   and cancels pending jobs. A material change always requires a fresh review.
5. **Quality review** - `templates.body_issues`: required sections, length, control characters, internal markers,
   token-shaped strings, invite links, Premium channel id exposure.
6. **Audience assignment** - explicit PUBLIC or PREMIUM; missing/invalid blocks, never defaults to PUBLIC.
7. **Approval** - `approve(reviewer_id, ...)`: reviewer must be a human id on the admin allowlist; re-runs
   eligibility and quality; records reviewer, timestamp, audience, approved version, body hash, evidence references,
   quality results and notes in `pub_approval`.
8. **Scheduling** - `schedule`/`enqueue_now`: creates the dedupe-keyed job and the channel targets.
9. **Publishing** - the worker claims the job atomically, verifies the approval still matches the live content
   (version + recomputed body hash + audience), and sends each target independently.
10. **Post-publication verification** - targets store the Telegram message id and timestamp; uncertain outcomes are
    reconciled by an operator (`resolve_uncertain`).
11. **Maintenance and correction** - `corrections.py`; see document 09.

The human editor remains responsible for accuracy, relevance, source quality, claims, pricing and licensing
accuracy, disclosure wording, tone and audience. AI assistance stops at drafting.

```
DRAFT_UNPUBLISHED --submit--> EDITORIAL_REVIEW --approve(human admin)--> APPROVED
      ^                            |                                    |
      |  edit (version+1,          | reject/revise                      +--schedule--> SCHEDULED --due--> QUEUED
      +--approval invalidated)-----+                                    +--enqueue--> QUEUED --worker--> PUBLISHING
                                                                                          |       --> PUBLISHED
                                                                              cancel <-- any pre-publish state
```

Gate rule: nothing is published because an AI generated it or because it exists in the database. Only content with
passing evidence checks AND a recorded human approval enters the queue.
