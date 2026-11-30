# 13 Testing and quality baseline

Executed 2026-12-01 between 01:50 and 01:55 Cairo (UTC+2) on commit `e6156d5`, Python 3.10.12, Linux sandbox, framework `unittest` (standard library). No test was edited, skipped or loosened in Phase 10. All runs started from a fresh clone.

| Suite | Exact command | Total | Passed | Failed | Errors | Skipped | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Research engine | `cd research-engine && python3 -m unittest discover -s tests` | 84 | 71 | 0 | 0 | 13 | REAL UNIT (SQLite in memory). The 13 skips are `test_real_data.py` tests that need the real research database, which is not in the repo |
| Telegram bot and billing | `cd telegram-bot && python3 -m unittest discover -s tests` | 159 | 159 | 0 | 0 | 0 | REAL UNIT plus MOCKED INTEGRATION (fake Telegram client). Billing tests are MOCKED INTEGRATION |
| Publishing | `cd publishing && python3 -m unittest discover -s tests` | 81 | 81 | 0 | 0 | 0 | MOCKED INTEGRATION (fake Telegram), REAL UNIT for state machine and store |
| Admin dashboard | `cd admin-dashboard && python3 -m unittest discover -s tests` | 126 | 126 | 0 | 0 | 0 | REAL UNIT; web layer exercised through WSGI calls; all data SYNTHETIC. Takes about 58 s (scrypt) |
| Security regression | `python3 -m unittest discover -s security-tests` (repo root) | 16 | 16 | 0 | 0 | 0 | REAL UNIT regression tests for P8-F01 to F08 |
| **Total** | | **466** | **453** | **0** | **0** | **13** | |

Notes: output includes a logged "outbox job error" line and a ResourceWarning; both are expected test output and not failures. The bot test run printed a JSON shutdown log line, also expected.

## Other checks

| Check | Result | Classification |
| --- | --- | --- |
| Python compile of every file (`python3 -m compileall -q .`) | OK | STATIC ANALYSIS (syntax only) |
| Linting, type checking | NOT TESTED (no linter or type checker is installed or configured in the repo) | NOT TESTED |
| Dependency vulnerability scan | Not applicable: no third-party packages (`check_docs.py` import scan shows only stdlib and local modules) | STATIC ANALYSIS |
| Migration validation | Schemas apply cleanly to an empty in-memory database (done by `generate_reference.py`) and to a temp file via `init-db` commands. Not run on a production-like database | REAL INTEGRATION (SQLite, empty DB); production-like NOT TESTED |
| Markdown links | 364 internal links checked by `check_docs.py`; see PHASE-10-REPORT for the final number | STATIC ANALYSIS |
| JSON validity | 13 research JSON files parse | STATIC ANALYSIS |
| Mermaid diagrams | Not rendered. Syntax was written from generated data and not visually checked | NOT TESTED |
| Real Telegram, real payments, real LLM, real channel posting, load, browser rendering of the dashboard | none run | NOT TESTED |

No coverage percentage is reported because no coverage tool was run.

## Limitations

The suites run one after another from separate directories (no root runner). Test counts in older READMEs (88 for the bot) are Phase 4 baselines; 159 is current. Tests that pass prove the mocked behavior, not behavior against Telegram.
