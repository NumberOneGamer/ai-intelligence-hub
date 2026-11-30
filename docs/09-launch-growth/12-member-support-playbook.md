# 12 Member support playbook

Status: **procedure draft. Not exercised.** Support intake today: `/support` and `/paysupport` exist in the bot, but `AIH_SUPPORT_CONTACT` is unset, so they show "not configured yet". No ticket log exists. The owner is the only support person (ADR 0005, editors: owner only).

## Rules
1. Never ask for Telegram login codes, passwords, card or payment credentials, or any personal data beyond what is listed below.
2. Do not promise a response time. Use "we reply as soon as we can". Decide a number only after the owner confirms he can keep it (OD-11).
3. Every refund, access grant, access removal and correction is recorded in a log (see Audit).
4. Refunds follow the policy the owner confirms (OD-06). The recorded draft: full refund for duplicate payment, non-delivery after contact, confirmed technical failure, legal requirement; other cases are reviewed.

## Intake and diagnostics
Intake: member messages the support contact (to be set) after `/paysupport`. Ask only for: Telegram user ID (shown in `/account`), approximate payment date and time with timezone, what they expected, what they saw, screenshot with nothing sensitive. Do not ask for the Star transaction ID unless Telegram's record needs it, and never for payment credentials.

Ticket fields (a simple table or sheet kept by the owner, private): ID, date, Telegram user ID, category, status (OPEN, WAITING_MEMBER, RESOLVED, REFUNDED), action taken, owner note, closed date.

## Procedures

| Case | Check | Action | Escalate |
| --- | --- | --- | --- |
| Payment not recognized | Telegram Star transaction list; billing store payment record by user ID and time | If paid in Telegram and no record, treat as incident (L-01 class): record manually, grant access for the paid period, then fix the cause | Always to owner and into the incident log |
| Duplicate payment | Two payments for the same period | Refund the later one in full; confirm with member | owner approves any refund |
| Missing Premium access | Membership status and expiry; join request log; channel membership | Re-issue a single-use invite; confirm the member joined with the same Telegram account | Technical failure if repeat |
| Expired membership | Expiry date | Explain; offer renewal. Late renewal restarts from payment per recorded policy | no |
| Renewal question | Current expiry | Explain: early renewal adds 30 days to current end date, no auto-renewal | no |
| Cancellation request | none | Nothing to cancel with manual renewal; confirm access until expiry; stop reminders if they ask | no |
| Refund request | Reason, date, whether content was received | Apply the policy; change of mind is reviewed within 7 days per draft terms | owner decides |
| Incorrect account linking | Telegram user ID versus the paying account | Never move access without confirming from the paying account; do not share one account's data with another | owner |
| Content correction report | Tool name, claim, source URL | Re-verify, fix, post a dated correction, log it | editor (owner) |
| Technical failure | Logs, health check | Follow the handbook (doc 13) | owner |
| Privacy and deletion request | Telegram user ID | Delete via the bot's delete-my-data path or manually; billing records follow OD-08 | owner |

## Templates (plain, no promises)
**Acknowledgement:** Thanks for writing. I have your message and I am looking into it. To check, please send your Telegram user ID (shown in /account) and the date of the payment. Please do not send passwords or login codes.
**Resolved, access fixed:** Your access is fixed. Here is a new invite link for the Premium channel. It works once. If it does not, tell me what you see.
**Duplicate refund:** You were charged twice for the same period. I have refunded the second payment in full. It may take a short time to show in your Stars balance.
**Refund declined:** I reviewed your request. We cannot refund this one under our terms because [reason]. If you think this is wrong, reply and tell me why.
**Correction notice (channel):** Correction, [date]: we said [wrong fact]. The correct fact is [fact], checked against [source]. Thanks to the reader who reported it.

## Escalation and ownership
Owner is the only responder. If the owner is unavailable more than [N] days (OD-11), pause sales and say so in the channel. Escalate to Telegram only for platform-level issues.

## Audit
Keep for each refund or manual access change: who, when, why, payment ID, and the ticket ID. The admin dashboard audit log (Phase 7) records admin actions; confirm it is on for real data before use.
