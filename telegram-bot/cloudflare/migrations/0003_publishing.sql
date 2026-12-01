-- Publishing queue for the two channels. One row per post. Sending is off unless PUB_ENABLED=true.
CREATE TABLE IF NOT EXISTS pub_post (
  post_id INTEGER PRIMARY KEY AUTOINCREMENT,
  subject_slug TEXT NOT NULL,
  channel_key TEXT NOT NULL CHECK (channel_key IN ('public','premium')),
  body TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 4000),
  status TEXT NOT NULL CHECK (status IN ('DRAFT','QUEUED','SENDING','PUBLISHED','FAILED','UNKNOWN','UNPUBLISHED','CANCELLED')),
  created_by INTEGER NOT NULL, approved_by INTEGER, approved_at TEXT,
  message_id INTEGER, published_at TEXT, unpublished_at TEXT, last_error TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pub_post_due ON pub_post(status, post_id);
-- never two live posts of the same subject in the same channel
CREATE UNIQUE INDEX IF NOT EXISTS pub_post_one_live ON pub_post(subject_slug, channel_key) WHERE status IN ('DRAFT','QUEUED','SENDING','PUBLISHED','UNKNOWN');
INSERT OR IGNORE INTO schema_migrations(version,name,applied_at) VALUES (3,'0003_publishing',strftime('%Y-%m-%dT%H:%M:%SZ','now'));
