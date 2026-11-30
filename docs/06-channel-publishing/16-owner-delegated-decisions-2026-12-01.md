# 16 Owner-delegated decisions, 2026-12-01

**Authority.** On 2026-12-01 at 00:47 Cairo time the owner (Sief) replied on WhatsApp, in Arabic, roughly: "do these
things yourself, research what is right, and finish; I approve." The decisions below were therefore taken by the
assistant on his delegation, from the sources listed. He can overrule any of them. The values are **recorded
decisions, not live configuration**: nothing here turns on payments or publishing.

**Not delegated, still open (owner action):** D6-11 channel identities (he creates the channels), D6-12 enabling real
publishing, D6-13 editor names. Doc 15 (terms) is a draft that needs legal review. Phase 4 formal acceptance was not
part of this delegation and stays PENDING.

## Sources (read 2026-12-01)

- S1 Telegram, Bot Payments API for digital goods (live checklist, FAQ): https://core.telegram.org/bots/payments-stars
- S2 Telegram Bot Platform Developer Terms, 6.2 to 6.2.7: https://telegram.org/tos/bot-developers
- S3 Bot API, createInvoiceLink (`subscription_period` fixed at 2592000 s = 30 days, XTR only): https://core.telegram.org/bots/api/methods/createinvoicelink.md
- S4 Bot API, createChatSubscriptionInviteLink (period fixed at 30 days, price 1 to 10000 Stars): https://core.telegram.org/bots/api/methods/createchatsubscriptioninvitelink.md
- S5 Star buy prices, checked 2026-11-30 (third party, not official; Telegram's own table is an image): https://www.starsconverter.com/telegram-stars-price
- S6 Withdrawal rules, checked 2026-11-09 (third party): https://telecrow.com/guides/withdraw-telegram-stars

## Stars economics (facts)

| Fact | Value | Source |
|------|-------|--------|
| Developer reward per Star | 0.013 USD, set by Telegram, may change | S2 6.2.4 (official) |
| Hold before Stars are usable | up to 21 days | S2 6.2.4 (official) |
| Stars expire | 3 years after receipt | S2 6.2.7 (official) |
| Min withdrawal | 1,000 Stars (about 13 USD), needs the bot-owner account, 2-step password | S6 (third party, not verified in official text) |
| Buyer price per Star | about 0.02 USD in iOS/Android app, about 0.0141 USD on web/Fragment | S5 (third party, may vary by VAT/country) |
| Refund | developer-funded via refundStarPayment; Telegram may debit the balance | S1, S2 6.2.1, 6.2.4 |
| Required before live | /terms with buyer confirmation, /paysupport, support channel, backups | S1, S2 |

Not verified: whether Fragment pays out to the owner's country, and the owner's tax duties (S2 says the developer is
solely responsible for taxes).

## Final values

| ID | Decision | Final value | Reason |
|----|----------|-------------|--------|
| D6-01 | Plan | One plan, "AI Insider", one tier | Zero verified content today; one tier avoids support load. |
| D6-02 | Price | **250 Stars per 30 days.** Buyer pays about 5 USD in-app (matches the Phase 1 4.99 hypothesis), about 3.5 USD on web. Owner receives about 3.25 USD (250 x 0.013), about 65% of the in-app price. | Stars are priced from the official 0.013 reward and the in-app buy price, not a guessed exchange rate (ADR 0014 warning). Price stays config only (`billing_plan`), reviewable before launch. |
| D6-03 | Duration | **30 days fixed**, UTC, not a calendar month | Matches Telegram's only allowed subscription period (S3, S4), so a later move to native subscriptions needs no change. |
| D6-04 | Renewal | **Manual one-off 30-day purchases.** Early renewal extends the current expiry; late renewal restarts. No auto-recurring now. | Telegram native subscriptions exist (S3, S4) but auto-charge users and add cancel/re-enable flows (editUserStarSubscription). Not worth it before there is any verified Premium content. Revisit after launch. |
| D6-05 | Cancellation | Stops renewal reminders. Access continues to paid expiry. Not a refund. | Same as the Phase 5 offline model. |
| D6-06 | Refund | **Full refund** (refundStarPayment) for: duplicate payment, access not delivered after support contact, confirmed technical failure, legal obligation. Change of mind: human review, answer within 7 days; default no refund once Premium content was received, unless local law says otherwise. | S2 6.2.1 puts disputes and refund cost on the developer and says failure to fix legitimate disputes can cost the account. |
| D6-07 | Terms and privacy | **Draft written (doc 15), needs legal review before any launch.** | S1 requires /terms and buyer confirmation. The assistant is not a lawyer. |
| D6-08 | Public cadence | **3 posts per week**, Mon, Wed, Fri. Quality over count. | Phase 2 recommended 3 to 4; one operator; no VERIFIED claims yet, so start at the low end. Skip a slot rather than post unverified content. |
| D6-09 | Premium cadence | **Up to 2 research posts per week**, no daily promise, none without VERIFIED evidence. Terms must not promise a number. | Delivery risk is the main refund driver (D6-06). |
| D6-10 | Planning timezone | **Africa/Cairo** for the editorial calendar; storage stays UTC. Default slot 15:00 Cairo. | Owner's own zone (profile). 15:00 Cairo falls in the European afternoon and US morning for a global English audience; adjustable after audience data. |
| D6-11 | Channel identities | **Open, owner action.** | Cannot be created or verified by research. |
| D6-12 | Real publishing | **Stays disabled** (`AIH_PUB_ENABLED=false`). | Not delegated. |
| D6-13 | Editors | **Open, owner action.** Until named, the approver is the owner only. | Not delegated. |

## What these values do not change

No code, config default, or production switch changed. Premium config still refuses startup with a price set until
the owner wires payments. Phase 5 stays PARTIAL, Phase 6 production publishing stays off. Before any paid launch the
owner still needs: real-Stars test, `/terms` and `/paysupport` wired in the bot, legal review of doc 15, a withdrawal
path check, and a tax check.

**Update (same day, later):** the items above marked open were answered by the owner at 01:01 Cairo. See [17](17-owner-answers-channels-editors-publishing-switch.md). Phase 4 is now formally accepted.
