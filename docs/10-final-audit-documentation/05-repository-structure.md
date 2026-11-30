# 05 Repository structure

```
ai-intelligence-hub/
  README.md                      entry point (updated in Phase 10)
  .gitignore                     ignores .env*, *.db, __pycache__, research archive
  research-engine/               Phase 3. Package `aih`, CLI `python3 -m aih.cli`, tests/, research-data/ (13 tool JSON exports, 9 unpublished drafts, 3 scripts)
  telegram-bot/                  Phase 4 and 5. Package `aihbot`, tests/, premium.env.example
  publishing/                    Phase 6. Package `aihpub`, tests/, publishing.env.example
  admin-dashboard/               Phase 7. Package `aihadmin`, tests/, dashboard.env.example
  security-tests/                Phase 8 regression tests (16), cross-package loader
  docs/
    01-business-foundation.md    Phase 1
    02-content-infrastructure/   Phase 2 (docs only)
    03-ai-research-engine/ ... 09-launch-growth/   one folder per phase, each ends with PHASE-N-REPORT.md
    decisions/                   ADRs 0001 to 0016
    10-final-audit-documentation/  this handover
```

Entry points: bot `python3 -m aihbot`, publishing `python3 -m aihpub`, dashboard `python3 -m aihadmin`, research `python3 -m aih.cli`. All run from inside the component directory. No packaging metadata (`pyproject`, `requirements`) exists; everything is Python 3 standard library.

Not present: CI workflows, Dockerfile, deployment config, lockfiles, a root test runner. Each is a documented gap, not an oversight in this document.

Notes from the Phase 10 review:

- Phase documentation is intentionally preserved as written. Superseded statements are not deleted; doc 03 lists where later documents supersede earlier ones.
- `research-engine/research-data/research.db` and `__pycache__` folders are created by running tests. They are ignored by `.gitignore` and are not tracked.
- The Phase 3 research database (claims, evidence) is not in the repository by design, so claim counts cannot be re-queried from a clean clone.
