-- Phase 7 admin persistence (SQLite, same file as Phases 3-6; ADR 0016 is Proposed). Additive only: no Phase 3-6 table is altered.
-- Tables are admin_* only. Dashboard accounts, sessions, notes, alerts, heartbeats and the dashboard's own audit log live here.
-- Business records (users, memberships, payments, refunds, research, publications) stay in their original tables: no second source of truth.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS admin_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS admin_account (
  admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE CHECK (username GLOB '[a-z0-9]*' AND length(username) BETWEEN 3 AND 32),
  password_hash TEXT NOT NULL,                                   -- scrypt, salted; never the password
  role TEXT NOT NULL CHECK (role IN ('OWNER','ADMIN','EDITOR','VIEWER')),
  telegram_user_id INTEGER UNIQUE CHECK (telegram_user_id IS NULL OR telegram_user_id > 0),   -- links to the Phase 5/6 admin allowlist identity
  status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','DISABLED')),
  created_at TEXT NOT NULL, created_by INTEGER, last_login_at TEXT
);

CREATE TABLE IF NOT EXISTS admin_role_history (            -- append only: every role assignment and revocation
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  admin_id INTEGER NOT NULL REFERENCES admin_account(admin_id),
  old_role TEXT, new_role TEXT, assigned_by INTEGER, assigned_at TEXT NOT NULL, reason TEXT
);
CREATE TRIGGER IF NOT EXISTS admin_role_history_no_update BEFORE UPDATE ON admin_role_history BEGIN SELECT RAISE(ABORT, 'append-only'); END;
CREATE TRIGGER IF NOT EXISTS admin_role_history_no_delete BEFORE DELETE ON admin_role_history BEGIN SELECT RAISE(ABORT, 'append-only'); END;

CREATE TABLE IF NOT EXISTS admin_session (
  session_id INTEGER PRIMARY KEY AUTOINCREMENT,
  admin_id INTEGER NOT NULL REFERENCES admin_account(admin_id),
  token_hash TEXT NOT NULL UNIQUE,                               -- sha256 of the random cookie value; the cookie itself is never stored
  csrf_secret TEXT NOT NULL,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, revoked_at TEXT
);
CREATE INDEX IF NOT EXISTS admin_session_admin ON admin_session(admin_id, revoked_at);

CREATE TABLE IF NOT EXISTS admin_login_attempt (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL,
  username_key TEXT NOT NULL, ip_key TEXT NOT NULL, success INTEGER NOT NULL CHECK (success IN (0,1))
);
CREATE INDEX IF NOT EXISTS admin_login_attempt_user ON admin_login_attempt(username_key, ts);
CREATE INDEX IF NOT EXISTS admin_login_attempt_ip ON admin_login_attempt(ip_key, ts);

CREATE TABLE IF NOT EXISTS admin_audit (                   -- dashboard actions: append only through AdminAudit
  audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL, actor_admin_id INTEGER, actor_role TEXT,
  action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT,
  result TEXT NOT NULL CHECK (result IN ('OK','DENIED','FAILED','REFUSED')),
  reason TEXT, metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS admin_audit_ts ON admin_audit(ts);
CREATE INDEX IF NOT EXISTS admin_audit_actor ON admin_audit(actor_admin_id, audit_id);
CREATE INDEX IF NOT EXISTS admin_audit_action ON admin_audit(action, audit_id);
CREATE TRIGGER IF NOT EXISTS admin_audit_no_update BEFORE UPDATE ON admin_audit BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS admin_audit_no_delete BEFORE DELETE ON admin_audit BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;

CREATE TABLE IF NOT EXISTS admin_note (
  note_id INTEGER PRIMARY KEY AUTOINCREMENT,
  entity_type TEXT NOT NULL CHECK (entity_type IN ('user','payment','refund','publication','tool')),
  entity_id TEXT NOT NULL, author_id INTEGER NOT NULL REFERENCES admin_account(admin_id),
  note TEXT NOT NULL CHECK (length(note) BETWEEN 1 AND 1000), created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS admin_note_entity ON admin_note(entity_type, entity_id);
CREATE TRIGGER IF NOT EXISTS admin_note_no_update BEFORE UPDATE ON admin_note BEGIN SELECT RAISE(ABORT, 'notes are append-only'); END;
CREATE TRIGGER IF NOT EXISTS admin_note_no_delete BEFORE DELETE ON admin_note BEGIN SELECT RAISE(ABORT, 'notes are append-only'); END;

CREATE TABLE IF NOT EXISTS admin_alert (
  alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
  dedupe_key TEXT NOT NULL UNIQUE,                               -- one row per condition: repeats update last_seen and count, never add rows
  alert_type TEXT NOT NULL, severity TEXT NOT NULL CHECK (severity IN ('INFO','WARNING','CRITICAL')),
  status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','ACKNOWLEDGED','RESOLVED')),
  source TEXT NOT NULL, entity_reference TEXT, detail TEXT,
  occurrences INTEGER NOT NULL DEFAULT 1,
  first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, acknowledged_by INTEGER, resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS admin_alert_status ON admin_alert(status, severity);

CREATE TABLE IF NOT EXISTS admin_heartbeat (                  -- written by workers (bot, publishing worker, expiration job); none are wired in Phase 7
  component TEXT PRIMARY KEY, last_ok_at TEXT, last_error_at TEXT, last_error TEXT,
  error_count INTEGER NOT NULL DEFAULT 0, expected_interval_seconds INTEGER, updated_at TEXT NOT NULL
);
