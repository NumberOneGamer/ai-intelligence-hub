# 07 Publication state machine

States: DRAFT_UNPUBLISHED, EDITORIAL_REVIEW, APPROVED, SCHEDULED, QUEUED, PUBLISHING, PUBLISHED, PUBLISH_FAILED,
CANCELLED, ARCHIVED. Enforced in `PublishingService` (backend), with the map in `aihpub.states.TRANSITIONS`:

```
DRAFT_UNPUBLISHED -> EDITORIAL_REVIEW | CANCELLED | ARCHIVED
EDITORIAL_REVIEW  -> APPROVED | DRAFT_UNPUBLISHED | CANCELLED | ARCHIVED
APPROVED          -> SCHEDULED | QUEUED | EDITORIAL_REVIEW | CANCELLED | ARCHIVED
SCHEDULED         -> QUEUED | APPROVED | CANCELLED | ARCHIVED
QUEUED            -> PUBLISHING | SCHEDULED | CANCELLED
PUBLISHING        -> PUBLISHED | PUBLISH_FAILED | QUEUED
PUBLISH_FAILED    -> QUEUED | CANCELLED | ARCHIVED
PUBLISHED         -> ARCHIVED
CANCELLED         -> ARCHIVED
ARCHIVED          -> (terminal)
```

Rules:
- Only a human admin approval moves content to APPROVED; AI actors are rejected (PermissionError).
- PUBLISHED requires every target SENT. A partial multi-channel result is PUBLISH_FAILED with per-target truth.
- Edit of a published item is only possible through the correction workflow (new version, approvals invalidated).
- The Phase 2 editorial lifecycle (`editorial_status` on research records) is untouched; this machine extends it for
  the publishing step only, and compatibility is preserved.
- Worker-side guards: a job whose approval no longer matches (version, live body hash, audience) is CANCELLED and
  the publication returns to EDITORIAL_REVIEW.
```
pub_job lifecycle: QUEUED --claim--> RUNNING --> DONE | QUEUED (retry) | FAILED | UNCERTAIN | CANCELLED
                   interrupted RUNNING --recover_interrupted--> QUEUED
```
