# 20 Final maintenance roadmap

This is a list of suggestions for the owner to consider, not a new phase and not a plan that has been authorized. Phase 10 is the last planned phase. Nothing below starts without the owner's explicit go-ahead.

1. Owner decisions first: OD-02, 06, 07, 08, 11, 14, 22 (see doc 17).
2. If he wants paid launch: engineering fixes for L-01 (durable receipt inbox, ack after persist), L-02, L-03 (expiration worker), L-04, L-06 (migration test on a copy), then a minimal real Stars test he approves.
3. Verify the first 6 tool profiles by hand with the `verify` command so the bot has something to show.
4. Add a basic CI test workflow, a root test script and a linter (OD-21, OD-25).
5. Unify `AIH_DB` defaults (OD-24); add schema versioning (TD-06).
6. Deploy plan: loopback dashboard behind HTTPS proxy, service files, scheduled backup with a tested restore.
7. Independent security review once L-01 is fixed and before real money.
8. Keep ADR statuses and docs current when anything above changes.
