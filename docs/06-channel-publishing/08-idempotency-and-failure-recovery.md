# 08 Idempotency and failure recovery

Duplicate publication is treated as a critical risk. Controls:

1. **Job dedupe** - `pub_job.dedupe_key = pub:<publication_id>:v<content_version>` is UNIQUE: one live job per
   approved version. A material edit creates a new version (and any new job) while the old job was cancelled.
2. **Atomic claim** - the worker claims with `UPDATE ... SET status='RUNNING' WHERE job_id=? AND status='QUEUED'`;
   a zero rowcount means another worker owns it. Duplicate execution tested.
3. **Target idempotency** - one row per (publication, target_type); sends happen only from PENDING/FAILED; SENT rows
   are never resent. A repeated worker pass sends nothing.
4. **Ambiguous Telegram outcomes** - if the client got no response after the request may have reached Telegram
   (timeout/network), the target becomes UNCERTAIN and the job UNCERTAIN: no blind resend. The operator investigates
   in the channel and calls `resolve_uncertain(target, 'sent', message_id)` (records reality) or `'unsent'`
   (requeues). Exactly-once delivery is NOT claimed; Telegram does not provide it.
5. **Retries** - RETRYABLE failures (429/5xx) requeue with exponential backoff up to `max_attempts`; PERMANENT
   failures (4xx) never retry; exhaustion marks the job FAILED and the publication PUBLISH_FAILED.
6. **Crash recovery** - `recover_interrupted` requeues stale RUNNING jobs; SENDING targets with a message id are
   SENT, without one PENDING.
7. **Partial multi-channel** - each target is processed independently; a publication is PUBLISHED only when every
   target is SENT; partial results are recorded per target and never reported as fully published.

```
failure recovery:
  send -> SENT | RETRYABLE -> backoff -> send ...
             | UNCERTAIN -> operator reconcile -> SENT (with real message id) | PENDING -> retry
             | PERMANENT -> FAILED -> admin retry_job (after fixing the cause)
```
