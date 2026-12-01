# 01 Owner answers: price, refund, terms, support, hosting (2026-12-01)

**Source.** The owner's WhatsApp messages on 2026-12-01 at 01:53 and 01:54 Cairo time, in Arabic, replying to six
numbered questions about the Phase 9 launch decisions. Message ids: `wamid...QUM4MUNENjY2OUY0MEUyNzBCMjhDRTE5QjFCN0U2Q0EA`
(01:53) and `wamid...QUMyRDc1RDc5RjlCMUY2MEFERjg5M0FBMTZGNzhBQTgA` (01:54). This document records what he answered and
what it changes. It is not a new delegation: anything he did not answer stays open.

**What this does not do.** No code, test, config default or production switch changes. Nothing is deployed, signed
up for, published, paid or sent. The price is confirmed as a business value; the bot still has no default price and
billing is still not wired ([L-01](../10-final-audit-documentation/19-known-issues-and-technical-debt.md)).

## The six answers

| # | Question asked | Owner answer (Arabic) | Recorded as |
| --- | --- | --- | --- |
| 1 | Is 250 Stars per 30 days the launch price? | "سعر حلو" (nice price) | **Price CONFIRMED: 250 Telegram Stars per 30 days.** Owner-confirmed on 2026-12-01, replacing the earlier "delegated proposal" status (OD-02). |
| 2 | When should the refund policy be written? | "لما تخلص phase 10 أعملها" (when Phase 10 is done, do it) | Phase 10 completed at `0043749`; the refund policy draft is [02](02-refund-policy-draft.md). |
| 3 | Terms of service: research and draft? | "أعمل بحث برضو و اعملها" (do research too and write it) | Terms and privacy drafts written from current sources: [03](03-terms-of-service-draft.md), [04](04-privacy-policy-draft.md). Both are **NOT legal advice and not lawyer-reviewed**. |
| 4 | Support response time? | "24 ساعة" (24 hours) | **Support promise: reply within 24 hours.** This replaces "3 business days" in the earlier draft ([15](../06-channel-publishing/15-terms-and-privacy-draft.md)). |
| 5 | What is hosting, and what budget? | "مش عارف يعني إيه بصراحة" (I honestly don't know what it means), then "مجاني" (free) | **Hosting budget: free only.** Explanation and free options researched: [05](05-free-hosting-research.md). One option is proposed there; he has not chosen yet. |
| 6 | Show @M4vx_1 publicly as the support account, or a separate account? | "@M4vx_1 علشان لو هعمل حساب محتاج فلوس" (@M4vx_1, because a separate account would cost money) | **Support contact: @M4vx_1, shown to members.** He accepts that this is his personal Telegram account and that members will see it. A separate support account would need another phone number and money; not doing it. |

## What each answer changes in the repo

| Answer | Document updated |
| --- | --- |
| Price 250 Stars / 30 days | [17 owner decision register](../10-final-audit-documentation/17-owner-decision-register.md) OD-02; [16 handover](../10-final-audit-documentation/16-business-and-owner-handover.md) price row; [02](02-refund-policy-draft.md) and [03](03-terms-of-service-draft.md) |
| Refund policy | [02](02-refund-policy-draft.md); pointer added to [07 refunds and support](../05-premium-monetization/07-refunds-and-support.md) |
| Terms and privacy | [03](03-terms-of-service-draft.md), [04](04-privacy-policy-draft.md); [15](../06-channel-publishing/15-terms-and-privacy-draft.md) marked superseded |
| 24-hour support | [02](02-refund-policy-draft.md), [03](03-terms-of-service-draft.md), [04](04-privacy-policy-draft.md); OD-11 |
| Free hosting only | [05](05-free-hosting-research.md); OD-14 |
| Support contact @M4vx_1 | [02](02-refund-policy-draft.md), [03](03-terms-of-service-draft.md), [04](04-privacy-policy-draft.md); new OD-27 |

## Still open after these answers

These need the owner, and none of them is decided by the answers above:

- **Legal identity for the terms:** operator legal name, country, and a contact address. Placeholders `[ ]` remain in [03](03-terms-of-service-draft.md).
- **Governing law and dispute forum.** The assistant cannot choose this.
- **Legal review.** Both drafts say plainly that they are not lawyer-reviewed. Publishing terms that promise consumer rights without review is a legal risk, not a technical one.
- **Refund window for change of mind.** The draft keeps the recorded 7-day human review, but he has not confirmed that number.
- **Data retention period** for payment records (needed for accounting and disputes).
- **Hosting choice and account creation.** [05](05-free-hosting-research.md) recommends one option; creating the account needs a card and his decision, and no sign-up has been done.
- **Owner numeric Telegram id** for admin access (OD-22). Not supplied.
- **Bot wiring for `/terms` and `/paysupport`.** The texts exist as drafts; the commands are not wired to them.

## Not verified

- The owner's answer "سعر حلو" confirms the price he was shown; it does not confirm he has seen a real Stars purchase. **No real-Stars test has been run.**
- The 24-hour support promise is a promise one person has to keep. No staffing, notification or on-call setup exists yet.
- @M4vx_1 is recorded from his own message. It was not checked against the Telegram account through the Bot API.

## Second answer, 02:01 Cairo: "do the recommended and I approve it"

**Source.** The owner's WhatsApp message at 2026-12-01 02:01 Cairo, in Arabic: "أعمل recommended و أنا موافق عليه"
("do the recommended and I approve it"), replying to the list of three decisions that were still open (public
cadence, what Premium promises, and whether billing records survive a data-deletion request). Message id
`wamid...QUNFRDk5RTE5REMwNjFEOTUyQUNFQTZFNTdFNTZDMDgA`.

| Item | Recommended value he approved | Where it is recorded |
| --- | --- | --- |
| Public channel cadence (OD-09) | **3 posts per week, Monday, Wednesday, Friday, 15:00 Cairo. Skip a slot rather than post unverified content.** | [Phase 9 register](../09-launch-growth/02-dependency-and-owner-decision-register.md) OD-09; [Phase 10 register](../10-final-audit-documentation/17-owner-decision-register.md) |
| What Premium promises (OD-10) | **Up to 2 research posts per week, no number promised in the terms.** | OD-10 in both registers; [03](03-terms-of-service-draft.md) clause 2.3 |
| Billing history on data deletion (OD-08) | **Keep a minimal billing record after a deletion request, and say so in the privacy text.** | OD-08 in both registers; [04](04-privacy-policy-draft.md) section 6 |
| Proposed ADRs (OD-26) | **Accept as written: 0003, 0006, 0009, 0010, 0012, 0013, 0015, 0016.** ADR 0004 (PostgreSQL) stays Proposed, and so does anything that needs hosting or legal input. | Each ADR's status line; OD-26 in the Phase 10 register |

**What this does not approve.** Documentation values and ADR statuses only. It does not authorize a launch, a
deployment, any outreach, or any code change. Hosting is still unchosen ([05](05-free-hosting-research.md)) and the
terms, privacy and refund texts still need a lawyer.

**NOT VERIFIED:** the three cadence and retention values were the assistant's recommendations, not numbers the owner
invented. He approved them in one sentence covering all three; if he later wants a different cadence, only the value
changes, nothing technical.

