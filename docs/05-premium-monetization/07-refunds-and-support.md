# 07 Refunds and support

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

States and service transitions:
```
REQUESTED -> UNDER_REVIEW or REJECTED
UNDER_REVIEW -> APPROVED or REJECTED
APPROVED -> PROCESSING
PROCESSING -> COMPLETED or FAILED
FAILED -> PROCESSING through an explicit admin retry
REJECTED and COMPLETED are terminal
```
Only an allowlisted admin can review or process. Requesters can target only their own payment; duplicate open/completed requests are constrained. Original payment records survive. refundStarPayment needs payer user_id and telegram_payment_charge_id and must return True before completion. Timeout/unknown response remains PROCESSING, never completed and never blindly retried. A Telegram confirmation followed by DB failure is an unresolved recovery case; do not fabricate completion.

No refund entitlement policy is selected. Refund execution needs both the disabled-by-default processing flag and an explicitly supplied policy callback. That callback must adjust membership/entitlement and queue channel revocation in the same transaction. The only supplied example policy is a synthetic test fixture, not product behavior. This avoids silently subtracting an old refunded period from an unrelated later paid period. No production policy exists.

/paysupport extends the existing dispatcher and gives the configured contact, relevant payment issue categories, and a warning not to send passwords, codes, OTPs or payment credentials. Paid membership remains unavailable. Refund request submission through the bot and final merchant terms are blocked, not shipped. Support contact, response staffing and refund policy require owner decisions.

**Update 2026-12-01:** the owner asked for the refund policy after Phase 10 and set support to a 24-hour reply. The draft policy and the Telegram rules behind it: [02 refund policy draft](../11-owner-policies/02-refund-policy-draft.md). Support contact: @M4vx_1. No production policy exists yet; refund execution is still disabled by default.
