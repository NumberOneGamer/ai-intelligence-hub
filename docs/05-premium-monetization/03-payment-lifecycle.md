# 03 Payment lifecycle

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

`PaymentService.start_checkout` writes PENDING before returning invoice parameters. It reuses an unexpired pending record for the same user. No API is called by this service.

Payment states:
- PENDING -> PAID after a matching successful_payment and previous precheckout approval.
- PENDING -> EXPIRED by the invoice sweep, or CANCELLED after an invoice-send failure.
- PENDING/EXPIRED/CANCELLED -> REVIEW if a received payment has mismatched identity, currency, amount or missing precheckout approval.
- EXPIRED/CANCELLED -> PAID is permitted only for a matching receipt with prior precheckout approval, to handle a delayed receipt after money moved.
- PAID/REVIEW -> REFUNDED only after a confirmed controlled refund.
- PAID and REFUNDED cannot be rewritten to pending or deleted. Charge ID is unique and write-once.

Precheckout verifies payload, exact user ID, currency XTR, integer amount, PENDING status, expiry and suspension. Duplicate matching precheckout calls are idempotent validations, not new authorizations or activations. Successful payment compares all recorded fields, rejects charge reuse across records, and does not add time or duplicate payment audit on exact receipt replay. Unexpected second charges produce a review event, no extra time.

The transaction is BEGIN IMMEDIATE. No nested transaction may silently commit unrelated changes. On a failure activation rolls back, and a replay can retry. External operations are queued transactionally.

NOT IMPLEMENTED: durable incoming-update inbox, dispatcher payment routing, persistence of unmatched receipts beyond audit metadata, robust recovery of a second unexpected charge through a first-class payment record. Never advance a production polling offset past an unpersisted payment receipt. These are deployment blockers, not claimed solved by the outbox.
