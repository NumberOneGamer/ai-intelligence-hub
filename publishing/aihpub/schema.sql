-- Phase 6 channel & publishing persistence. Same SQLite file as Phases 3-5 (ADRs 0004/0006/0006 remain Proposed;
-- see ADR 0015). Additive only: no Phase 3/4/5 table is altered, and publishing code never writes billing,
-- membership, research or bot tables (enforced by aihpub.store.write and a static test).
-- All timestamps are UTC ISO-8601 strings. Table names carry a pub_ prefix.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS pub_publication (
  publication_id INTEGER PRIMARY KEY AUTOINCREMENT,
  content_type TEXT NOT NULL CHECK (content_type IN ('TOOL_DISCOVERY','PRACTICAL_WORKFLOW','TOOL_COMPARISON','AI_PRODUCT_UPDATE',
                                                     'FREE_RESOURCE','TUTORIAL','WEEKLY_DIGEST','PREMIUM_RESEARCH_BRIEF')),
  subject_json TEXT NOT NULL DEFAULT '{}',          -- refs to research records: {"tool_ids":[...],"workflow_ids":[...],"draft_id":N}
  title TEXT NOT NULL CHECK (length(title) BETWEEN 5 AND 200),
  body TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 4096),
  audience TEXT CHECK (audience IN ('PUBLIC','PREMIUM') OR audience IS NULL),   -- NULL until an editor assigns it; publishing BLOCKED while NULL
  also_premium INTEGER NOT NULL DEFAULT 0 CHECK (also_premium IN (0,1)),        -- PUBLIC content may also go to the Premium channel; never the reverse
  content_version INTEGER NOT NULL DEFAULT 1 CHECK (content_version >= 1),
  body_sha256 TEXT NOT NULL,
  approval_status TEXT NOT NULL DEFAULT 'NONE' CHECK (approval_status IN ('NONE','PENDING','APPROVED','INVALIDATED','REVOKED')),
  status TEXT NOT NULL DEFAULT 'DRAFT_UNPUBLISHED' CHECK (status IN ('DRAFT_UNPUBLISHED','EDITORIAL_REVIEW','APPROVED','SCHEDULED','QUEUED',
                                                                     'PUBLISHING','PUBLISHED','PUBLISH_FAILED','CANCELLED','ARCHIVED')),
  scheduled_at TEXT, published_at TEXT,
  created_by TEXT NOT NULL,                          -- 'human:<telegram id>' or 'ai_assistant'; AI may draft, never approve/publish
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pub_publication_status ON pub_publication(status, scheduled_at);

CREATE TABLE IF NOT EXISTS pub_approval (            -- one ACTIVE approval per publication, bound to an exact version and body hash
  approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
  publication_id INTEGER NOT NULL REFERENCES pub_publication(publication_id),
  reviewer_id INTEGER NOT NULL CHECK (reviewer_id > 0),   -- Telegram user id from the admin allowlist; never an AI actor
  approved_version INTEGER NOT NULL,
  body_sha256 TEXT NOT NULL,
  audience TEXT NOT NULL CHECK (audience IN ('PUBLIC','PREMIUM')),
  evidence_json TEXT NOT NULL DEFAULT '[]',
  quality_json TEXT NOT NULL DEFAULT '{}',
  notes TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','INVALIDATED','REVOKED')),
  approved_at TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS pub_approval_one_active ON pub_approval(publication_id) WHERE status='ACTIVE';

CREATE TABLE IF NOT EXISTS pub_target (              -- one row per (publication, channel type); the idempotency anchor
  target_id INTEGER PRIMARY KEY AUTOINCREMENT,
  publication_id INTEGER NOT NULL REFERENCES pub_publication(publication_id),
  target_type TEXT NOT NULL CHECK (target_type IN ('PUBLIC','PREMIUM')),
  channel_id TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','SENDING','SENT','UNCERTAIN','FAILED','SKIPPED')),
  telegram_message_id INTEGER,
  attempts INTEGER NOT NULL DEFAULT 0,
  attempted_at TEXT, published_at TEXT, last_error TEXT,
  UNIQUE (publication_id, target_type)
);

CREATE TABLE IF NOT EXISTS pub_job (                 -- scheduled/queued publishing work; dedupe_key prevents duplicate jobs
  job_id INTEGER PRIMARY KEY AUTOINCREMENT,
  publication_id INTEGER NOT NULL REFERENCES pub_publication(publication_id),
  dedupe_key TEXT NOT NULL UNIQUE,                   -- pub:<publication_id>:v<content_version> — one live job per approved version
  scheduled_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'QUEUED' CHECK (status IN ('QUEUED','RUNNING','DONE','FAILED','CANCELLED','UNCERTAIN')),
  attempts INTEGER NOT NULL DEFAULT 0,
  max_attempts INTEGER NOT NULL DEFAULT 3 CHECK (max_attempts BETWEEN 1 AND 10),
  next_attempt_at TEXT NOT NULL,
  last_attempt_at TEXT, completed_at TEXT, last_error TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pub_job_due ON pub_job(status, next_attempt_at);

CREATE TABLE IF NOT EXISTS pub_history (             -- append-only audit trail for every publication event
  history_id INTEGER PRIMARY KEY AUTOINCREMENT,
  publication_id INTEGER REFERENCES pub_publication(publication_id),
  ts TEXT NOT NULL,
  actor_type TEXT NOT NULL CHECK (actor_type IN ('HUMAN','SYSTEM','AI_ASSISTANT')),
  actor_id TEXT,
  event_type TEXT NOT NULL,
  metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS pub_history_pub ON pub_history(publication_id, history_id);
CREATE TRIGGER IF NOT EXISTS pub_history_no_update BEFORE UPDATE ON pub_history BEGIN SELECT RAISE(ABORT, 'publication history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS pub_history_no_delete BEFORE DELETE ON pub_history BEGIN SELECT RAISE(ABORT, 'publication history is append-only'); END;

CREATE TABLE IF NOT EXISTS pub_correction (          -- corrections never overwrite the original publication record
  correction_id INTEGER PRIMARY KEY AUTOINCREMENT,
  publication_id INTEGER NOT NULL REFERENCES pub_publication(publication_id),
  previous_version INTEGER NOT NULL,
  corrected_version INTEGER,
  reason TEXT NOT NULL CHECK (length(reason) BETWEEN 5 AND 500),
  action TEXT NOT NULL CHECK (action IN ('EDIT_TELEGRAM','NEW_POST','RETRACT','NONE')),
  reviewer_id INTEGER NOT NULL CHECK (reviewer_id > 0),
  telegram_message_id INTEGER,
  status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','DONE','CANCELLED')),
  created_at TEXT NOT NULL, corrected_at TEXT
);
