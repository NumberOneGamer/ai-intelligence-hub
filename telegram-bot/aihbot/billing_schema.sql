-- Phase 5 billing persistence. Same SQLite file as Phase 3 and 4 (ADR 0004 and 0006 are Proposed; see ADR 0013).
-- All timestamps are UTC ISO strings. Table names carry a billing_ prefix because Phase 3 already owns audit_event.
PRAGMA foreign_keys = ON;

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
CREATE UNIQUE INDEX IF NOT EXISTS billing_one_active_plan ON billing_plan(is_active) WHERE is_active = 1;   -- one paid tier only

CREATE TABLE IF NOT EXISTS billing_payment (
  payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
  internal_reference TEXT NOT NULL UNIQUE,
  user_id INTEGER NOT NULL CHECK (user_id > 0),                      -- Telegram user id the invoice was made for (deliberately NOT a FK: payment history outlives bot_user)
  plan_id TEXT NOT NULL REFERENCES billing_plan(plan_id),
  duration_days INTEGER NOT NULL CHECK (duration_days > 0),         -- snapshot, so a later plan change cannot rewrite history
  telegram_payment_payload TEXT NOT NULL UNIQUE CHECK (length(telegram_payment_payload) BETWEEN 16 AND 128),
  telegram_charge_id TEXT UNIQUE,
  currency TEXT NOT NULL CHECK (currency = 'XTR'),
  total_amount INTEGER NOT NULL CHECK (total_amount > 0),           -- expected Stars (snapshot)
  status TEXT NOT NULL CHECK (status IN ('PENDING','PAID','REVIEW','EXPIRED','CANCELLED','REFUNDED')),
  payer_user_id INTEGER,                                            -- who Telegram says paid (set on a successful_payment update)
  received_currency TEXT, received_amount INTEGER,                  -- what Telegram says was paid (set on a successful_payment update)
  precheckout_ok_at TEXT,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL, paid_at TEXT, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS billing_payment_user ON billing_payment(user_id, created_at);
CREATE INDEX IF NOT EXISTS billing_payment_status ON billing_payment(status, expires_at);
-- History is append-only in spirit: no deletes, immutable identity fields, one-way status moves.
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
  requested_by INTEGER NOT NULL,                                    -- Telegram user id (user request) or admin id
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
  invite_link TEXT,                                                 -- needed to revoke; never logged, masked in admin views
  invite_link_reference TEXT,                                       -- short hash for logs and admin views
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
  user_id INTEGER,                                                  -- Telegram user the event concerns, for search
  metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS billing_audit_user ON billing_audit_event(user_id, audit_id);
CREATE INDEX IF NOT EXISTS billing_audit_type ON billing_audit_event(event_type, audit_id);
CREATE TRIGGER IF NOT EXISTS billing_audit_no_update BEFORE UPDATE ON billing_audit_event BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS billing_audit_no_delete BEFORE DELETE ON billing_audit_event BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;

CREATE TABLE IF NOT EXISTS billing_outbox (                         -- external Telegram calls that must follow a committed state change
  outbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
  dedupe_key TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL CHECK (kind IN ('NOTIFY','PROVISION','REVOKE')),
  user_id INTEGER NOT NULL, payload_json TEXT NOT NULL DEFAULT '{}',
  status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','DONE','FAILED')),
  attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at TEXT NOT NULL, last_error TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS billing_outbox_due ON billing_outbox(status, next_attempt_at);
