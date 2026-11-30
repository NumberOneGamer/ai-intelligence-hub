# Research Engine (Phase 3)

Researches AI tools against official sources, tracks every claim with quote-level evidence, and generates unpublished drafts on the Phase 2 templates. Python 3 standard library only; SQLite store; no install step.

Documentation: `../docs/03-ai-research-engine/` (architecture in 02, operations guide in 06, report in PHASE-3-REPORT.md).

## Rules that hold everywhere

- Only a human sets a claim VERIFIED, and only through `verify --reviewer human:<name> --i-opened-the-source`. AI output is PROPOSED at best.
- Every number in a claim statement must appear in a quoted evidence excerpt.
- Drafts are DRAFT_UNPUBLISHED. There is no publish path.
- No API keys in the repo. The optional AI provider reads environment variables only and defaults to off with a $0 spending cap.

## Quick start

```sh
cd research-engine
python3 -m unittest discover -s tests          # 84 tests
python3 -m aih.cli --db research-data/research.db claims TL-0002
python3 research-data/stats.py                 # verification statistics
```

Environment: `AIH_DB` (default db path), `AIH_OPERATOR` (audit label), `AIH_LLM_*` (optional provider, see ADR 0008). Full command list: `../docs/03-ai-research-engine/06-research-operations-guide.md`.

## Layout

- `aih/` engine modules (fetch, sources, dedupe, claims, extraction, drafts, cli)
- `tests/` 84 tests across 5 files
- `research-data/` seed script, stats, draft generator, tool JSON exports, drafts; `archive/` and `*.db` are local-only (gitignored)
