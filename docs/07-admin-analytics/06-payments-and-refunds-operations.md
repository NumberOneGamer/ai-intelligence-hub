# 06 Payments and refunds operations

Currency: Telegram Stars (XTR) only. No conversion to USD or any currency anywhere; the metric dictionary says so.

Classification: PAID and REFUNDED are confirmed; PENDING (invoice) and REVIEW (ambiguous, unmatched) are labelled "not revenue". EXPIRED and CANCELLED are failed attempts.

Refunds: view and review through `RefundService` (start, approve, reject). A refund can never be marked completed from the dashboard. Processing (the Telegram call) is disabled: no client is wired and the refund policy is PENDING owner decision. `refund_process` raises a refusal and leaves status unchanged. Ambiguous PROCESSING refunds are surfaced as a count.

Duplicate charge ids are impossible (database unique constraint, tested). Payload and charge id are hidden from ADMIN; charge id visible to OWNER only.

NOT VERIFIED: live Stars payments, live refunds, real reconciliation. Data origin: every test uses SYNTHETIC rows inserted by SQL into in-memory databases. No real user, payment or channel data exists in this repository.
Tests: `tests/test_finance.py` (20).
