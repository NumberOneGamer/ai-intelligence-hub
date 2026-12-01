-- Who verified a claim: the numeric Telegram id of the owner, or NULL for claims not yet verified.
-- The bot writes this only from /verify, which only the owner id can run. Nothing is auto-verified.
ALTER TABLE claim ADD COLUMN verified_by TEXT;
INSERT OR IGNORE INTO schema_migrations(version,name,applied_at) VALUES (4,'0004_claim_verified_by',strftime('%Y-%m-%dT%H:%M:%SZ','now'));
