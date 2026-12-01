# 0006 - Phase 3 research engine stack: Python standard library and SQLite

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it.

## Context

The Phase 3 brief allows the first code in the repository, for research and content preparation only. Proposed ADR 0004 recommends PostgreSQL for persistence, but it is not yet approved and the owner has not answered it. The engine needs a working store now to produce real research this phase.

## Decision proposed

Build the Phase 3 engine in Python 3 using only the standard library, with SQLite as the store. The schema mirrors the Phase 2 database specification table for table, so a later port to PostgreSQL is a mechanical migration, not a redesign. No external packages, no framework, no paid service.

## Consequences

- Zero cost and zero install friction; tests run anywhere with `python -m unittest`.
- Single-operator assumption holds; there is no concurrency story for multiple simultaneous writers.
- If ADR 0004 is approved, a migration ADR and script are needed; claim IDs and history carry over unchanged.
- If the owner rejects this ADR, the code still runs and the data exports (`research-data/tools/*.json`) are stack-neutral.

## If rejected

Port `aih/db.py` and `aih/schema.sql` to PostgreSQL per ADR 0004 before further research; the rest of the engine is storage-agnostic except the SQL dialect in `db.py` and `claims.py`.
