# 02 Telegram Stars integration

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Official sources consulted December 1, 2026:
- https://core.telegram.org/bots/payments-stars
- https://core.telegram.org/bots/api/methods/sendinvoice.md
- https://core.telegram.org/bots/api/types/precheckoutquery.md
- https://core.telegram.org/bots/api/types/successfulpayment.md
- https://core.telegram.org/bots/api/methods/answerprecheckoutquery.md
- https://core.telegram.org/bots/api/methods/refundstarpayment.md

Digital membership uses XTR, an empty provider_token and exactly one price item. sendInvoice uses start_parameter=premium to stop forwarded invoices being reusable as pay buttons. The backend still validates the payer ID. Payloads are opaque 192-bit random values, unique in the database, not user-supplied references. Amount and duration are snapshotted before invoice submission. No final Stars price is chosen. The test amount is synthetic, not a business recommendation or conversion from $4.99.

answerPreCheckoutQuery must reach Telegram within 10 seconds. Its transport timeout is 8 seconds and automatic retries are disabled. This does not prove a wall-clock latency SLA: DB lock contention and the future dispatcher still need validation. sendInvoice, refundStarPayment and createChatInviteLink also disable automatic transport retries because a lost response has an ambiguous outcome.

No recurring subscription parameters are sent. Manual renewal is a proposal pending owner approval, not a silent replacement of the Phase 1 recurring revenue goal. No credentials were used. All real operations: NOT VERIFIED.
