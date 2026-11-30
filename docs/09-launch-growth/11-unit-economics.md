# 11 Unit economics

All numbers are **assumptions or arithmetic on assumptions**. No revenue exists. Nothing here promises profit. Revenue per sale uses the verified 0.013 USD reward and the recorded 250 Stars.

## Per sale
250 Stars x 0.013 = **3.25 USD** developer reward per 30-day purchase. Gross customer payment in USD is unknown because buyer-side Star prices vary (estimate about 5 USD in-app). Rewards arrive after a hold of up to 21 days.

## Revenue layers (kept separate)

| Layer | Treatment |
| --- | --- |
| Gross customer payments | Stars paid by buyers, recorded in Stars |
| Stars economics | reward = Stars x 0.013 USD |
| Platform and payment costs | Store and Telegram take the rest of the buyer price; not an owner expense, but not income either |
| Refunds | Developer-funded refunds of Stars; assume a refunded sale earns 0 |
| Operating expenses | Cost model, doc 15 |
| Net proceeds | reward after refunds minus operating expenses |
| Affiliate and sponsorship | 0 (none exist, none approved) |
| Taxes | NOT ASSESSED; owner is responsible per Telegram terms |

## Break-even (monthly, one purchase per member per month)

Reward per member: 3.25 USD.

| Monthly operating cost (assumption) | Members needed (0 percent refunds) | at 10 percent refunds | at 20 percent refunds |
| --- | --- | --- | --- |
| 5 USD (Phase 1 low) | 2 | 2 | 2 |
| 10 USD (Phase 1 high) | 4 | 4 | 4 |
| 20 USD (stress) | 7 | 7 | 8 |

(Computed: ceil(cost / (3.25 x (1 - refund))). 5 / 2.925 = 1.71, 10 / 2.925 = 3.42, 20 / 2.925 = 6.84 rounds to 7; at 20 percent, 20 / 2.6 = 7.69 rounds to 8.) Operator time is **not** costed here. At 8.5 hours a week, 4 members at 3.25 USD is roughly 13 USD a month, so the business does not pay for the operator's time at this scale.

## Sensitivity: monthly reward at the goal of 10 to 15 members

| Refund rate | 10 members | 15 members |
| --- | --- | --- |
| 0 percent | 32.50 USD | 48.75 USD |
| 10 percent | 29.25 USD | 43.88 USD |
| 20 percent | 26.00 USD | 39.00 USD |

Price sensitivity: reward scales linearly with Stars (150: 1.95, 350: 4.55, 500: 6.50 USD per sale). Retention matters more than price at this size: with manual renewal, each month's members must buy again.

## Cash timing
Rewards cannot be withdrawn until after the hold, and a minimum withdrawal threshold may apply (third-party figure 1,000 Stars, NOT VERIFIED). 4 sales at 250 Stars would equal 1,000 Stars. The first usable cash may arrive about 3 weeks after the first sale at the earliest.

## What this does not show
No demand, conversion, retention or CAC figure is known. Do not use this model to forecast.
