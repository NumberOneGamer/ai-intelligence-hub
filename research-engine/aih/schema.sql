-- Phase 3 persistence (SQLite, temporary stack: see ADR 0006). Mirrors the logical model of
-- docs/02-content-infrastructure/12-database-and-implementation-spec.md for the research subset.
-- It is NOT the PostgreSQL schema of Phase 2; that remains the production target if ADR 0004 is accepted.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS candidate (
  candidate_id INTEGER PRIMARY KEY AUTOINCREMENT,
  input_name TEXT NOT NULL, input_url TEXT, normalized_name TEXT NOT NULL, normalized_domain TEXT,
  discovery_status TEXT NOT NULL CHECK (discovery_status IN
    ('NEW','DUPLICATE_SUSPECTED','DUPLICATE_CONFIRMED','NEEDS_HUMAN_REVIEW','REJECTED_UNSUPPORTED','ACCEPTED')),
  duplicate_of TEXT, reason TEXT, tool_id TEXT, created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tool (
  tool_id TEXT PRIMARY KEY CHECK (tool_id GLOB 'TL-[0-9][0-9][0-9][0-9]*'),
  name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 80),
  slug TEXT NOT NULL UNIQUE CHECK (slug GLOB '[a-z0-9]*'),
  official_website_url TEXT NOT NULL CHECK (official_website_url LIKE 'https://%'),
  developer_name TEXT,
  aliases_json TEXT NOT NULL DEFAULT '[]',
  primary_category TEXT NOT NULL,
  product_type TEXT NOT NULL,
  is_illustrative INTEGER NOT NULL DEFAULT 0 CHECK (is_illustrative IN (0,1)),
  research_status TEXT NOT NULL DEFAULT 'IN_PROGRESS' CHECK (research_status IN ('NOT_STARTED','IN_PROGRESS','COMPLETE','BLOCKED')),
  verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (verification_status IN ('UNVERIFIED','PARTIALLY_VERIFIED','VERIFIED','EXPIRED','DISPUTED')),
  editorial_status TEXT NOT NULL DEFAULT 'RESEARCHING',
  record_json TEXT NOT NULL DEFAULT '{}',          -- structured fields from doc 02 that are not columns
  record_version INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source (
  source_id TEXT PRIMARY KEY CHECK (source_id GLOB 'SRC-[0-9][0-9][0-9][0-9]*'),
  tool_id TEXT REFERENCES tool(tool_id),
  url TEXT NOT NULL, final_url TEXT,
  source_type TEXT NOT NULL CHECK (source_type IN ('OFFICIAL_WEBSITE','OFFICIAL_DOCS','OFFICIAL_PRICING','OFFICIAL_CHANGELOG',
    'OFFICIAL_ANNOUNCEMENT','OFFICIAL_LEGAL','INDEPENDENT_REVIEW','DIRECT_TEST','COMMUNITY_FEEDBACK','AI_GENERATED_NOTE')),
  publisher TEXT NOT NULL,
  accessed_at TEXT NOT NULL, http_status INTEGER,
  reliability TEXT NOT NULL CHECK (reliability IN ('R1','R2','R3','R4','R5')),
  verification_status TEXT NOT NULL DEFAULT 'UNCHECKED' CHECK (verification_status IN ('UNCHECKED','CHECKED','BROKEN','INACCESSIBLE','OUTDATED')),
  content_hash TEXT, archive_ref TEXT, content_text TEXT, notes TEXT,
  created_at TEXT NOT NULL
);
-- S-1: a source row is never edited to point to a different page.
CREATE TRIGGER IF NOT EXISTS source_url_immutable BEFORE UPDATE OF url, content_hash, content_text ON source
BEGIN SELECT RAISE(ABORT, 'S-1: source url/content are immutable; create a new source row'); END;

CREATE TABLE IF NOT EXISTS evidence (
  evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_id TEXT NOT NULL REFERENCES source(source_id),
  excerpt TEXT NOT NULL CHECK (length(excerpt) BETWEEN 3 AND 1200),
  locator TEXT, excerpt_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE (source_id, excerpt_sha256)
);

CREATE TABLE IF NOT EXISTS claim (
  claim_id TEXT PRIMARY KEY CHECK (claim_id GLOB 'CLM-[0-9][0-9][0-9][0-9][0-9][0-9]'),
  tool_id TEXT NOT NULL REFERENCES tool(tool_id),
  field_path TEXT NOT NULL,
  statement TEXT NOT NULL CHECK (length(statement) BETWEEN 10 AND 300),
  value_json TEXT NOT NULL,
  source_id TEXT NOT NULL REFERENCES source(source_id),   -- primary source (Phase 2 rule: one per claim)
  evidence_level TEXT NOT NULL CHECK (evidence_level IN ('E0','E1','E2','E3')),
  state TEXT NOT NULL CHECK (state IN ('PROPOSED','VERIFIED','UNKNOWN','DISPUTED','EXPIRED','SUPERSEDED')),
  proposed_by TEXT NOT NULL, verified_by TEXT, verified_at TEXT, expires_at TEXT,
  volatility TEXT CHECK (volatility IN ('V1','V2','V3','V4')),
  supersedes_id TEXT REFERENCES claim(claim_id),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  CHECK (state <> 'VERIFIED' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL AND expires_at IS NOT NULL
         AND verified_by <> 'AI_ASSISTANT' AND evidence_level <> 'E0'))
);
-- Phase 2 index claim_one_verified_idx (risk R-6) is kept as is: one VERIFIED claim per field.
CREATE UNIQUE INDEX IF NOT EXISTS claim_one_verified_idx ON claim(tool_id, field_path) WHERE state = 'VERIFIED';

-- ADR 0007: many sources and many evidence excerpts per claim, without relaxing the index above.
CREATE TABLE IF NOT EXISTS claim_evidence (
  claim_id TEXT NOT NULL REFERENCES claim(claim_id),
  evidence_id INTEGER NOT NULL REFERENCES evidence(evidence_id),
  role TEXT NOT NULL DEFAULT 'PRIMARY' CHECK (role IN ('PRIMARY','CORROBORATING','CONTRADICTING')),
  PRIMARY KEY (claim_id, evidence_id)
);
-- A claim cannot become VERIFIED without at least one PRIMARY evidence excerpt.
CREATE TRIGGER IF NOT EXISTS claim_verified_needs_evidence BEFORE UPDATE OF state ON claim
WHEN NEW.state = 'VERIFIED' AND NOT EXISTS (SELECT 1 FROM claim_evidence WHERE claim_id = NEW.claim_id AND role = 'PRIMARY')
BEGIN SELECT RAISE(ABORT, 'VERIFIED requires PRIMARY evidence'); END;

CREATE TABLE IF NOT EXISTS verification_event (   -- append only
  event_id INTEGER PRIMARY KEY AUTOINCREMENT,
  claim_id TEXT NOT NULL REFERENCES claim(claim_id),
  from_state TEXT, to_state TEXT NOT NULL, actor TEXT NOT NULL, note TEXT, at TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS verification_event_no_update BEFORE UPDATE ON verification_event BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER IF NOT EXISTS verification_event_no_delete BEFORE DELETE ON verification_event BEGIN SELECT RAISE(ABORT,'append-only'); END;

CREATE TABLE IF NOT EXISTS pricing_plan (
  plan_id TEXT PRIMARY KEY, tool_id TEXT NOT NULL REFERENCES tool(tool_id),
  plan_name TEXT NOT NULL, plan_type TEXT NOT NULL CHECK (plan_type IN ('FREE','TRIAL','PAID','USAGE','CUSTOM')),
  price_amount TEXT, price_currency TEXT, billing_period TEXT CHECK (billing_period IN ('MONTH','YEAR','ONE_TIME','USAGE','NONE') OR billing_period IS NULL),
  amount_status TEXT NOT NULL CHECK (amount_status IN ('VERIFIED','NOT_PUBLISHED','PLACEHOLDER','UNVERIFIED_OBSERVED')),
  claim_id TEXT REFERENCES claim(claim_id), observed_at TEXT, limits_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS research_session (
  session_id INTEGER PRIMARY KEY AUTOINCREMENT, tool_id TEXT NOT NULL REFERENCES tool(tool_id),
  started_at TEXT NOT NULL, ended_at TEXT, status TEXT NOT NULL CHECK (status IN ('OPEN','CLOSED','ABORTED')),
  operator TEXT NOT NULL, mode TEXT NOT NULL CHECK (mode IN ('MANUAL','AI_ASSISTED')), notes TEXT
);
CREATE TABLE IF NOT EXISTS extraction_result (
  extraction_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER REFERENCES research_session(session_id),
  source_id TEXT REFERENCES source(source_id), mode TEXT NOT NULL CHECK (mode IN ('MANUAL','RULES','LLM')),
  provider TEXT, model TEXT, input_sha256 TEXT, output_json TEXT, valid INTEGER NOT NULL, errors_json TEXT NOT NULL DEFAULT '[]',
  tokens_in INTEGER, tokens_out INTEGER, cost_usd REAL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS draft_version (
  draft_id INTEGER PRIMARY KEY AUTOINCREMENT, tool_id TEXT NOT NULL REFERENCES tool(tool_id),
  template TEXT NOT NULL, version INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'DRAFT_UNPUBLISHED' CHECK (status = 'DRAFT_UNPUBLISHED'),
  authored_by TEXT NOT NULL, body_md TEXT NOT NULL, missing_facts_json TEXT NOT NULL, tool_record_version INTEGER NOT NULL,
  created_at TEXT NOT NULL, UNIQUE (tool_id, template, version)
);
CREATE TABLE IF NOT EXISTS draft_claim_use (
  draft_id INTEGER NOT NULL REFERENCES draft_version(draft_id), claim_id TEXT NOT NULL REFERENCES claim(claim_id),
  claim_state_at_draft TEXT NOT NULL, PRIMARY KEY (draft_id, claim_id)
);
CREATE TABLE IF NOT EXISTS research_log (
  log_id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, level TEXT NOT NULL, event TEXT NOT NULL, detail_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS audit_event (          -- append only
  audit_id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
  subject_type TEXT NOT NULL, subject_id TEXT NOT NULL, detail_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_event BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_event BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
