# 09 Entity relationship diagram

Generated from the declared foreign keys (`PRAGMA foreign_key_list`). Only relationships declared in DDL are drawn. Relationships that exist by convention only (for example `claim.tool_id` to `tool` where no FK is declared, or billing `user_id` to `bot_user`) are listed in the second table and are NOT enforced by the database. Mermaid syntax was not rendered or visually checked in Phase 10 (NOT VERIFIED visually).

```mermaid
erDiagram
    admin_account ||--o{ admin_note : "author_id"
    admin_account ||--o{ admin_role_history : "admin_id"
    admin_account ||--o{ admin_session : "admin_id"
    billing_membership ||--o{ billing_access_provisioning : "membership_id"
    billing_plan ||--o{ billing_membership : "plan_id"
    billing_plan ||--o{ billing_payment : "plan_id"
    billing_payment ||--o{ billing_refund : "payment_id"
    bot_user ||--o{ bot_pref : "user_id"
    bot_user ||--o{ bot_pref_category : "user_id"
    claim ||--o{ claim : "supersedes_id"
    source ||--o{ claim : "source_id"
    tool ||--o{ claim : "tool_id"
    claim ||--o{ claim_evidence : "claim_id"
    evidence ||--o{ claim_evidence : "evidence_id"
    claim ||--o{ draft_claim_use : "claim_id"
    draft_version ||--o{ draft_claim_use : "draft_id"
    tool ||--o{ draft_version : "tool_id"
    source ||--o{ evidence : "source_id"
    research_session ||--o{ extraction_result : "session_id"
    source ||--o{ extraction_result : "source_id"
    claim ||--o{ pricing_plan : "claim_id"
    tool ||--o{ pricing_plan : "tool_id"
    pub_publication ||--o{ pub_approval : "publication_id"
    pub_publication ||--o{ pub_correction : "publication_id"
    pub_publication ||--o{ pub_history : "publication_id"
    pub_publication ||--o{ pub_job : "publication_id"
    pub_publication ||--o{ pub_target : "publication_id"
    tool ||--o{ research_session : "tool_id"
    tool ||--o{ source : "tool_id"
    claim ||--o{ verification_event : "claim_id"
    tool ||--o{ workflow_step : "tool_id"
    workflow ||--o{ workflow_step : "workflow_id"
    tool ||--o{ workflow_tool : "tool_id"
    workflow ||--o{ workflow_tool : "workflow_id"
```

## Tables with no declared foreign key

- `admin_alert`
- `admin_audit`
- `admin_heartbeat`
- `admin_login_attempt`
- `admin_meta`
- `audit_event`
- `billing_audit_event`
- `billing_entitlement`
- `billing_outbox`
- `bot_event`
- `bot_meta`
- `candidate`
- `counters`
- `premium_preview`
- `research_log`
- `resource`
- `sqlite_sequence`
