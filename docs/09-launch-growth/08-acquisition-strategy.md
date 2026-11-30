# 08 Acquisition strategy

Goal: the first 10 to 15 paying members. Budget for paid ads: **none assumed**. Nothing here is executed. Every outreach action needs the owner's explicit OK per action (brief section 18).

**Rules were not verified.** Promotion rules for Reddit, X, LinkedIn, Product Hunt and each community change and differ per community. Phase 9 did not read them. Before any post, the owner or assistant must read that community's current rules on the day and keep a note of the date and the rule. Where unsure, do not post.

## Channel assessment

| Channel | Audience fit | Promotion rules | Effort | Cost | Expected traffic quality | Conversion measurement | Risks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Own public Telegram channel | High, but starts with 0 followers | Own rules | Medium, ongoing | 0 | Highest intent, slowest | `/start` source `tg_pub` (needs F-3) | Slow growth |
| Telegram communities for freelancers, creators, developers | Medium to high | NOT VERIFIED per group; many ban promotion | Medium | 0 | Mixed | Source label per link | Ban, spam perception |
| Reddit (relevant subreddits) | Medium | NOT VERIFIED; many disallow self-promotion, some allow useful posts with disclosure | High to do right | 0 | Mixed, can be good if post is useful | Tagged link | Removal, account flag |
| Indie hacker and builder communities | Medium (builders of products) | NOT VERIFIED | Medium | 0 | Good for feedback, weak for payers | Tagged link | Audience wants to build, not to buy |
| Freelancer communities | High fit | NOT VERIFIED | Medium | 0 | Potentially good | Tagged link | Rules against promotion |
| Developer communities | Medium | NOT VERIFIED | Medium | 0 | Skeptical audience, rewards accuracy | Tagged link | Premium may not suit them |
| X | Medium | Own rules | High (needs audience) | 0 | Low at 0 followers | Tagged link | Time sink |
| LinkedIn | Medium for freelancers | Own rules. **Owner lost access to his LinkedIn on 2026-11-29** | Blocked until access is back | 0 | Unknown | Tagged link | Account not available |
| Product Hunt | Low fit for a Telegram membership | NOT VERIFIED | High for one day | 0 | Spiky, low retention | Tagged link | Wrong audience, premature with no content |
| Niche newsletters and partnerships | Medium to high | Per partner | Medium | Possible cost; none assumed | Potentially best | Tagged link | Needs a proof library first |
| Owner's existing channels (YouTube @m4vx1 and others, as stated in memory) | Unknown audience fit | Own channels | Low | 0 | Unknown | Tagged link | Audience may not match; posting there is still a public action needing OK |

## Funnel and instrumentation (brief section 7)

| Stage | Existing instrumentation | Gap |
| --- | --- | --- |
| 1 Exposure | none (channel stats are inside Telegram, not collected) | read channel stats manually weekly |
| 2 Channel visit | none | same |
| 3 Bot start | `bot_started` (first /start per user) | no source label (F-3) |
| 4 First useful interaction | `tool_viewed`, `workflow_viewed`, `search_performed` | none |
| 5 Premium offer view | `premium_preview_opened`, `support_opened` topic membership | no event for an actual offer screen (offer does not exist yet) |
| 6 Checkout initiation | none | needs event when invoice is created, after L-01 is fixed |
| 7 Successful payment | billing store records exist offline | not wired, not in analytics |
| 8 Active membership | membership tables exist offline; dashboard has synthetic metrics | not production data |

Minimum instrumentation needed before launch (not implemented in Phase 9): (a) `/start <label>` allow-list for source; (b) `checkout_started` and `payment_succeeded` events from the real billing path; (c) a flag column to keep test accounts and mocked payments out of production analytics (Phase 7 has a `data_origin` field in its metric output; confirm it is enforced for real data).

## Sequencing
1. Build the proof library first (verified content).
2. Own channel only, Stage B with a small approved beta group.
3. After the first feedback, test one community post at a time, each with read rules, owner OK, and a stop condition.
4. Do not scale before the first members have been asked what they found useful.

No conversion rates or expected member counts are claimed. Phase 1's funnel (500 to 200 to 50) is a hypothesis in the owner's doc and is not evidence.
