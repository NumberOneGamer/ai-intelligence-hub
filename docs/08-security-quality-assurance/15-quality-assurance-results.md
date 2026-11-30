# 15 Quality assurance results

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Run each suite from its directory with `python3 -m unittest discover -s tests` (Phase 8 suite: `cd security-tests && python3 -m unittest discover -s .`).

| Suite | Baseline (6f74932) | After Phase 8 | Class |
| --- | --- | --- | --- |
| research-engine | 84 OK, 13 skipped | 84 OK, 13 skipped | REAL UNIT plus MOCKED INTEGRATION (skips are data-dependent, NOT VERIFIED why beyond the skip marker) |
| telegram-bot | 159 OK | 159 OK | REAL UNIT plus MOCKED INTEGRATION |
| publishing | 81 OK | 81 OK (one test updated, see doc 09) | REAL UNIT plus MOCKED INTEGRATION |
| admin-dashboard | 126 OK (~41 s) | 126 OK | REAL UNIT |
| security-tests (new) | n/a | 16 OK | REAL UNIT and MOCKED INTEGRATION |
| Total | 450 | 466 | |

Regression tests were shown to fail on the pre-fix code (13 of 16 failed or errored) and pass on the fixed code. Exact final results are in PHASE-8-REPORT.md section 11.
