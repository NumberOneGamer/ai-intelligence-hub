# 14 Dependency and supply chain audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- All four packages use only the Python 3.10 standard library. There is no `requirements.txt`, lockfile or package manifest, so no third-party dependency can be scanned. A vulnerability scanner (pip-audit, OSV) does not apply. This is **not** a claim that the project is vulnerability free: the Python runtime and OS packages are outside this repo and NOT VERIFIED.
- No CI directory (`.github`) exists, so no automated test run or dependency update check runs on push. Recommended next action: add CI that runs the five test commands.
- Research data JSON files are loaded by tests with `json.load`; no code execution from data (STATIC ANALYSIS: no eval, exec, pickle, subprocess with user input).
- Tests call `git status` via subprocess (`test_phase_integrity`), which fails on a dirty working tree; it passes on a clean checkout.
