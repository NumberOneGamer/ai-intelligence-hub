# 12 - Database and Implementation Specification

Status: Phase 2 draft v1.0 | Depends on: [01](01-content-architecture.md) to [11](11-content-operations-and-calendar.md), [ADR 0004](../decisions/0004-postgresql-persistence-recommendation.md) | Used by: Phase 3 (not started)

This is a **specification**. SQL in this document is documentation of intended structure. It is not a migration, it has not been executed against a database in Phase 2 (see validation notes in [PHASE-2-REPORT.md](PHASE-2-REPORT.md)), and no database is built in Phase 2.

## 1. Persistence approach and trade-offs

Phase 1 section 12 lists "self-hosted PostgreSQL" in the budget and "Redis if required". No ADR selects a database or framework. This document recommends PostgreSQL as an input to the ADR in [0004](../decisions/0004-postgresql-persistence-recommendation.md) (Proposed). Application framework, language and hosting are **not** selected here (deferred D-1, D-2).

| Option | For | Against | Verdict |
| --- | --- | --- | --- |
| **PostgreSQL** (recommended) | Matches Phase 1 budget line; relational integrity for claims, sources and workflows; `jsonb` for flexible sub-objects; check constraints; partial and unique indexes; built-in text search; transactional audit writes | Needs a server and backups, which the $5-10/month budget must cover | Recommended |
| SQLite | Zero server, simple backups | Weaker concurrency if a bot and a dashboard write together; no row-level controls; Phase 1 already names PostgreSQL | Acceptable for a first prototype only |
| Spreadsheet or Notion/Airtable | Very quick to start | Cannot enforce the constraints in this spec; weak audit; vendor lock-in; API limits | Not recommended for the system of record |
| Document store (MongoDB etc.) | Flexible schema | The model is relational (many-to-many, FKs, audit); integrity would move into app code | Not recommended |
| Search engine / Redis / queue | Speed, caching | Not needed for tens of tools and a few hundred posts; extra cost and operations | Deferred; add only on triggers in section 12 |

Redis is not required by Phase 2.

## 2. Conventions

- Identifiers are text primary keys in the format of [01](01-content-architecture.md) section 9, generated from per-entity sequences by a function (deferred implementation). Regex checks are part of the schema.
- Enumerations are `text` columns with `CHECK (... IN (...))`, which are easier to migrate than native enum types. Allowed values equal the enums in documents 02 to 07.
- Timestamps are `timestamptz` in UTC. Dates are `date`.
- Tri-state values (`true`, `false`, `UNKNOWN` in [02](02-tool-data-model.md)) are stored as `text` with values `'YES'`, `'NO'`, `'UNKNOWN'`.
- Every table has `created_at`; mutable tables have `updated_at`.
- No hard deletes for domain data: `archived_at` is the soft delete marker. Application roles have no `DELETE` privilege on domain tables. Append-only tables (`workflow_event`, `content_revision`, `claim` history, `evaluation`) also have no `UPDATE` privilege except the status columns listed in section 8.

## 3. Entity relationship diagram

```mermaid
erDiagram
    editor_account ||--o{ tool : owns
    category ||--o{ category : parent_of
    category ||--o{ tool : primary
    tool ||--o{ tool_category : secondary
    category ||--o{ tool_category : links
    tool ||--o{ tool_tag : tagged
    tag ||--o{ tool_tag : links
    tool ||--o{ pricing_plan : has
    tool ||--o{ claim : subject
    workflow ||--o{ claim : subject
    source ||--o{ claim : supports
    claim ||--o| claim : supersedes
    tool ||--o{ test_record : tested
    workflow ||--o{ test_record : tested
    tool ||--o{ evaluation : rated
    evaluation ||--|{ evaluation_score : has
    test_record ||--o{ evaluation_score : evidence
    workflow ||--|{ workflow_step : has
    workflow ||--|{ workflow_tool : uses
    tool ||--o{ workflow_tool : used_by
    content_item ||--|{ content_revision : versions
    content_item ||--o{ content_subject : about
    content_item ||--o{ disclosure : declares
    content_item ||--o{ content_metric : measured
    calendar_slot ||--o| content_item : holds
    workflow_event }o--|| editor_account : actor
```

## 4. Tables (PostgreSQL, specification)

### 4.1 Accounts and taxonomy

```sql
CREATE TABLE editor_account (
  account_id   text PRIMARY KEY CHECK (account_id ~ '^[a-z0-9-]{3,40}$'),
  display_name text NOT NULL,
  kind         text NOT NULL CHECK (kind IN ('HUMAN','AI_ASSISTANT','SYSTEM')),
  roles        text[] NOT NULL CHECK (roles <@ ARRAY['RESEARCHER','EDITOR','VERIFIER','APPROVER','OWNER']),
  is_active    boolean NOT NULL DEFAULT true,
  created_at   timestamptz NOT NULL DEFAULT now(),
  CHECK (kind <> 'AI_ASSISTANT' OR roles <@ ARRAY['RESEARCHER']),
  CHECK (kind <> 'SYSTEM' OR cardinality(roles) = 0)
);

CREATE TABLE category (
  slug          text PRIMARY KEY CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  level         smallint NOT NULL CHECK (level IN (1,2)),
  parent_slug   text REFERENCES category(slug),
  label         text NOT NULL,
  scope_note    text NOT NULL,
  is_deprecated boolean NOT NULL DEFAULT false,
  replaced_by   text REFERENCES category(slug),
  created_at    timestamptz NOT NULL DEFAULT now(),
  CHECK ((level = 1 AND parent_slug IS NULL) OR (level = 2 AND parent_slug IS NOT NULL))
);

CREATE TABLE tag (
  tag_key       text PRIMARY KEY CHECK (tag_key ~ '^(use|feature|workflow):[a-z0-9]+(-[a-z0-9]+)*$'),
  namespace     text NOT NULL CHECK (namespace IN ('use','feature','workflow')),
  label         text NOT NULL,
  is_deprecated boolean NOT NULL DEFAULT false,
  created_at    timestamptz NOT NULL DEFAULT now(),
  CHECK (split_part(tag_key, ':', 1) = namespace)
);
```

### 4.2 Tools, plans, claims, sources, tests

```sql
CREATE TABLE tool (
  tool_id                      text PRIMARY KEY CHECK (tool_id ~ '^TL-[0-9]{4,6}$'),
  name                         text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 80),
  slug                         text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$' AND char_length(slug) BETWEEN 2 AND 60),
  description                  text NOT NULL CHECK (char_length(description) BETWEEN 60 AND 280),
  official_website_url         text NOT NULL CHECK (official_website_url ~ '^https://'),
  developer_name               text NOT NULL,
  is_illustrative              boolean NOT NULL DEFAULT false,
  primary_category             text NOT NULL REFERENCES category(slug),
  subcategory                  text REFERENCES category(slug),
  product_type                 text NOT NULL CHECK (product_type IN ('WEB_APP','DESKTOP_APP','MOBILE_APP','BROWSER_EXTENSION','API_SERVICE','CLI_TOOL','MODEL_OR_LIBRARY','PLUGIN_OR_INTEGRATION','AGENT_PLATFORM')),
  supported_platforms          text[] NOT NULL CHECK (supported_platforms <@ ARRAY['WEB','WINDOWS','MACOS','LINUX','IOS','ANDROID','CHROME_EXTENSION','API','SELF_HOSTED'] AND cardinality(supported_platforms) BETWEEN 1 AND 8),
  target_audiences             text[] NOT NULL CHECK (target_audiences <@ ARRAY['FREELANCER','SOLOPRENEUR','CREATOR','DEVELOPER','GENERAL'] AND cardinality(target_audiences) BETWEEN 1 AND 4),
  main_use_cases               jsonb NOT NULL DEFAULT '[]',
  key_features                 jsonb NOT NULL DEFAULT '[]',
  limitations                  jsonb NOT NULL DEFAULT '[]',
  integrations                 jsonb NOT NULL DEFAULT '[]',
  supported_languages          text[],
  launch_date                  date CHECK (launch_date <= current_date),
  launch_date_precision        text CHECK (launch_date_precision IN ('DAY','MONTH')),
  last_significant_update_date date,
  availability_status          text NOT NULL CHECK (availability_status IN ('GENERALLY_AVAILABLE','BETA','WAITLIST','REGION_LIMITED','DEPRECATED','SHUT_DOWN','UNKNOWN')),
  availability_notes           text,
  pricing_model                text NOT NULL CHECK (pricing_model IN ('FREE','FREEMIUM','FREE_TRIAL_THEN_PAID','PAID_SUBSCRIPTION','PAID_ONE_TIME','USAGE_BASED','OPEN_SOURCE_FREE','OPEN_SOURCE_WITH_PAID_HOSTING','CONTACT_SALES')),
  free_plan_available          text NOT NULL CHECK (free_plan_available IN ('YES','NO','UNKNOWN')),
  free_plan_limitations        text[],
  trial_available              text NOT NULL CHECK (trial_available IN ('YES','NO','UNKNOWN')),
  trial_details                jsonb,
  paid_plan_info               text,
  pricing_verified_at          timestamptz,
  open_source_status           text NOT NULL CHECK (open_source_status IN ('PROPRIETARY','OPEN_SOURCE','OPEN_WEIGHTS','SOURCE_AVAILABLE','UNKNOWN')),
  licence_spdx                 text,
  repository_url               text,
  api_availability             text NOT NULL CHECK (api_availability IN ('PUBLIC_API','PAID_API_ONLY','WAITLIST','NONE','UNKNOWN')),
  privacy_notes                jsonb,
  commercial_use_notes         jsonb,
  research_status              text NOT NULL CHECK (research_status IN ('NOT_STARTED','IN_PROGRESS','COMPLETE','BLOCKED')),
  verification_status          text NOT NULL CHECK (verification_status IN ('UNVERIFIED','PARTIALLY_VERIFIED','VERIFIED','EXPIRED','DISPUTED')),
  last_verified_at             timestamptz,
  next_review_at               timestamptz,
  editorial_status             text NOT NULL CHECK (editorial_status IN ('DISCOVERED','RESEARCHING','DRAFT','VERIFICATION','EDITORIAL_REVIEW','APPROVED','SCHEDULED','PUBLISHED','REJECTED','NEEDS_REVISION','ARCHIVED','OUTDATED','SUSPENDED')),
  editor_summary               text CHECK (editor_summary IS NULL OR char_length(editor_summary) BETWEEN 80 AND 600),
  best_for                     text[],
  not_ideal_for                text[],
  latest_evaluation_id         text,  -- FK added after evaluation table (circular reference)
  affiliate_status             text NOT NULL DEFAULT 'NONE' CHECK (affiliate_status IN ('NONE','AFFILIATE','SPONSORED','PARTNER')),
  owner_account                text REFERENCES editor_account(account_id),
  created_at                   timestamptz NOT NULL DEFAULT now(),
  updated_at                   timestamptz NOT NULL DEFAULT now(),
  archived_at                  timestamptz,
  CHECK (open_source_status <> 'OPEN_SOURCE' OR (licence_spdx IS NOT NULL AND repository_url IS NOT NULL)),
  CHECK (free_plan_available <> 'YES' OR free_plan_limitations IS NOT NULL),
  CHECK (trial_available <> 'YES' OR trial_details IS NOT NULL),
  CHECK (availability_status NOT IN ('REGION_LIMITED','BETA','WAITLIST') OR availability_notes IS NOT NULL),
  CHECK (NOT (is_illustrative AND editorial_status IN ('APPROVED','SCHEDULED','PUBLISHED'))),
  CHECK ((editorial_status = 'ARCHIVED') = (archived_at IS NOT NULL)),
  CHECK (editorial_status <> 'PUBLISHED' OR (verification_status = 'VERIFIED' AND pricing_verified_at IS NOT NULL AND latest_evaluation_id IS NOT NULL)),
  CHECK (updated_at >= created_at)
);
CREATE INDEX tool_status_idx      ON tool (editorial_status) WHERE archived_at IS NULL;
CREATE INDEX tool_category_idx    ON tool (primary_category, editorial_status);
CREATE INDEX tool_review_idx      ON tool (next_review_at) WHERE editorial_status IN ('PUBLISHED','APPROVED');
CREATE INDEX tool_search_idx      ON tool USING gin (to_tsvector('english', name || ' ' || description));

CREATE TABLE tool_slug_history (
  slug text PRIMARY KEY, tool_id text NOT NULL REFERENCES tool(tool_id), retired_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE tool_category (          -- secondary categories, max 2 per tool
  tool_id text NOT NULL REFERENCES tool(tool_id),
  category_slug text NOT NULL REFERENCES category(slug),
  PRIMARY KEY (tool_id, category_slug)
);

CREATE TABLE tool_tag (               -- max 8 per tool
  tool_id text NOT NULL REFERENCES tool(tool_id),
  tag_key text NOT NULL REFERENCES tag(tag_key),
  PRIMARY KEY (tool_id, tag_key)
);

CREATE TABLE pricing_plan (
  plan_id        text PRIMARY KEY CHECK (plan_id ~ '^PLN-[0-9]{6}$'),
  tool_id        text NOT NULL REFERENCES tool(tool_id),
  plan_name      text NOT NULL CHECK (char_length(plan_name) BETWEEN 1 AND 60),
  plan_type      text NOT NULL CHECK (plan_type IN ('FREE','TRIAL','PAID','USAGE','CUSTOM')),
  price_amount   numeric(10,2) CHECK (price_amount IS NULL OR price_amount >= 0),
  price_currency char(3),
  billing_period text CHECK (billing_period IN ('MONTH','YEAR','ONE_TIME','USAGE','NONE')),
  amount_status  text NOT NULL CHECK (amount_status IN ('VERIFIED','NOT_PUBLISHED','PLACEHOLDER')),
  limits         jsonb,
  claim_id       text,               -- FK added after claim table
  verified_at    timestamptz,
  valid_until    date,
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tool_id, plan_name),
  CHECK (price_amount IS NULL OR price_currency IS NOT NULL),
  CHECK (amount_status <> 'VERIFIED' OR (claim_id IS NOT NULL AND verified_at IS NOT NULL))
);

CREATE TABLE source (
  source_id            text PRIMARY KEY CHECK (source_id ~ '^SRC-[0-9]{4,6}$'),
  related_type         text NOT NULL CHECK (related_type IN ('TOOL','WORKFLOW','CONTENT_ITEM','GENERAL')),
  related_id           text,
  url                  text,
  source_type          text NOT NULL CHECK (source_type IN ('OFFICIAL_WEBSITE','OFFICIAL_DOCS','OFFICIAL_PRICING','OFFICIAL_CHANGELOG','OFFICIAL_ANNOUNCEMENT','OFFICIAL_LEGAL','INDEPENDENT_REVIEW','DIRECT_TEST','COMMUNITY_FEEDBACK','AI_GENERATED_NOTE')),
  publisher            text NOT NULL,
  accessed_at          timestamptz NOT NULL,
  published_at         date,
  information_supported text[] NOT NULL,
  reliability          text NOT NULL CHECK (reliability IN ('R1','R2','R3','R4','R5')),
  verification_status  text NOT NULL CHECK (verification_status IN ('UNCHECKED','CHECKED','BROKEN','INACCESSIBLE','OUTDATED')),
  archive_ref          text,
  content_hash         text,
  notes                text CHECK (notes IS NULL OR char_length(notes) <= 500),
  created_at           timestamptz NOT NULL DEFAULT now(),
  updated_at           timestamptz NOT NULL DEFAULT now(),
  CHECK (related_type = 'GENERAL' OR related_id IS NOT NULL),
  CHECK (source_type IN ('DIRECT_TEST','AI_GENERATED_NOTE') OR url IS NOT NULL),
  CHECK (source_type NOT IN ('OFFICIAL_PRICING','OFFICIAL_LEGAL') OR archive_ref IS NOT NULL),
  CHECK (source_type <> 'AI_GENERATED_NOTE' OR reliability = 'R5')
);
CREATE INDEX source_related_idx ON source (related_type, related_id);

CREATE TABLE claim (
  claim_id      text PRIMARY KEY CHECK (claim_id ~ '^CLM-[0-9]{6}$'),
  subject_type  text NOT NULL CHECK (subject_type IN ('TOOL','WORKFLOW')),
  subject_id    text NOT NULL,
  field_path    text NOT NULL,
  statement     text NOT NULL CHECK (char_length(statement) BETWEEN 10 AND 300),
  value_json    jsonb NOT NULL,
  source_id     text NOT NULL REFERENCES source(source_id),
  evidence_level text NOT NULL CHECK (evidence_level IN ('E1','E2','E3')),
  state         text NOT NULL CHECK (state IN ('PROPOSED','VERIFIED','UNKNOWN','DISPUTED','EXPIRED','SUPERSEDED')),
  proposed_by   text NOT NULL REFERENCES editor_account(account_id),
  verified_by   text REFERENCES editor_account(account_id),
  verified_at   timestamptz,
  expires_at    timestamptz,
  supersedes_id text REFERENCES claim(claim_id),
  created_at    timestamptz NOT NULL DEFAULT now(),
  CHECK (state NOT IN ('VERIFIED','EXPIRED','SUPERSEDED') OR (verified_by IS NOT NULL AND verified_at IS NOT NULL AND expires_at IS NOT NULL)),
  CHECK (expires_at IS NULL OR expires_at > verified_at)
);
CREATE INDEX claim_subject_idx ON claim (subject_type, subject_id, field_path, state);
CREATE INDEX claim_expiry_idx  ON claim (expires_at) WHERE state = 'VERIFIED';
CREATE UNIQUE INDEX claim_one_verified_idx ON claim (subject_type, subject_id, field_path) WHERE state = 'VERIFIED';

ALTER TABLE pricing_plan ADD FOREIGN KEY (claim_id) REFERENCES claim(claim_id);

CREATE TABLE test_record (
  test_id       text PRIMARY KEY CHECK (test_id ~ '^TST-[0-9]{4,6}$'),
  subject_type  text NOT NULL CHECK (subject_type IN ('TOOL','WORKFLOW')),
  subject_id    text NOT NULL,
  tester        text NOT NULL REFERENCES editor_account(account_id),
  tested_at     timestamptz NOT NULL,
  plan_tested   text NOT NULL,
  product_version_or_date text NOT NULL,
  protocol_id   text NOT NULL,
  inputs_summary text NOT NULL,
  results       jsonb NOT NULL,
  notes         text,
  evidence_files text[],
  created_at    timestamptz NOT NULL DEFAULT now()
);
-- Enforced by trigger (spec): tester must belong to an account with kind = 'HUMAN'.
```

Note on `claim_one_verified_idx`: it enforces that a field has at most one `VERIFIED` claim at a time. Because corroboration uses extra claim rows for the same field ([06](06-source-registry-and-verification.md) section 3), the second source is stored as a `PROPOSED` or `SUPERSEDED` row or as an additional `field_path` suffix such as `pricing_details.PLN-000012#2`. This detail is flagged as an open design risk (R-6 in the report); it is simple to relax by dropping the index.

### 4.3 Evaluations

```sql
CREATE TABLE rating_weights (
  weights_version text NOT NULL,
  profile         text NOT NULL CHECK (profile IN ('DEFAULT','GENERATIVE_MEDIA','CODING','RESEARCH')),
  dimension_code  text NOT NULL CHECK (dimension_code IN ('OQ','EU','FD','RL','VM','FT','WP','IC','PT')),
  weight          smallint NOT NULL CHECK (weight BETWEEN 0 AND 100),
  PRIMARY KEY (weights_version, profile, dimension_code)
);
-- Spec check (deferred trigger): sum(weight) = 100 for each (weights_version, profile).

CREATE TABLE evaluation (
  evaluation_id   text PRIMARY KEY CHECK (evaluation_id ~ '^EV-[0-9]{4,6}$'),
  tool_id         text NOT NULL REFERENCES tool(tool_id),
  weights_version text NOT NULL,
  weights_profile text NOT NULL,
  test_protocol   text NOT NULL,
  overall_score   numeric(2,1) CHECK (overall_score IS NULL OR overall_score BETWEEN 1.0 AND 5.0),
  coverage        numeric(3,2) NOT NULL CHECK (coverage BETWEEN 0 AND 1),
  confidence      text NOT NULL CHECK (confidence IN ('HIGH','MEDIUM','LOW','NONE')),
  conflict_of_interest text NOT NULL,
  evaluator       text NOT NULL REFERENCES editor_account(account_id),
  reviewer        text REFERENCES editor_account(account_id),
  evaluated_at    timestamptz NOT NULL,
  status          text NOT NULL CHECK (status IN ('DRAFT','APPROVED','UNDER_REVIEW','SUPERSEDED')),
  supersedes_id   text REFERENCES evaluation(evaluation_id),
  created_at      timestamptz NOT NULL DEFAULT now(),
  CHECK ((overall_score IS NULL) = (confidence = 'NONE')),
  CHECK (coverage >= 0.70 OR overall_score IS NULL)
);
ALTER TABLE tool ADD FOREIGN KEY (latest_evaluation_id) REFERENCES evaluation(evaluation_id);

CREATE TABLE evaluation_score (
  evaluation_id  text NOT NULL REFERENCES evaluation(evaluation_id),
  dimension_code text NOT NULL CHECK (dimension_code IN ('OQ','EU','FD','RL','VM','FT','WP','IC','PT')),
  state          text NOT NULL CHECK (state IN ('RATED','NOT_RATED','NA')),
  score          numeric(2,1) CHECK (score IS NULL OR (score BETWEEN 1.0 AND 5.0 AND (score * 2) = round(score * 2))),
  evidence_level text CHECK (evidence_level IN ('E1','E2','E3')),
  claim_ids      text[],
  test_id        text REFERENCES test_record(test_id),
  rationale      text,
  PRIMARY KEY (evaluation_id, dimension_code),
  CHECK ((state = 'RATED') = (score IS NOT NULL)),
  CHECK (state <> 'RATED' OR (evidence_level IS NOT NULL AND rationale IS NOT NULL)),
  CHECK (dimension_code IN ('FT','IC') OR state <> 'NA')
);
```

### 4.4 Workflows

```sql
CREATE TABLE workflow (
  workflow_id        text PRIMARY KEY CHECK (workflow_id ~ '^WF-[0-9]{4,6}$'),
  title              text NOT NULL CHECK (char_length(title) BETWEEN 10 AND 90),
  slug               text NOT NULL UNIQUE,
  summary            text NOT NULL CHECK (char_length(summary) BETWEEN 60 AND 240),
  problem_solved     text NOT NULL,
  target_audiences   text[] NOT NULL CHECK (target_audiences <@ ARRAY['FREELANCER','SOLOPRENEUR','CREATOR','DEVELOPER','GENERAL'] AND cardinality(target_audiences) BETWEEN 1 AND 3),
  primary_category   text NOT NULL REFERENCES category(slug),
  difficulty         text NOT NULL CHECK (difficulty IN ('BEGINNER','INTERMEDIATE','ADVANCED')),
  expected_outcome   text NOT NULL,
  required_accounts  jsonb NOT NULL DEFAULT '[]',
  inputs             jsonb NOT NULL,
  outputs            jsonb NOT NULL,
  example_prompts    jsonb,
  est_minutes_min    integer NOT NULL CHECK (est_minutes_min BETWEEN 1 AND 480),
  est_minutes_max    integer NOT NULL CHECK (est_minutes_max BETWEEN 1 AND 480),
  est_basis          text NOT NULL CHECK (est_basis IN ('EDITOR_TEST_RUN','ESTIMATE')),
  cost_status        text NOT NULL CHECK (cost_status IN ('FREE_POSSIBLE','PAID_REQUIRED','UNKNOWN')),
  cost_notes         text,
  limitations        jsonb NOT NULL,
  alternatives       jsonb,
  test_record_id     text REFERENCES test_record(test_id),
  research_status    text NOT NULL CHECK (research_status IN ('NOT_STARTED','IN_PROGRESS','COMPLETE','BLOCKED')),
  verification_status text NOT NULL CHECK (verification_status IN ('UNVERIFIED','PARTIALLY_VERIFIED','VERIFIED','EXPIRED','DISPUTED')),
  last_verified_at   timestamptz,
  next_review_at     timestamptz,
  editorial_status   text NOT NULL CHECK (editorial_status IN ('DISCOVERED','RESEARCHING','DRAFT','VERIFICATION','EDITORIAL_REVIEW','APPROVED','SCHEDULED','PUBLISHED','REJECTED','NEEDS_REVISION','ARCHIVED','OUTDATED','SUSPENDED')),
  is_illustrative    boolean NOT NULL DEFAULT false,
  owner_account      text REFERENCES editor_account(account_id),
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now(),
  archived_at        timestamptz,
  CHECK (est_minutes_min <= est_minutes_max),
  CHECK (est_basis <> 'EDITOR_TEST_RUN' OR test_record_id IS NOT NULL),
  CHECK (NOT (is_illustrative AND editorial_status IN ('APPROVED','SCHEDULED','PUBLISHED'))),
  CHECK ((editorial_status = 'ARCHIVED') = (archived_at IS NOT NULL))
);

CREATE TABLE workflow_step (
  step_id        text PRIMARY KEY CHECK (step_id ~ '^WFS-[0-9]{6}$'),
  workflow_id    text NOT NULL REFERENCES workflow(workflow_id),
  position       smallint NOT NULL CHECK (position >= 1),
  title          text NOT NULL CHECK (char_length(title) BETWEEN 5 AND 80),
  instruction    text NOT NULL CHECK (char_length(instruction) BETWEEN 20 AND 800),
  tool_id        text REFERENCES tool(tool_id),
  expected_result text NOT NULL,
  check_note     text,
  human_review_required boolean NOT NULL,
  estimated_minutes smallint CHECK (estimated_minutes BETWEEN 1 AND 240),
  UNIQUE (workflow_id, position)
);

CREATE TABLE workflow_tool (
  workflow_id text NOT NULL REFERENCES workflow(workflow_id),
  tool_id     text NOT NULL REFERENCES tool(tool_id),
  role        text NOT NULL CHECK (role IN ('REQUIRED','OPTIONAL','ALTERNATIVE')),
  used_in_steps smallint[] NOT NULL,
  minimum_plan_type text NOT NULL CHECK (minimum_plan_type IN ('NONE','FREE','TRIAL','PAID')),
  tested_version_note text,
  PRIMARY KEY (workflow_id, tool_id)
);
CREATE INDEX workflow_tool_tool_idx ON workflow_tool (tool_id);
```

### 4.5 Content, calendar, audit

```sql
CREATE TABLE calendar_slot (
  slot_id      text PRIMARY KEY CHECK (slot_id ~ '^SL-[0-9]{8}-(PUBLIC|PREMIUM)$'),   -- SL-YYYYMMDD-TIER
  slot_date    date NOT NULL,
  audience_tier text NOT NULL CHECK (audience_tier IN ('PUBLIC','PREMIUM')),
  planned_template smallint CHECK (planned_template BETWEEN 1 AND 11),
  status       text NOT NULL CHECK (status IN ('PLANNED','FILLED','SKIPPED','MISSED')),
  reason_code  text,
  publish_at   timestamptz,
  UNIQUE (slot_date, audience_tier),
  CHECK (status NOT IN ('SKIPPED','MISSED') OR reason_code IS NOT NULL)
);

CREATE TABLE content_item (
  content_id   text PRIMARY KEY CHECK (content_id ~ '^CI-[0-9]{4,6}$'),
  template_no  smallint NOT NULL CHECK (template_no BETWEEN 1 AND 11),
  audience_tier text NOT NULL CHECK (audience_tier IN ('PUBLIC','PREMIUM')),
  title        text NOT NULL,
  editorial_status text NOT NULL CHECK (editorial_status IN ('DISCOVERED','RESEARCHING','DRAFT','VERIFICATION','EDITORIAL_REVIEW','APPROVED','SCHEDULED','PUBLISHED','REJECTED','NEEDS_REVISION','ARCHIVED','OUTDATED','SUSPENDED')),
  slot_id      text REFERENCES calendar_slot(slot_id),
  paired_with  text REFERENCES content_item(content_id),   -- public/premium versions of the same subject
  affiliate_status text NOT NULL DEFAULT 'NONE' CHECK (affiliate_status IN ('NONE','AFFILIATE','SPONSORED','PARTNER')),
  owner_account text REFERENCES editor_account(account_id),
  is_illustrative boolean NOT NULL DEFAULT false,
  created_at   timestamptz NOT NULL DEFAULT now(),
  updated_at   timestamptz NOT NULL DEFAULT now(),
  archived_at  timestamptz,
  CHECK ((editorial_status = 'ARCHIVED') = (archived_at IS NOT NULL))
);
CREATE UNIQUE INDEX content_slot_uidx ON content_item (slot_id) WHERE slot_id IS NOT NULL AND editorial_status IN ('SCHEDULED','PUBLISHED');

CREATE TABLE content_revision (
  revision_id    text PRIMARY KEY,                           -- CI-0042.r3
  content_id     text NOT NULL REFERENCES content_item(content_id),
  revision_no    integer NOT NULL CHECK (revision_no >= 1),
  body           text NOT NULL,
  authored_by    text NOT NULL CHECK (authored_by IN ('HUMAN','AI_ASSISTED')),
  author_account text NOT NULL REFERENCES editor_account(account_id),
  revision_hash  text NOT NULL,                              -- sha256 of body + disclosures + subject claim ids
  is_approved    boolean NOT NULL DEFAULT false,
  approved_by    text REFERENCES editor_account(account_id),
  approved_at    timestamptz,
  is_published   boolean NOT NULL DEFAULT false,
  published_at   timestamptz,
  channel_message_ref text,
  rollback_of    text REFERENCES content_revision(revision_id),
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (content_id, revision_no),
  CHECK (NOT is_approved OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)),
  CHECK (NOT is_published OR is_approved)
);
-- The live revision of an item is the highest revision_no with is_published = true (see v_published_content).
-- Spec: approved_by must belong to an account with kind = 'HUMAN' and role APPROVER (trigger).

CREATE TABLE content_subject (
  content_id   text NOT NULL REFERENCES content_item(content_id),
  subject_type text NOT NULL CHECK (subject_type IN ('TOOL','WORKFLOW')),
  subject_id   text NOT NULL,
  PRIMARY KEY (content_id, subject_type, subject_id)
);

CREATE TABLE disclosure (
  disclosure_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  content_id    text NOT NULL REFERENCES content_item(content_id),
  kind          text NOT NULL CHECK (kind IN ('AFFILIATE','SPONSORED','PARTNER','FREE_ACCESS','AI_ASSISTED')),
  text          text NOT NULL,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE content_metric (
  content_id text NOT NULL REFERENCES content_item(content_id),
  metric     text NOT NULL CHECK (metric IN ('VIEWS','REACTIONS','SAVES','LINK_CLICKS','CONVERSIONS','UNSUBSCRIBES','REFUNDS')),
  value      integer NOT NULL CHECK (value >= 0),
  measured_at timestamptz NOT NULL,
  PRIMARY KEY (content_id, metric, measured_at)
);

CREATE TABLE workflow_event (          -- audit log, append-only
  event_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  subject_type text NOT NULL CHECK (subject_type IN ('TOOL','WORKFLOW','CONTENT_ITEM','CLAIM','EVALUATION')),
  subject_id   text NOT NULL,
  from_state   text,
  to_state     text,
  actor_account text NOT NULL REFERENCES editor_account(account_id),
  actor_kind   text NOT NULL CHECK (actor_kind IN ('HUMAN','AI_ASSISTANT','SYSTEM')),
  reason_code  text,
  note         text,
  revision_hash text,
  occurred_at  timestamptz NOT NULL DEFAULT now(),
  CHECK (to_state NOT IN ('APPROVED','SCHEDULED','PUBLISHED','SUSPENDED','ARCHIVED') OR actor_kind <> 'AI_ASSISTANT')
);
CREATE INDEX workflow_event_subject_idx ON workflow_event (subject_type, subject_id, occurred_at);

CREATE TABLE research_note (           -- Layer 1, untrusted
  note_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  subject_type text NOT NULL, subject_id text NOT NULL,
  body        text NOT NULL,
  produced_by text NOT NULL REFERENCES editor_account(account_id),
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE user_feedback (           -- user opinions, never facts
  feedback_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  subject_type text NOT NULL CHECK (subject_type IN ('TOOL','WORKFLOW','CONTENT_ITEM')),
  subject_id  text NOT NULL,
  kind        text NOT NULL CHECK (kind IN ('RATING','COMMENT','ERROR_REPORT')),
  rating      smallint CHECK (rating BETWEEN 1 AND 5),
  body        text,
  member_ref  text,                  -- pseudonymous reference; no Telegram personal data required in this schema
  created_at  timestamptz NOT NULL DEFAULT now()
);
```

Allowed state transitions are enforced by a transition table (specified, not shown in full): `state_transition(subject_kind, from_state, to_state, required_role)` filled from the table in [07](07-editorial-workflow.md) section 3, plus a trigger on `workflow_event` insert that rejects a pair not in the table.

## 5. Keys, relationships and constraints summary

| Relationship | Type | Delete behaviour |
| --- | --- | --- |
| category (parent) to category (child) | 1:N | Soft only (`is_deprecated`) |
| category to tool (primary) | 1:N | Restrict |
| tool to category (secondary) | N:M via `tool_category` | Restrict |
| tool to tag | N:M via `tool_tag` | Restrict |
| tool to pricing_plan | 1:N | Soft (archive tool) |
| tool or workflow to claim | 1:N (by `subject_type`, `subject_id`; polymorphic, checked by trigger) | Never deleted |
| source to claim | 1:N | Never deleted |
| tool to evaluation | 1:N | Never deleted |
| evaluation to evaluation_score | 1:N, PK (evaluation, dimension) | Never deleted |
| workflow to tool | N:M via `workflow_tool` | Restrict |
| workflow to workflow_step | 1:N | Restrict |
| content_item to content_revision | 1:N | Never deleted |
| content_item to tool or workflow | N:M via `content_subject` | Restrict |
| calendar_slot to content_item | 1:0..1 (unique for scheduled or published) | Restrict |

Polymorphic references (`subject_type`, `subject_id`) are checked by triggers because PostgreSQL cannot declare a single FK across two tables. Alternative (rejected for MVP): separate claim tables for tool and workflow, which doubles the code with little gain at this size.

## 6. Derived views (specification)

| View | Purpose |
| --- | --- |
| `v_tool_source_refs` | `source_refs` for a tool: distinct `source_id` from its claims |
| `v_tool_freshness` | `last_verified_at` = min `verified_at` of required claims; `next_review_at` = min `expires_at` |
| `v_review_queue` | Tools, workflows and content with `next_review_at` within 14 days, ordered ascending |
| `v_published_tool` | The only view the bot may read for tools: `PUBLISHED`, not archived, verification not `EXPIRED` or `DISPUTED` |
| `v_published_content` | The published revision per content item (`is_published` and hash) |
| `v_taxonomy_distribution` | Counts per primary category and subcategory, used by T-3 and T-4 |
| `v_orphans` | Records without an active owner |

## 7. Data integrity rules (consolidated)

| # | Rule | Enforced by |
| --- | --- | --- |
| I-1 | Only a human can set a claim to `VERIFIED`, a test record, an approval, a publication | CHECK on audit; trigger on `claim`, `test_record`, `content_revision` |
| I-2 | No `APPROVED`, `SCHEDULED` or `PUBLISHED` row with `is_illustrative = true` | CHECK |
| I-3 | A `PUBLISHED` tool has `VERIFIED` status, a pricing date and an evaluation | CHECK |
| I-4 | Pricing consistency P-1 to P-8 ([02](02-tool-data-model.md)) | Trigger on `pricing_plan` and `tool` |
| I-5 | Cardinality limits: secondary categories at most 2, tags at most 8, steps 3 to 12 | Triggers |
| I-6 | Tool column values equal the verified claim values | Trigger on claim verification; nightly consistency job |
| I-7 | Revisions are immutable; a change is a new revision | No UPDATE privilege except `is_approved`, `approved_*`, `is_published`, `published_at`, `channel_message_ref` set once |
| I-8 | Published text equals the approved hash | Publisher compares `revision_hash` |
| I-9 | Audit rows are append-only | No UPDATE or DELETE privilege |
| I-10 | `OQ` exists for any evaluation with an overall score | Trigger on `evaluation` |
| I-11 | Weights per profile sum to 100 | Deferred trigger on `rating_weights` |
| I-12 | Overall equals the formula in [05](05-evaluation-and-rating-system.md) | Trigger recomputes and compares |
| I-13 | An `AI_ASSISTANT` account cannot own a gated transition | CHECK on `workflow_event` |

## 8. Versioning and archival strategy

- **Content:** `content_revision` rows are the version history. Rollback creates a new revision.
- **Tools and workflows:** at each transition to `APPROVED`, a snapshot of the row and its plans is written to `record_snapshot(subject_type, subject_id, version_no, snapshot jsonb, taken_at, revision_hash)` (specified here, table shape follows the content revision pattern). Published bot responses can cite `version_no`.
- **Claims:** superseded, never edited.
- **Evaluations:** superseded, never recalculated for a changed weights version.
- **Archive:** `archived_at` set; rows stay. A slug and an ID are never reused.
- **Backups:** daily dump and weekly restore test (operations detail deferred to the implementation phase; the restore test is a requirement, not an option).

## 9. Example records (ILLUSTRATIVE)

```sql
-- ILLUSTRATIVE ONLY. Fictional product; placeholder values. Not for execution as seed data.
INSERT INTO claim (claim_id, subject_type, subject_id, field_path, statement, value_json, source_id,
                   evidence_level, state, proposed_by, verified_by, verified_at, expires_at)
VALUES ('CLM-000013','TOOL','TL-0002','pricing_details.PLN-000012',
        'The Pro plan is listed as paid and billed monthly (amount placeholder in this example).',
        '{"plan_type":"PAID","billing_period":"MONTH"}','SRC-0001',
        'E2','VERIFIED','ai-assistant','editor-1','2026-10-20T09:00:00Z','2026-11-19T09:00:00Z');

INSERT INTO workflow_event (subject_type, subject_id, from_state, to_state, actor_account, actor_kind, reason_code, note)
VALUES ('TOOL','TL-0002','PUBLISHED','OUTDATED','system-sweep','SYSTEM','CLAIM_EXPIRED','Pricing claim CLM-000013 expired');
```

Relationship example: WF-0001 uses TL-0004, TL-0002, TL-0003 through three `workflow_tool` rows (see [03](03-workflow-data-model.md) section 4). Query the review queue: `SELECT * FROM v_review_queue;` returns TL-0002 first, because its `next_review_at` has passed.

A useful query set for validation (specification of intent): count of tools per primary category (T-3), tools with `PUBLISHED` and an expired claim (must be 0 after the daily job), published content whose hash differs from the approved hash (must be 0), claims `VERIFIED` without a human verifier (must be 0).

## 10. Migration considerations

1. Create reference tables first (`editor_account`, `category`, `tag`, `rating_weights`), then `tool`, `source`, `claim`, `test_record`, `evaluation`, `workflow*`, `content*`, `workflow_event`.
2. Circular references (`tool.latest_evaluation_id`, `pricing_plan.claim_id`) are added by `ALTER TABLE` after both tables exist.
3. Additive changes (new column, new enum value in a CHECK) are routine; a removed enum value needs a data migration and an ADR.
4. Tag, category and weight changes are data migrations, not schema migrations.
5. Seed data: the 11 categories, subcategories, tags and the W1 weights from documents 04 and 05. Example records in Phase 2 documents are **not** seed data (`is_illustrative` guard).
6. Use a migration tool chosen in Phase 3 (deferred D-1). Every migration must be reversible or have a documented restore path.

## 11. Future API integration considerations

| Consumer | Read model | Rules |
| --- | --- | --- |
| Telegram bot | `v_published_tool`, `v_published_content`, taxonomy | Read-only credentials; always return `last_verified_at` with prices; never fetch drafts |
| Admin dashboard | All tables through a service layer | Every mutation writes `workflow_event` in the same transaction |
| AI research engine | Write to `research_note` and `claim` with `PROPOSED` only; read taxonomy | Account kind `AI_ASSISTANT`; cannot call approval actions |
| Publisher/scheduler | `SCHEDULED` revisions | Verifies hash and freshness before sending; writes `published_at` and `channel_message_ref` once |
| Analytics | `content_metric` | Aggregate data only |

API design rules for later: IDs in URLs are public IDs; responses include `last_verified_at` and `editorial_status`; errors for state violations return the violated rule ID from this specification (for example `I-3`). No API is created in Phase 2.

## 12. Growth path (when to change)

| Trigger | Change |
| --- | --- |
| Library above about 500 tools or search latency over 300 ms on the full-text query | Add trigram index or move search to a dedicated engine; ADR required |
| More than one writer causing lock waits | Add connection pooling; review transactions |
| Paying members above about 500 or bot reads above the capacity of the VPS | Add read replica or cache (Redis) in front of `v_published_tool`; Phase 1 allows Redis if required |
| More than 3 human editors | Add per-role permissions UI and review assignment; revisit ADR 0005 |
| Multi-language content (Phase 1 is English only) | Add translation tables keyed by (`subject_id`, `locale`) via a new ADR |

## 13. Deferred technology decisions

| ID | Decision | Why deferred |
| --- | --- | --- |
| D-1 | Language, framework, ORM, migration tool | Phase 1 and the ADRs select none |
| D-2 | Hosting provider and backup storage | Budget and region decisions belong to the implementation phase |
| D-3 | Admin interface form (bot admin commands or web dashboard) | Phase 1 lists "web dashboard" as P2 |
| D-6 | Telegram operations the bot may use for edit, delete, scheduling, and message length limits | Must be verified from the official Bot API documentation; NOT VERIFIED in Phase 2 |
| D-9 | Storage for saved page copies (`archive_ref`) | Needs file storage decision |
| D-10 | Search beyond PostgreSQL full text | Not needed at MVP size |
