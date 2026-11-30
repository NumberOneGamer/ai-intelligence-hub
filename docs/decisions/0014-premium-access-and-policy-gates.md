# 0014 Premium access and policy decisions

Date: 2026-12-01
Status: Accepted 2026-12-01 (owner-delegated). Policy values are in docs/06-channel-publishing/16-owner-delegated-decisions-2026-12-01.md; production stays gated.

## Choices requiring owner approval
- Exact Stars amount, duration, economics and customer terms. Do not convert $4.99 using a guessed exchange rate.
- Renewal: one-off fixed periods with explicit purchases (current offline prototype) versus Telegram recurring subscriptions. The former is simpler, but not automatic recurring billing. Recommend review before choosing; no launch selected.
- Access: join-request links tied to numeric Telegram identity versus member_limit=1 links. Recommend join requests because a forwarded one-member link can otherwise be used by the wrong person. Short-lived links plus backend approval are tested offline.
- Refund entitlement: revoke all access, remove remaining time from the refunded period, or a period ledger that preserves unrelated purchases. Recommend a period ledger before handling historic-period refunds. There is intentionally no default policy callback; only a test fixture.
- Financial retention and account deletion: preserve audit/payment evidence while deleting preferences, with a legally appropriate retention period. No period is chosen.

## Consequences
No payment UI, automatic renewal, refund execution, production migration or channel operation is enabled. Terms acceptance, durable receipt recovery, authenticated admin exposure and single-worker supervision must be reviewed and completed before launch. These decisions do not authorize Phase 6.
