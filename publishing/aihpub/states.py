"""Publication lifecycle state machine. Enforced in the backend service layer (never in UI or callback data), per the
Phase 6 brief section 4.2. The Phase 2 editorial lifecycle is preserved: these states extend it for publishing only;
existing research editorial_status values are untouched."""


class PublishingError(Exception):
    pass


STATES = ("DRAFT_UNPUBLISHED", "EDITORIAL_REVIEW", "APPROVED", "SCHEDULED", "QUEUED", "PUBLISHING",
          "PUBLISHED", "PUBLISH_FAILED", "CANCELLED", "ARCHIVED")

TRANSITIONS = {
    "DRAFT_UNPUBLISHED": {"EDITORIAL_REVIEW", "CANCELLED", "ARCHIVED"},
    "EDITORIAL_REVIEW": {"APPROVED", "DRAFT_UNPUBLISHED", "CANCELLED", "ARCHIVED"},
    "APPROVED": {"SCHEDULED", "QUEUED", "EDITORIAL_REVIEW", "CANCELLED", "ARCHIVED"},
    "SCHEDULED": {"QUEUED", "APPROVED", "CANCELLED", "ARCHIVED"},
    "QUEUED": {"PUBLISHING", "SCHEDULED", "CANCELLED"},
    "PUBLISHING": {"PUBLISHED", "PUBLISH_FAILED", "QUEUED"},
    "PUBLISH_FAILED": {"QUEUED", "CANCELLED", "ARCHIVED"},
    "PUBLISHED": {"ARCHIVED"},
    "CANCELLED": {"ARCHIVED"},
    "ARCHIVED": set(),
}

CONTENT_TYPES = ("TOOL_DISCOVERY", "PRACTICAL_WORKFLOW", "TOOL_COMPARISON", "AI_PRODUCT_UPDATE",
                 "FREE_RESOURCE", "TUTORIAL", "WEEKLY_DIGEST", "PREMIUM_RESEARCH_BRIEF")

AUDIENCES = ("PUBLIC", "PREMIUM")

APPROVAL_STATES = ("NONE", "PENDING", "APPROVED", "INVALIDATED", "REVOKED")

TARGET_STATES = ("PENDING", "SENDING", "SENT", "UNCERTAIN", "FAILED", "SKIPPED")

JOB_STATES = ("QUEUED", "RUNNING", "DONE", "FAILED", "CANCELLED", "UNCERTAIN")


def check_transition(old, new):
    if new not in TRANSITIONS.get(old, ()):
        raise PublishingError(f"illegal publication transition {old} -> {new}")
