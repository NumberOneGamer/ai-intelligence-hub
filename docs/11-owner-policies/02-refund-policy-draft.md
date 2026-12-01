# 02 Refund policy: DRAFT for owner approval, not legal advice

**Status: working text, 2026-12-01 03:50 Cairo. Owner asked for the final version ("اعملها"); values he gave are applied (250 Stars / 30 days, 24h support, @M4vx_1). NOT lawyer-reviewed (NOT VERIFIED legally). The 7-day change-of-mind window was confirmed by the owner on 2026-12-01 at 03:55 Cairo (relayed by the main agent).** Earlier status: draft, 2026-12-01. Written because the owner asked for it after Phase 10 ("الـ refund: أعملها بعد ما
Phase 10 يخلص", WhatsApp 01:53 Cairo). It is **not legal advice and has not been reviewed by a lawyer**. It records
what Telegram's own rules say (verified from Telegram's pages on 2026-12-01) and proposes a policy on top of them.
The owner has not approved the policy text yet, and nothing here is wired into the bot: refunds are still disabled by
default in code ([07](../05-premium-monetization/07-refunds-and-support.md)).

## Part A: what Telegram's rules actually say

All sources read 2026-12-01.

| # | Rule | Source |
| --- | --- | --- |
| A1 | **All sales of Telegram Stars are final.** "Telegram does not issue refunds for unwanted or unintentional purchases of Stars." So a buyer cannot get Stars back from Telegram because they changed their mind. | Telegram Stars Terms of Service, §3: https://telegram.org/tos/stars/ |
| A2 | **The bot developer can refund a purchase in full, at no penalty,** when the bot fails to deliver "as advertised and within the agreed-upon timeframe". | Stars Terms §3.1; Bot Platform Developer Terms §6.2.1: https://telegram.org/tos/bot-developers |
| A3 | **Every bot that sells digital goods must answer `/paysupport`** and process payment requests, and must "provide customer support in a timely fashion". | Bot Developer Terms §6.2.1; Bot Payments FAQ: https://core.telegram.org/bots/payments-stars |
| A4 | **Telegram will not mediate.** Disputes are between the developer and the buyer. Telegram disclaims liability and the developer indemnifies it. | Bot Developer Terms §6.2.1 |
| A5 | **The money comes out of the developer's balance.** A refund is "deducted from your TPA's balance". A chargeback the buyer starts with Apple or Google is also deducted from the bot's balance and is "outside of Telegram's control". | Bot Developer Terms §6.2.1 and §6.2.4; Bot API `StarTransaction`: https://core.telegram.org/bots/api/types/startransaction.md |
| A6 | **Ignoring legitimate disputes is penalised:** Stars debited from the balance, removal of the bot, a public SCAM label, termination of the Telegram account. | Bot Developer Terms §6.2.1 |
| A7 | **The refund method is `refundStarPayment`**, with the payer's `user_id` and the `telegram_payment_charge_id` stored from the successful payment. It refunds that payment in Stars and returns `True`. | https://core.telegram.org/bots/api/methods/refundstarpayment.md |
| A8 | **If the developer refuses a legitimate refund, the buyer can report it to Telegram:** take the transaction id from Settings → Your Stars and submit a report. | Stars Terms §3.1 |
| A9 | **21 days is not a refund deadline.** "For technical reasons, Stars in your balance may not become available for advertising credits or rewards for up to 21 days after their receipt." That is a hold on the developer's balance, not a limit on refunds. | Bot Developer Terms §6.2.4 |

Consequences for us:

- A refund is **our money**, taken from the bot's Stars balance. Every refund is a real cost, not a Telegram chargeback.
- Refusing a legitimate claim risks the bot and the owner's Telegram account (A6). That risk is larger than the price of one 30-day period.
- Because A1 makes Stars final for the buyer, **our policy is the only route to a refund** a buyer has. It has to be reachable and honest.

## Part B: proposed policy text (for the terms and for `/paysupport`)

Draft wording, plain English, for the owner to approve or edit.

> **Refunds for AI Insider (250 Stars per 30 days)**
>
> **Full refund, no argument.** We refund the full 250 Stars if:
> 1. you were charged twice for the same period;
> 2. you paid and did not get access to the Premium channel within 24 hours, and support could not fix it;
> 3. a confirmed technical fault on our side stopped you from using what you paid for, and we could not fix it within 24 hours;
> 4. we end the service before your period ends (we refund the unused full days);
> 5. the law where you live gives you a refund we cannot exclude.
>
> **Change of mind.** Contact us within 7 days of payment. We review every request. If you have already used the
> Premium content, we may refuse, except where the law gives you a right. If you have not used it, we normally refund.
>
> **EU and UK buyers.** You may have a 14-day right to withdraw from a digital-content purchase. That right ends when
> delivery starts if you gave clear consent and acknowledged that you lose it. We show that consent before you pay.
> If you did not give it, tell us within 14 days and we refund.
>
> **How to ask.** Send `/paysupport` in the bot, or message @M4vx_1. Include your Telegram username, the date you paid
> and the amount. We reply within 24 hours. We aim to decide within 3 business days.
>
> **How it is paid.** The Stars go back to your Telegram Stars balance through Telegram. We cannot send money to a
> card, bank or wallet, and we cannot refund Stars you bought through another bot.
>
> **What happens to access.** When we refund a period, access to the Premium channel for that period ends.
>
> **If you started a chargeback** with Apple, Google or your bank, tell us: we do not refund the same purchase twice.
>
> **If we refuse** and you think the refusal is wrong, you can report it to Telegram: open Settings → Your Stars,
> copy the transaction id and use Telegram's report form. Telegram may then look at the case.
>
> **Nothing here removes a right you have under the law where you live.**

## Part C: what the operator does (procedure, once billing is live)

1. The buyer sends `/paysupport`. The bot shows the policy above and the support contact (@M4vx_1).
2. The operator finds the payment in the `payment` table by buyer `user_id` and approximate date. The
   `telegram_payment_charge_id` is stored from `successful_payment` (A7).
3. The operator checks: duplicate? access delivered? fault confirmed? within 7 days? law?
4. If approved: call `refundStarPayment(user_id, telegram_payment_charge_id)` **once**. A timeout is not a failure;
   it stays `PROCESSING` and is checked before any retry, because a second call is a second refund (the existing
   state machine in [07](../05-premium-monetization/07-refunds-and-support.md) already forbids blind retries).
5. Adjust the membership and queue channel-access revocation in the same transaction, so the buyer does not keep
   access after a refund.
6. Tell the buyer in one message: what was refunded, when, and that access ends.
7. Keep the record: payment id, decision, reason, dates, operator. Do not delete the payment row (the original
   payment must survive a refund).

## Part D: open questions and what is NOT VERIFIED

- **Legal review.** The EU/UK paragraph, the Egyptian consumer-protection rules that apply to a seller in Egypt, and
  the required pre-contract information are **NOT VERIFIED**. A qualified person has to review this before launch.
- **Refund window in Telegram's system.** The Bot API documents no deadline for `refundStarPayment`. Whether
  Telegram applies an internal cutoff (and what happens after the 21-day hold) is **NOT VERIFIED**.
- **Balance sufficiency.** Whether a refund fails when the bot's Stars balance is below the refunded amount is
  **NOT VERIFIED**. The safe assumption is that it can, so do not withdraw the whole balance while refunds are open.
- **Repeated refunds / abuse.** Telegram documents no per-bot limit. Any limit we set is our own policy, not a
  Telegram rule.
- **Whether a refund revokes channel access automatically.** It does not; our own code has to do it (Part C step 5).
  The revocation path exists as a queue in code, not as a tested live flow.
- **Tax and accounting treatment of refunded Stars** is **NOT VERIFIED**.
- **Nothing in this document has been applied to code.** Refund execution remains disabled by default and needs an
  explicit policy callback before it can run.
