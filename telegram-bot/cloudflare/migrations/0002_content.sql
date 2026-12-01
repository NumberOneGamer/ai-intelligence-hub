-- Phase 11 content-bot tables (ported from aihbot/schema.sql and research-engine/aih/schema.sql; only the columns the bot reads).
-- Tool and claim rows are filled by scripts/export_sqlite_to_d1.py from the research engine. Eligibility is enforced in content.py.
CREATE TABLE IF NOT EXISTS bot_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bot_pref_category (
  user_id INTEGER NOT NULL REFERENCES bot_user(user_id) ON DELETE CASCADE, category TEXT NOT NULL, PRIMARY KEY (user_id, category));
CREATE TABLE IF NOT EXISTS bot_pref (
  user_id INTEGER NOT NULL REFERENCES bot_user(user_id) ON DELETE CASCADE,
  key TEXT NOT NULL CHECK (key IN ('pricing')), value TEXT NOT NULL CHECK (value IN ('any','free','freemium','oss')), PRIMARY KEY (user_id, key));
CREATE TABLE IF NOT EXISTS bot_event (event_id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, name TEXT NOT NULL, user_hash TEXT, props_json TEXT NOT NULL DEFAULT '{}');
CREATE INDEX IF NOT EXISTS bot_event_name_ts ON bot_event(name, ts);
-- Navigation state moved from process memory (not reliable on Workers) to D1: where the user came from and the last search.
CREATE TABLE IF NOT EXISTS bot_nav (user_id INTEGER PRIMARY KEY REFERENCES bot_user(user_id) ON DELETE CASCADE, back TEXT NOT NULL DEFAULT 'h', search TEXT, updated_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS tool (
  tool_id TEXT PRIMARY KEY, name TEXT NOT NULL, slug TEXT NOT NULL UNIQUE, official_website_url TEXT NOT NULL, developer_name TEXT,
  aliases_json TEXT NOT NULL DEFAULT '[]', primary_category TEXT NOT NULL, is_illustrative INTEGER NOT NULL DEFAULT 0,
  verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED', editorial_status TEXT NOT NULL DEFAULT 'RESEARCHING', record_json TEXT NOT NULL DEFAULT '{}');
CREATE INDEX IF NOT EXISTS tool_eligible ON tool(editorial_status, verification_status, is_illustrative);
CREATE TABLE IF NOT EXISTS claim (
  claim_id TEXT PRIMARY KEY, tool_id TEXT NOT NULL REFERENCES tool(tool_id), field_path TEXT NOT NULL, statement TEXT NOT NULL,
  state TEXT NOT NULL, verified_at TEXT, expires_at TEXT);
CREATE INDEX IF NOT EXISTS claim_state_tool ON claim(state, tool_id);
CREATE TABLE IF NOT EXISTS workflow (
  workflow_id TEXT PRIMARY KEY, slug TEXT NOT NULL UNIQUE, title TEXT NOT NULL, summary TEXT NOT NULL, problem_solved TEXT NOT NULL,
  audiences_json TEXT NOT NULL DEFAULT '[]', primary_category TEXT NOT NULL, difficulty TEXT NOT NULL, expected_outcome TEXT NOT NULL,
  estimated_minutes_min INTEGER, estimated_minutes_max INTEGER, time_basis TEXT, cost_status TEXT NOT NULL DEFAULT 'UNKNOWN', cost_notes TEXT,
  required_accounts_json TEXT NOT NULL DEFAULT '[]', limitations_json TEXT NOT NULL DEFAULT '[]', alternatives_json TEXT NOT NULL DEFAULT '[]',
  tested_at TEXT, verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED', editorial_status TEXT NOT NULL DEFAULT 'DRAFT',
  access_level TEXT NOT NULL DEFAULT 'PUBLIC', is_illustrative INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS workflow_step (
  workflow_id TEXT NOT NULL REFERENCES workflow(workflow_id), position INTEGER NOT NULL, title TEXT NOT NULL, instruction TEXT NOT NULL,
  tool_id TEXT, expected_result TEXT NOT NULL, PRIMARY KEY (workflow_id, position));
CREATE TABLE IF NOT EXISTS workflow_tool (
  workflow_id TEXT NOT NULL REFERENCES workflow(workflow_id), tool_id TEXT NOT NULL REFERENCES tool(tool_id), role TEXT NOT NULL, PRIMARY KEY (workflow_id, tool_id));
CREATE TABLE IF NOT EXISTS resource (
  resource_id TEXT PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL, summary TEXT NOT NULL, url TEXT NOT NULL, source_note TEXT NOT NULL,
  verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED', verified_at TEXT, editorial_status TEXT NOT NULL DEFAULT 'DRAFT',
  access_level TEXT NOT NULL DEFAULT 'PUBLIC', is_illustrative INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS premium_preview (
  preview_id TEXT PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL, teaser TEXT NOT NULL, editorial_status TEXT NOT NULL DEFAULT 'DRAFT',
  is_illustrative INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
