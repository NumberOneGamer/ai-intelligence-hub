# 11 Testing and validation

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Executed December 1, 2026, Python 3.10, standard library:
```
cd telegram-bot
python3 -m unittest discover -s tests
# 159 tests, OK, 0 skipped
cd ../research-engine
python3 -m unittest discover -s tests
# 84 tests, OK, 13 skipped (local evidence archive not committed)
```
Bot total: existing 88 regression tests plus 71 Phase 5 tests. Existing no-payment scan updated to no-publishing because Phase 5 now adds offline payment code; expected registered command count changed to 12 for /paysupport. No regression assertions were removed to hide a failure.

Phase 5 suites: Payments 24, Memberships 12, Access 11, Refunds 8, Foundations 8, TransportAndConfig 8. All pass, zero skipped. Count with unittest discovery to verify. Payment-to-entitlement, provider seam, mocked invite/join/removal, refund confirmation/failure/unknown outcome, permissions, migration persistence and transport retry boundaries are exercised. Synthetic payments exist only in temporary test databases and are never inserted into a real database.

All Telegram calls are mocked. Real Stars invoice, precheckout timing, successful payment, refund, invite, join and removal: NOT VERIFIED. No visual client rendering checked. No end-to-end live Phase 4 payment dispatcher exists. No load, concurrent writer, long outage, backup restoration or production migration proof. The outbox is single-worker and at-least-once, not exactly-once messaging.
