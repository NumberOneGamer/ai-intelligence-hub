-- AIH bot D1 schema, migration 0001. Ported from telegram-bot/aihbot/schema.sql (bot user state) and billing_schema.sql (Phase 5 billing),
-- plus worker-only tables (processed_update, job_run). Content tables (tool/claim/workflow/resource) are NOT part of this migration: see docs/hosting/PHASE_11_COMPATIBILITY_MATRIX.md.
-- D1 note: foreign keys are always enforced by D1, so PRAGMA foreign_keys is not used.
CREATE TABLE IF NOT EXISTS bot_user (
  user_id INTEGER PRIMARY KEY CHECK (user_id > 0),
  first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','BLOCKED')),
  onboarded INTEGER NOT NULL DEFAULT 0 CHECK (onboarded IN (0,1))
);
CREATE TABLE IF NOT EXISTS billing_plan (
  plan_id TEXT PRIMARY KEY CHECK (plan_id GLOB '[a-z0-9]*' AND length(plan_id) <= 40),
  name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 32),
  description TEXT NOT NULL CHECK (length(description) BETWEEN 1 AND 255),
  stars_price INTEGER NOT NULL CHECK (stars_price > 0 AND stars_price <= 100000),
  duration_days INTEGER NOT NULL CHECK (duration_days BETWEEN 1 AND 366),
  currency TEXT NOT NULL DEFAULT 'XTR' CHECK (currency = 'XTR'),
  is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS billing_one_active_plan ON billing_plan(is_active) WHERE is_active = 1;
CREATE TABLE IF NOT EXISTS billing_payment (
  payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
  internal_reference TEXT NOT NULL UNIQUE,
  user_id INTEGER NOT NULL CHECK (user_id > 0),
  plan_id TEXT NOT NULL REFERENCES billing_plan(plan_id),
  duration_days INTEGER NOT NULL CHECK (duration_days > 0),
  telegram_payment_payload TEXT NOT NULL UNIQUE CHECK (length(telegram_payment_payload) BETWEEN 16 AND 128),
  telegram_charge_id TEXT UNIQUE,
  currency TEXT NOT NULL CHECK (currency = 'XTR'),
  total_amount INTEGER NOT NULL CHECK (total_amount > 0),
  status TEXT NOT NULL CHECK (status IN ('PENDING','PAID','REVIEW','EXPIRED','CANCELLED','REFUNDED')),
  payer_user_id INTEGER, received_currency TEXT, received_amount INTEGER,
  precheckout_ok_at TEXT,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL, paid_at TEXT, updated_at TEXT NOT NULL,
  fulfilled_at TEXT                                                  -- worker addition: set in the same batch that grants time; gates every effect so a duplicate update is a no-op
);
CREATE INDEX IF NOT EXISTS billing_payment_user ON billing_payment(user_id, created_at);
CREATE INDEX IF NOT EXISTS billing_payment_status ON billing_payment(status, expires_at);
CREATE UNIQUE INDEX IF NOT EXISTS billing_one_pending_per_user ON billing_payment(user_id) WHERE status = 'PENDING';   -- worker addition: no check-then-insert race without interactive transactions
CREATE TRIGGER IF NOT EXISTS billing_payment_no_delete BEFORE DELETE ON billing_payment BEGIN SELECT RAISE(ABORT, 'payments cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS billing_payment_immutable BEFORE UPDATE OF payment_id, internal_reference, user_id, plan_id, duration_days, telegram_payment_payload, currency, total_amount, created_at ON billing_payment
  BEGIN SELECT RAISE(ABORT, 'payment identity fields are immutable'); END;
CREATE TRIGGER IF NOT EXISTS billing_payment_status_guard BEFORE UPDATE OF status ON billing_payment
  WHEN (OLD.status = 'PAID' AND NEW.status NOT IN ('PAID','REFUNDED')) OR (OLD.status = 'REFUNDED' AND NEW.status <> 'REFUNDED')
    OR (OLD.status = 'REVIEW' AND NEW.status NOT IN ('REVIEW','REFUNDED'))
  BEGIN SELECT RAISE(ABORT, 'illegal payment status change'); END;
CREATE TRIGGER IF NOT EXISTS billing_payment_charge_once BEFORE UPDATE OF telegram_charge_id ON billing_payment
  WHEN OLD.telegram_charge_id IS NOT NULL AND NEW.telegram_charge_id IS NOT OLD.telegram_charge_id
  BEGIN SELECT RAISE(ABORT, 'charge id is write-once'); END;
CREATE TABLE IF NOT EXISTS billing_membership (
  membership_id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL UNIQUE CHECK (user_id > 0),
  plan_id TEXT NOT NULL REFERENCES billing_plan(plan_id),
  status TEXT NOT NULL CHECK (status IN ('INACTIVE','PENDING_PAYMENT','ACTIVE','EXPIRING_SOON','EXPIRED','CANCELLED','REFUNDED','SUSPENDED')),
  source TEXT NOT NULL DEFAULT 'PAYMENT' CHECK (source IN ('PAYMENT','ADMIN_GRANT')),
  starts_at TEXT, expires_at TEXT, cancelled_at TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS billing_membership_expiry ON billing_membership(status, expires_at);
CREATE TABLE IF NOT EXISTS billing_entitlement (
  entitlement_id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL CHECK (user_id > 0),
  entitlement_type TEXT NOT NULL CHECK (entitlement_type = 'PREMIUM'),
  status TEXT NOT NULL CHECK (status IN ('ACTIVE','EXPIRED','REVOKED')),
  granted_at TEXT NOT NULL, expires_at TEXT NOT NULL, revoked_at TEXT,
  UNIQUE (user_id, entitlement_type)
);
CREATE TABLE IF NOT EXISTS billing_refund (
  refund_id INTEGER PRIMARY KEY AUTOINCREMENT,
  payment_id INTEGER NOT NULL REFERENCES billing_payment(payment_id),
  requested_by INTEGER NOT NULL,
  reason TEXT NOT NULL CHECK (length(reason) <= 500),
  status TEXT NOT NULL CHECK (status IN ('REQUESTED','UNDER_REVIEW','APPROVED','REJECTED','PROCESSING','COMPLETED','FAILED')),
  telegram_charge_id TEXT NOT NULL,
  processed_by INTEGER, last_error TEXT,
  requested_at TEXT NOT NULL, updated_at TEXT NOT NULL, completed_at TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS billing_refund_one_live ON billing_refund(payment_id) WHERE status IN ('REQUESTED','UNDER_REVIEW','APPROVED','PROCESSING','COMPLETED','FAILED');
CREATE TABLE IF NOT EXISTS billing_access_provisioning (
  provisioning_id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL CHECK (user_id > 0),
  membership_id INTEGER NOT NULL REFERENCES billing_membership(membership_id),
  telegram_channel_id TEXT NOT NULL,
  invite_link TEXT, invite_link_reference TEXT,
  status TEXT NOT NULL CHECK (status IN ('LINK_ISSUED','JOINED','REVOKED','REMOVED','FAILED')),
  link_expires_at TEXT, created_at TEXT NOT NULL, provisioned_at TEXT, revoked_at TEXT, last_error TEXT
);
CREATE INDEX IF NOT EXISTS billing_prov_user ON billing_access_provisioning(user_id, status);
CREATE UNIQUE INDEX IF NOT EXISTS billing_prov_link ON billing_access_provisioning(invite_link) WHERE invite_link IS NOT NULL;
CREATE TABLE IF NOT EXISTS billing_audit_event (
  audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  actor_type TEXT NOT NULL CHECK (actor_type IN ('USER','SYSTEM','ADMIN','TELEGRAM')),
  actor_id TEXT, event_type TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT,
  user_id INTEGER,
  metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS billing_audit_user ON billing_audit_event(user_id, audit_id);
CREATE INDEX IF NOT EXISTS billing_audit_type ON billing_audit_event(event_type, audit_id);
CREATE TRIGGER IF NOT EXISTS billing_audit_no_update BEFORE UPDATE ON billing_audit_event BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS billing_audit_no_delete BEFORE DELETE ON billing_audit_event BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TABLE IF NOT EXISTS billing_outbox (
  outbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
  dedupe_key TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL CHECK (kind IN ('NOTIFY','PROVISION','REVOKE')),
  user_id INTEGER NOT NULL, payload_json TEXT NOT NULL DEFAULT '{}',
  status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','DONE','FAILED')),
  attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at TEXT NOT NULL, last_error TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS billing_outbox_due ON billing_outbox(status, next_attempt_at);
-- Worker-only tables
CREATE TABLE IF NOT EXISTS processed_update (                      -- Telegram update_id dedupe; pruned by cron after 7 days
  update_id INTEGER PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('PROCESSING','DONE')),
  received_at TEXT NOT NULL, finished_at TEXT
);
CREATE TABLE IF NOT EXISTS job_run (                               -- one row per cron run (bounded: pruned to the latest 200)
  run_id INTEGER PRIMARY KEY AUTOINCREMENT, job TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT,
  ok INTEGER, summary_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL);
INSERT OR IGNORE INTO schema_migrations(version,name,applied_at) VALUES (1,'0001_init',strftime('%Y-%m-%dT%H:%M:%SZ','now'));
