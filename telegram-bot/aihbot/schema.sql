-- Phase 4 bot persistence. TEMPORARY: lives in the same SQLite file as the Phase 3 research engine (ADR 0006 is Proposed).
-- Section A: bot-owned user state. Section B: additive content tables the bot READS (workflow, resource, preview).
-- Nothing here duplicates tool/claim/source data: that stays authoritative in the Phase 3 tables.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS bot_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bot_user (
  user_id INTEGER PRIMARY KEY CHECK (user_id > 0),
  first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','BLOCKED')),
  onboarded INTEGER NOT NULL DEFAULT 0 CHECK (onboarded IN (0,1))
);
CREATE TABLE IF NOT EXISTS bot_pref_category (
  user_id INTEGER NOT NULL REFERENCES bot_user(user_id) ON DELETE CASCADE, category TEXT NOT NULL,
  PRIMARY KEY (user_id, category)
);
CREATE TABLE IF NOT EXISTS bot_pref (
  user_id INTEGER NOT NULL REFERENCES bot_user(user_id) ON DELETE CASCADE,
  key TEXT NOT NULL CHECK (key IN ('pricing')), value TEXT NOT NULL CHECK (value IN ('any','free','freemium','oss')),
  PRIMARY KEY (user_id, key)
);
CREATE TABLE IF NOT EXISTS bot_event (            -- operational analytics, no message text, no user id (salted hash only)
  event_id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, name TEXT NOT NULL,
  user_hash TEXT, props_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS bot_event_name_ts ON bot_event(name, ts);

-- Section B. Eligibility is enforced in the bot's content service: editorial_status APPROVED/PUBLISHED, is_illustrative = 0,
-- verification_status VERIFIED/PARTIALLY_VERIFIED. All tables start empty. Only an editor workflow (later phase) fills them.
CREATE TABLE IF NOT EXISTS workflow (
  workflow_id TEXT PRIMARY KEY CHECK (workflow_id GLOB 'WF-[0-9][0-9][0-9][0-9]*'),
  slug TEXT NOT NULL UNIQUE CHECK (slug GLOB '[a-z0-9]*' AND length(slug) <= 60),
  title TEXT NOT NULL CHECK (length(title) BETWEEN 10 AND 90),
  summary TEXT NOT NULL CHECK (length(summary) BETWEEN 20 AND 240),
  problem_solved TEXT NOT NULL, audiences_json TEXT NOT NULL DEFAULT '[]',
  primary_category TEXT NOT NULL, difficulty TEXT NOT NULL CHECK (difficulty IN ('BEGINNER','INTERMEDIATE','ADVANCED')),
  expected_outcome TEXT NOT NULL, estimated_minutes_min INTEGER, estimated_minutes_max INTEGER,
  time_basis TEXT CHECK (time_basis IN ('EDITOR_TEST_RUN','ESTIMATE') OR time_basis IS NULL),
  cost_status TEXT NOT NULL DEFAULT 'UNKNOWN' CHECK (cost_status IN ('FREE_POSSIBLE','PAID_REQUIRED','UNKNOWN')),
  cost_notes TEXT, required_accounts_json TEXT NOT NULL DEFAULT '[]', limitations_json TEXT NOT NULL DEFAULT '[]',
  alternatives_json TEXT NOT NULL DEFAULT '[]',
  tested_at TEXT,                                   -- NULL = documented but not executed by AIH
  verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (verification_status IN ('UNVERIFIED','PARTIALLY_VERIFIED','VERIFIED','EXPIRED','DISPUTED')),
  editorial_status TEXT NOT NULL DEFAULT 'DRAFT',
  access_level TEXT NOT NULL DEFAULT 'PUBLIC' CHECK (access_level IN ('PUBLIC','PREMIUM')),
  is_illustrative INTEGER NOT NULL DEFAULT 0 CHECK (is_illustrative IN (0,1)),
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workflow_step (
  workflow_id TEXT NOT NULL REFERENCES workflow(workflow_id), position INTEGER NOT NULL CHECK (position >= 1),
  title TEXT NOT NULL, instruction TEXT NOT NULL, tool_id TEXT REFERENCES tool(tool_id), expected_result TEXT NOT NULL,
  PRIMARY KEY (workflow_id, position)
);
CREATE TABLE IF NOT EXISTS workflow_tool (
  workflow_id TEXT NOT NULL REFERENCES workflow(workflow_id), tool_id TEXT NOT NULL REFERENCES tool(tool_id),
  role TEXT NOT NULL CHECK (role IN ('REQUIRED','OPTIONAL','ALTERNATIVE')), PRIMARY KEY (workflow_id, tool_id)
);
CREATE TABLE IF NOT EXISTS resource (
  resource_id TEXT PRIMARY KEY, title TEXT NOT NULL CHECK (length(title) BETWEEN 5 AND 90),
  kind TEXT NOT NULL CHECK (kind IN ('COMPLETELY_FREE','FREE_TIER','FREE_TRIAL','OPEN_SOURCE','FREEMIUM','LEARNING','TEMPLATE','TUTORIAL')),
  summary TEXT NOT NULL CHECK (length(summary) BETWEEN 10 AND 300), url TEXT NOT NULL CHECK (url LIKE 'https://%'),
  source_note TEXT NOT NULL, verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (verification_status IN ('UNVERIFIED','PARTIALLY_VERIFIED','VERIFIED','EXPIRED','DISPUTED')),
  verified_at TEXT, editorial_status TEXT NOT NULL DEFAULT 'DRAFT',
  access_level TEXT NOT NULL DEFAULT 'PUBLIC' CHECK (access_level IN ('PUBLIC','PREMIUM')),
  is_illustrative INTEGER NOT NULL DEFAULT 0 CHECK (is_illustrative IN (0,1)), updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS premium_preview (        -- teaser text only; full premium material is never stored here
  preview_id TEXT PRIMARY KEY, title TEXT NOT NULL CHECK (length(title) BETWEEN 5 AND 90),
  kind TEXT NOT NULL CHECK (kind IN ('SAMPLE_WORKFLOW','EXAMPLE_COMPARISON','FEATURE_EXPLAINER','MEMBER_BENEFIT')),
  teaser TEXT NOT NULL CHECK (length(teaser) BETWEEN 20 AND 800),
  editorial_status TEXT NOT NULL DEFAULT 'DRAFT', is_illustrative INTEGER NOT NULL DEFAULT 0 CHECK (is_illustrative IN (0,1)),
  updated_at TEXT NOT NULL
);
