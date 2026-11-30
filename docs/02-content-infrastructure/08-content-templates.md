# 08 - Content Templates

Status: Phase 2 draft v1.0 | Depends on: [02](02-tool-data-model.md), [03](03-workflow-data-model.md), [05](05-evaluation-and-rating-system.md), [09](09-content-quality-standards.md) | Used by: [07](07-editorial-workflow.md), [11](11-content-operations-and-calendar.md)

All examples in this file are ILLUSTRATIVE (fictional tools, placeholder prices).

## 1. Rules that apply to every template

1. **Evidence.** Every product fact in the post comes from a `VERIFIED` claim. Any price includes "verified on YYYY-MM-DD" ([02](02-tool-data-model.md) rule P-7).
2. **Every recommendation answers six questions** (Phase 1 s5): what problem, who it is for, cost, limitations, how to apply, alternatives. Templates that recommend a tool must contain all six or link to the record that does.
3. **Disclosure line** is mandatory when `affiliate_status` is not `NONE` ([09](09-content-quality-standards.md) section 5). Place it before the first link.
4. **Length** is measured in characters of final text, including spaces, for Telegram posts, and in words for long documents. Targets are recommendations; the hard limit is the Telegram message length limit, which must be confirmed from the official Bot API documentation in the bot phase (NOT VERIFIED in Phase 2). Posts longer than 1,500 characters should be split into a short summary post plus a linked document or a multi-part post.
5. **Tone.** Plain, specific, calm. Short sentences. Numbers and named limits instead of adjectives. No hype, no urgency tricks, no claims of "best", "game-changing", "revolutionary", "must-have" (full banned list in [09](09-content-quality-standards.md) section 6).
6. **Formatting.** Plain text and light Telegram formatting only: bold for the section label, links in text, no more than 3 emoji per post, no emoji in place of words. Final formatting syntax is a bot-phase decision.
7. **CTA** (call to action): one at most. Public posts may point to the bot or the premium channel; premium posts point to a next action that helps the reader (try a step, read the linked record). No fake scarcity.
8. **Header block** on every post (machine-readable, may be hidden in the final message): `content_item_id`, `template`, `audience_tier`, `subjects` (tool and workflow IDs), `last_verified_at` (oldest claim), `revision_hash`.
9. **AI assistance.** If AI wrote any part of the text, the template's AI line applies (section 3 of [09](09-content-quality-standards.md)); the post never says "we tested" without a `test_record`.

Audience tiers: `PUBLIC` (public channel and free bot), `PREMIUM` (private channel), `BOTH` (the same item published in two versions, a short public one and a full premium one; each version is its own revision and is approved separately).

## 2. Template index

| # | Template | Tier | Calendar day (see [11](11-content-operations-and-calendar.md)) | Length target |
| --- | --- | --- | --- | --- |
| 1 | AI Tool Discovery | BOTH | Mon | Public 500-800 chars; premium 900-1,400 chars |
| 2 | Full Tool Review | PREMIUM | Mon or Thu, as a linked document | 700-1,200 words |
| 3 | Tool Comparison | BOTH | Thu | Premium 900-1,500 chars summary plus linked table; public 500-700 chars |
| 4 | Practical Workflow Tutorial | PREMIUM (public teaser) | Tue | Post 900-1,400 chars plus linked steps |
| 5 | Weekly AI Digest | BOTH | Sun | Public 600-900 chars; premium 1,200-2,000 chars (2 parts) |
| 6 | Product Update | PUBLIC or PREMIUM | Wed | 300-700 chars |
| 7 | Free Tool / Free Resource | PUBLIC | Fri | 400-800 chars |
| 8 | Pricing Change Alert | PREMIUM first, PUBLIC optional | Any day, event-driven | 300-600 chars |
| 9 | Premium Recommendation | PREMIUM | Mon, Thu | 900-1,400 chars |
| 10 | Public Channel Post | PUBLIC | Any | 300-800 chars |
| 11 | Premium Channel Post | PREMIUM | Any | 600-1,500 chars |

Templates 10 and 11 are the base container formats; templates 1-9 are specialisations. A template 1-9 post is also a template 10 or 11 post for formatting and CTA rules.

## 3. Template specifications

### Template 1: AI Tool Discovery

- **Purpose:** introduce one tool by the task it does.
- **Audience:** freelancers, solopreneurs, creators, developers; first contact with the tool.
- **Required sections:** (1) Task line: "Task: transcribe interviews" (2) What it is, one sentence (3) Who it is for (4) Cost: pricing class and verified price(s) with date (5) One limitation (6) Link to the official site (7) Disclosure line when applicable.
- **Optional:** "Try this first" one-step tip (needs a test record), alternative.
- **Evidence:** claims for use case, pricing, free-tier limits, one limitation. No score unless an approved evaluation with confidence `MEDIUM`/`HIGH` exists.
- **Tone:** neutral and specific.
- **Formatting:** label lines in bold, one link to the official site, one bot link.
- **CTA:** public: "Search more tools by task in the bot." Premium: "Full record in the library."
- **Example (public version, ILLUSTRATIVE):**

```
Task: add captions to short videos

QuickCaption is a browser tool that adds burned-in captions to short videos using automatic speech recognition.
For: creators who post short video.
Cost: free to use (limits listed on the vendor page; verified 2026-11-30, example).
Limit: we have not verified language support beyond English.
Official site: https://quickcaption.example
Find more tools by task in the bot.
```

### Template 2: Full Tool Review

- **Purpose:** a complete, evidence-based assessment for premium members.
- **Required sections:** Summary (verdict in 2 sentences, labelled "Editorial view"); What it does (tasks); Who it is for and not for; Pricing and plans (table, verified dates); Free tier (limits); How we tested (protocol, dates, plan, version; links to `test_record`); Results by dimension with the score table and evidence levels ([05](05-evaluation-and-rating-system.md)); Limitations; Privacy and terms notes (what the vendor states; "not stated" where silent); Alternatives; Sources list; Disclosure; Last verified and next review date.
- **Optional:** screenshots (no private data), workflow link.
- **Evidence:** approved evaluation with confidence `MEDIUM` or `HIGH`; at least E3 for OQ, EU, WP; all claims `VERIFIED`.
- **Length:** 700-1,200 words in a linked document; the channel post is a 600-900 character summary with the overall score, confidence, and link.
- **Tone:** analytical; every adjective backed by a number or a stated test.
- **CTA:** "Read the full record" link. No purchase pressure.
- **Gate:** if no `test_record`, the template cannot be used.

### Template 3: Tool Comparison

- **Purpose:** help choose between two tools for a use case.
- **Required sections:** Use case; Tools compared (plan tested); Comparison table by dimension (scores and "similar" marker for differences under 0.3); Pricing side by side (verified dates); Where A is better; Where B is better; Who should choose which; Limitations of this comparison; Disclosure.
- **Evidence:** comparison rules in [05](05-evaluation-and-rating-system.md) section 7 (same category, same protocol, same weights, confidence `MEDIUM`+); both limitation lists equal in prominence.
- **Public version:** the use case, a two-line summary, one table row for price and one for the largest difference; link to bot for details.
- **CTA:** "See both records in the bot."
- **Not allowed:** "winner" language based on a single dimension; comparisons with `NOT_RATED` dimensions presented as ratings.
- **Example summary line (ILLUSTRATIVE):** "DraftPilot vs WordLoom for short ad copy: scores are within 0.3 overall (similar). DraftPilot is stronger on tone control in our test; WordLoom's free plan allows more monthly runs (limits verified on the vendor pages on the date shown)." This sentence is an example of format only. WordLoom is fictional and has no record in this repo.

### Template 4: Practical Workflow Tutorial

- **Purpose:** deliver a ready-to-use method ([03](03-workflow-data-model.md)).
- **Required sections:** Outcome; Who it is for and difficulty; Tools and plans needed with cost status; Inputs; Numbered steps (one action each, with a self-check where the AI can err); Example prompt(s) with `[PLACEHOLDERS]`; Output you should have; Time (with basis: tested or estimate); Limitations; Alternatives; Last verified date.
- **Evidence:** all tools' claims `VERIFIED`; `test_record` for any premium workflow.
- **Tone:** instructional, imperative verbs, no promises about results.
- **Public teaser:** outcome, tools list, first step only; link to premium.
- **CTA:** "Run step 1 today and check the result against the self-check."

### Template 5: Weekly AI Digest

- **Purpose:** summarise the week for readers who missed posts (Phase 1: weekly research digest).
- **Required sections:** Week range; Top items (3-5) each with one sentence and a link to the original post or record; Changes this week (pricing and feature changes that were verified); Corrections (if any); What we are testing next (only items actually in progress); Disclosure if any item is affiliate.
- **Evidence:** every item links to an approved, already published item or to a verified claim; no new unverified facts appear first in the digest.
- **Public version:** 3 items, no premium-only details.
- **Tone:** brief, factual.
- **Rule:** if fewer than 3 items qualify, publish a short digest (see missed-publication policy in [11](11-content-operations-and-calendar.md)).

### Template 6: Product Update

- **Purpose:** report a verified change to a tool's features, availability or terms.
- **Required sections:** Tool and what changed (one sentence); Source and date of the change (official changelog or announcement); Why it matters for the audience; What stays unverified; Effect on our records (e.g. "Pricing re-verified: yes/no"); Link.
- **Evidence:** official source (R1 or R2) for the change; if the change affects a score, the re-evaluation status.
- **Tone:** neutral. Do not repeat vendor marketing adjectives.
- **Rule:** a rumour or unconfirmed leak is not a product update.

### Template 7: Free Tool / Free Resource

- **Purpose:** point to a genuinely free tool, a free plan, an open-source tool, or a free resource (guide, template, untested idea).
- **Required sections:** What it is; What is free and what is not (limits as published, with date); Who it is for; Limitation; Link; Label: `Tested` or `Not tested by us`.
- **Evidence:** claims for free status and limits; a free trial is not "free". A resource is checked for licence or sharing terms before it is redistributed; otherwise only a link is posted.
- **Tone:** practical, no "free forever" unless the vendor commits to it in writing.
- **CTA:** none, or "Save this in the bot".

### Template 8: Pricing Change Alert

- **Purpose:** warn about a verified price, plan or free-tier change.
- **Required sections:** Tool; What changed (old vs new, both with verified dates when known); Effective date (as stated by the vendor); Who is affected; Options (stay, switch, alternatives from our records, if they exist and are verified); Link to the vendor's page; Record status ("Our record updated on ...").
- **Evidence:** the vendor's official pricing or announcement page, with a saved copy of both versions (old copy from our archive).
- **Speed:** target within 48 hours of verified detection ([10](10-content-lifecycle-and-maintenance.md)).
- **Tone:** factual and short; no panic wording.
- **Rule:** if only the new price is known, say "Previous price not recorded".

### Template 9: Premium Recommendation

- **Purpose:** a clear "use this for this task" recommendation, which is the core premium value.
- **Required sections:** Task; Recommendation (tool and plan) and why, in 2-3 sentences; Cost for the typical use (verified); Evidence summary (score, confidence, test date); Limitations; Alternatives and when to choose them; How to start in 3 steps; Re-check date.
- **Evidence:** approved evaluation, overall at least 3.5, confidence `MEDIUM` or `HIGH`; `test_record` dated within 180 days; claims not expired.
- **Tone:** direct but measured; "we recommend X for Y because Z in our test".
- **Rule:** a recommendation may not be posted if `affiliate_status` changed after the evaluation without a conflict-of-interest review ([05](05-evaluation-and-rating-system.md) section 9).

### Template 10: Public Channel Post (container)

- **Purpose:** free discovery and acquisition. Every public post must be useful alone, without the premium link.
- **Required:** header block; the body from the specialised template; a bot or channel pointer (one); disclosure when needed.
- **Optional:** one image with alt text, no logos or screenshots with third-party private data.
- **Constraints:** no premium-only content; no full workflow steps; no claims that need a score unless an approved evaluation is public.
- **Tone:** helpful, specific, never pushy. No unsolicited tagging.

### Template 11: Premium Channel Post (container)

- **Purpose:** the paid deliverable (AI Insider tier in Phase 1).
- **Required:** header block; the body from the specialised template; "Last verified" line; links to library records; disclosure when needed.
- **Optional:** "Next step" line.
- **Constraints:** premium posts must not repeat the public post word for word; they add the evidence, cost, limitation and how-to that the public version omits.
- **Tone:** respectful of the paying member's time: answer first, then the evidence.
- **Rule:** every premium post carries a re-check date for time-sensitive facts.

## 4. Template completeness check (used in [13](13-phase-2-acceptance-criteria.md))

A template is complete when it has: purpose, audience, required sections, optional sections, evidence requirements, length (in the index in section 2), tone, formatting, CTA (or "none"), and a gate (what blocks use). Templates 1-11 above each define all items; templates 10 and 11 inherit evidence and gates from the specialised template they carry.
