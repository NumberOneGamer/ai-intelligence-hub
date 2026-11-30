# 09 - Content Quality Standards

Status: Phase 2 draft v1.0 | Depends on: [05](05-evaluation-and-rating-system.md), [06](06-source-registry-and-verification.md), [07](07-editorial-workflow.md), [08](08-content-templates.md) | Used by: [10](10-content-lifecycle-and-maintenance.md), [13](13-phase-2-acceptance-criteria.md)

Purpose: measurable standards so that "quality" is a check, not a feeling. Phase 1 rules: accurate claims, disclose sponsorships and affiliates, include limitations, separate fact and opinion, never auto-publish unreviewed AI content.

## 1. Measurable standards

Each standard has a metric, a threshold for publication (hard gate) and a target for the monthly quality review (soft).

| # | Standard | Metric | Publication gate (must) | Monthly target |
| --- | --- | --- | --- | --- |
| Q1 | Accuracy | Share of product facts with a `VERIFIED`, unexpired claim | 100% | Zero published-fact corrections needed |
| Q2 | Evidence quality | Share of key claims (price, limits, privacy, licence) from R1 sources | 100% of key claims | 100% |
| Q3 | Clarity | The post states task, audience, cost and one limitation (Phase 1 six questions where it recommends) | All present | n/a |
| Q4 | Practical usefulness | A reader can take a next action in 5 minutes: a step, a link, or a decision | Yes (editor check E1-E3) | At least 70% of premium posts get a positive reaction or saved-tool event (performance loop in [11](11-content-operations-and-calendar.md)) |
| Q5 | Originality | At least one element that is not copied from the vendor: a test result, a limitation, a comparison, a workflow, a cost note | At least 1 element | At least 2 for premium |
| Q6 | Readability | Median sentence at most 20 words; no paragraph over 5 lines; no jargon without a gloss on first use | Yes | Average sentence length at most 18 words |
| Q7 | Formatting | Follows template; at most 3 emoji; links work; one CTA at most | Yes | n/a |
| Q8 | Audience relevance | Matches one of the Phase 1 audiences; use case is a task they have | Yes | n/a |
| Q9 | Transparency | Disclosures present where needed; AI assistance line present where needed; verified dates shown | Yes | n/a |
| Q10 | Freshness | Every time-sensitive claim has at least 14 days to expiry at publish time (V1 claims) or at least 30 days (V2-V4) | Yes | n/a |
| Q11 | Link integrity | Share of links returning 200-399 at pre-release check | 100% | Weekly broken-link report: 0 |
| Q12 | Consistency | Terms and enums match the data model ([02](02-tool-data-model.md)) | Yes | n/a |

## 2. Minimum publication requirements

A content item can be published only if all are true:

1. State is `APPROVED` or `SCHEDULED` with a human approval event for this exact revision hash.
2. Required template sections are present ([08](08-content-templates.md)).
3. All Q1-Q3, Q5, Q7-Q11 gates pass.
4. At least one limitation is stated for any recommended tool.
5. `affiliate_status` is recorded and disclosure text is present if it is not `NONE`.
6. Opinions are labelled; scores come from an approved evaluation ([05](05-evaluation-and-rating-system.md)).
7. No item from the unacceptable list (section 6) is present.

## 3. AI assistance disclosure

| Situation | Required wording or behaviour |
| --- | --- |
| AI helped research or draft; a human verified and rewrote | No label required on each post; the site-wide "How we work" notice states the hybrid model (Phase 1 content model) |
| Text is mostly AI-written and lightly edited | The post carries the line "Drafted with AI assistance, checked by a human editor." (human checked is allowed only if Gate A and B events exist) |
| Test results | Never described as human-tested unless a `test_record` with a human tester exists |
| AI-generated images or examples | Labelled "AI-generated" |

## 4. Pre-publication checklist (single page)

| # | Check | Result |
| --- | --- | --- |
| 1 | Header block complete; revision hash recorded | Y/N |
| 2 | Every product fact traced to a verified claim | Y/N |
| 3 | Every price shows its verified date | Y/N |
| 4 | Free vs trial is correct | Y/N |
| 5 | Limitation, audience and alternative present | Y/N |
| 6 | "Tested" statements have a test record | Y/N |
| 7 | Scores come from an approved evaluation and are not changed | Y/N |
| 8 | Affiliate or sponsor disclosure present where needed | Y/N |
| 9 | AI assistance line present where needed | Y/N |
| 10 | Links checked within 24 hours | Y/N |
| 11 | No banned phrases or unacceptable content | Y/N |
| 12 | Audience tier and slot correct | Y/N |
| 13 | Claims have at least the required days left before expiry (Q10) | Y/N |
| 14 | Approval event matches the revision hash | Y/N |

Any "N" blocks publication.

## 5. Advertising, affiliate and sponsorship disclosure

Phase 1 requires disclosure of affiliate and sponsored content. Rules:

1. `affiliate_status` values: `NONE`, `AFFILIATE` (we may earn a commission), `SPONSORED` (we were paid or given something for the content), `PARTNER` (a formal relationship).
2. Disclosure is placed **before** the first affiliated link, in plain words: "Affiliate link: we may earn a commission if you buy. It does not change our scores."; "Sponsored: [Vendor] paid for this post. Scores are unaffected." The wording must match the facts. Legal requirements vary by country; the Owner is responsible for legal compliance (Phase 1 s13) and the disclosure wording must be checked against current rules in the countries served. This is NOT VERIFIED in Phase 2.
3. Sponsored content uses a visible label and is never shown inside a ranking or "best for" list as if editorial.
4. A sponsor cannot review, edit or approve content about its own product, and cannot see scores before publication.
5. Disclosures are stored in `disclosure` (content item, type, text, date) and survive in the audit history.
6. Free products or credits given by a vendor count as a disclosure event.

## 6. Unacceptable content

| Item | Rule | Detection | Action |
| --- | --- | --- | --- |
| Fabricated feature | A feature with no source | V1 and V2 checks | Block; if published, emergency correction |
| Unsupported performance claim ("10x faster") | Numbers need a test record or an official source cited as the vendor's claim | E3 and V6 | Remove or attribute: "The vendor states ..." |
| Misleading pricing | Missing date, wrong plan, trial called free, price from a non-official source | V4, template checks | Block or correct |
| Fake testing claim | "We tested" with no record | V6 | Quality incident; Owner review |
| Undisclosed affiliate link | Link with a commission but no disclosure | E5, link scan | Suspend; correct within 2 hours |
| Unverified comparison | Missing evaluation or mismatched protocol | Template 3 gate | Block |
| AI content presented as human-tested | Mismatch of authorship and test claims | E10, V6 | Block |
| Outdated information shown as current | Expired claim shown without the label | Q10, daily expiry job | Mark `OUTDATED`; see [10](10-content-lifecycle-and-maintenance.md) |
| Fabricated citation or source | A URL or quote that does not exist | V5, V7 | Quality incident |
| Hype words | Banned list: game-changing, revolutionary, best ever, must-have, ultimate, unbeatable, insane, mind-blowing, "guaranteed" results, "10x", "AI-powered" as a standalone benefit | Phrase scan | Rewrite |
| Medical, legal, financial advice from a tool presented as reliable | Not allowed without a warning | Editor | Rewrite or reject |
| Private data in examples | Real names, keys, client data | Editor | Remove |

## 6.1 Quality incidents

A quality incident is any published item that violates section 6. Steps: emergency correction ([07](07-editorial-workflow.md) section 10); root-cause note (which check failed); one checklist or process change recorded; counted in the monthly report. Three incidents of the same type in a quarter require the Owner to review the relevant checklist.

## 7. Monthly quality review (10-15 members stage)

1. Sample 5 published items; re-run section 4 checklist.
2. Review corrections and incidents.
3. Review broken-link and expiry reports ([10](10-content-lifecycle-and-maintenance.md)).
4. Review taxonomy distribution ([04](04-categories-and-taxonomy.md) T-4).
5. Record results in `docs/` changelog or the operating log (location deferred to the dashboard phase).
