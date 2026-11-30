# 0004 - PostgreSQL as the persistence approach (recommendation)

- **Date:** 2026-11-30
- **Status:** Proposed (requires owner approval; not yet accepted)

## Context

Phase 1 section 12 lists "self-hosted PostgreSQL" in the budget but no decision record selects a database. Phase 2 needs a persistence assumption to write an implementation-ready schema specification.

## Decision proposed

Use PostgreSQL as the system of record for content, claims, sources, evaluations and audit. Language, framework, ORM, migration tool, hosting and backup storage remain undecided (deferred decisions D-1 and D-2 in [12](../02-content-infrastructure/12-database-and-implementation-spec.md)). Redis stays optional, as in Phase 1.

## Consequences

- The Phase 2 schema uses PostgreSQL features (partial indexes, `jsonb`, arrays, check constraints, full-text search).
- If the owner selects another store, document 12 and the constraints in it need rework; the logical model in documents 02 to 07 stays valid.
- Operating a database server must fit the Phase 1 budget of $5 to $10 per month (not verified in Phase 2).
