# 18 Retention and growth plan (30 days after launch authorization)

Starts only after the owner authorizes a launch stage. Weekly rhythm uses doc 05.

| Week | Acquisition experiments | Distribution and community | Member feedback | Review |
|---|---|---|---|---|
| 1 | X1, X2 | Own channel posts only | Ask each beta member 5 questions: what was useful, what was missing, what was confusing, was price fair, would you renew | Conversion, support load |
| 2 | X4, X3 (one community, rules read first) | One useful post, answer replies | Same questions to new members | Corrections, hours spent versus 8.5 assumed |
| 3 | X6 | Partnership message from the owner | Call or message with 2 members | Retention at first expiry |
| 4 | Keep the best one, stop the rest | Plan month 2 | Summarize feedback in one page | Operator workload decision: keep, cut cadence, or pause |

## Retention principles
Useful, fresh, honest content; clear workflows; reliable access; replies to support. Send an expiry reminder 3 days before the end (config `AIH_EXPIRY_WARNING_DAYS=3`, not live). No streaks, points or gamification.

## Referral (evaluation, not recommended yet)
A simple referral reward is **not recommended before the first 10 members**. Reward economics: with 3.25 USD reward per sale, a reward of even 1 month free costs a full sale. Abuse risks: self-referral, fake accounts. Eligibility and attribution would need a payload on `/start` and a record linked to a paid purchase. Fraud prevention: reward only after a referred payment has cleared the hold and refund window. Implementation effort: medium. Do not build or offer any reward without owner approval.
