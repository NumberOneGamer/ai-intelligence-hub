# Phase 6: Channel & Publishing System

Backend services that turn approved, verified editorial content into controlled, traceable publications on the
public Telegram channel and the private Premium Telegram channel. Python 3 standard library only; same SQLite file
as Phases 3-5; no framework, no paid dependency.

**Nothing here publishes on its own.** Production sending requires `AIH_PUB_ENABLED=true`, a real bot token,
configured channels, and content that passed eligibility plus human admin approval. See
[docs/06-channel-publishing/](../docs/06-channel-publishing/) for architecture, workflow, state machine,
idempotency, configuration, testing and the phase report.

## Layout

- `aihpub/schema.sql` - additive publishing tables (`pub_*`); research, bot and billing tables are read-only for this package (enforced by `aihpub.store.write`).
- `aihpub/service.py` - editorial pipeline: draft, review, human approval, scheduling, cancellation, versioning.
- `aihpub/eligibility.py` - Phase 3 evidence checks; an honest empty queue when nothing qualifies.
- `aihpub/worker.py` - queue processing, retries, crash recovery, idempotency, ambiguous-outcome handling.
- `aihpub/publisher.py` - Telegram send/edit outcome classification (plain text, no parse_mode).
- `aihpub/channels.py` - channel config and permission health checks; Phase 5 entitlement boundary check.
- `aihpub/corrections.py` - maintenance and correction workflow.
- `aihpub/admin.py` - service-level admin foundations (no dashboard; that is Phase 7).
- `aihpub/cli.py` - operator commands: `init-db`, `check`, `queue`, `failed`, `health`, `worker-once`.

## Tests

```
cd publishing && python3 -m unittest discover -s tests
```

81 tests, all mocked: no real Telegram, no real channel, no real content, no real payments.
