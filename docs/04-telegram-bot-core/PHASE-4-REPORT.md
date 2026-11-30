# PHASE 4 REPORT - Telegram Bot Core

Date: 2026-11-30 | Status: COMPLETE (implementation with mocked Telegram), real Telegram testing NOT VERIFIED, awaiting owner authorization | Author: Instinct agent under owner brief

## 1. Executive summary

Phase 4 delivers a working Telegram bot core in `telegram-bot/` (Python 3 standard library, no install). It reads the Phase 3 research database, shows only content that passes a strict publication rule, enforces premium access in the content service, stores minimal user data, and degrades to honest empty states. 88 new automated tests pass, plus the 84 Phase 3 tests. All 23 mandatory criteria pass in the limited forms stated in [13](13-phase-4-acceptance-criteria.md). Three things the owner should know first:

1. The bot has never talked to the real Telegram service. No token was available. Real testing is NOT VERIFIED.
2. Today the bot shows no tools. The 13 researched tools have zero VERIFIED claims, so every one is correctly hidden. Tool, search and workflow flows were proven on clearly fake fixture data.
3. No tool can become public through supported tooling yet, because the Phase 3 CLI has no editorial approval command (section 14).

Nothing was published, no payment code exists, Phase 5 and 6 were not started. Work stops here and waits for explicit owner authorization.

## 2. Repository audit

- Read: Phase 1 document; Phase 2 documents 01 to 13 and report (taxonomy 04, workflow model 03 read in full, others for the rules used); Phase 3 report and engine docs; all engine modules (`db`, `claims`, `enums`, `sources`, `cli`, `schema.sql`), tests and the 13 tool JSON exports.
- Engine tests run before changes: 84 run, OK, 13 skipped (page archive not committed).
- Database schema inspected from `schema.sql`. The real `research.db` is not in the repository (gitignored), so the committed JSON exports were used as the research records: 13 tools, 49 claims, states 42 PROPOSED, 5 UNKNOWN, 2 DISPUTED, 0 VERIFIED.
- ADR status: 0001 Accepted. 0002 to 0008 Proposed, none answered. No OWNER-REVIEW.md exists.
- Approved: Phase 1 baseline (brand, Telegram-first, English, hybrid content, one free bot, single paid tier in MVP). Unresolved: ADR 0002 to 0008 (taxonomy additions, Friday deals, PostgreSQL, role separation, Python and SQLite, claim-evidence junction, AI provider guard), D-5 publish time, D-11 public cadence.

## 3. Architecture implemented

Twelve layers per the brief, in `telegram-bot/aihbot/`. See [01](01-telegram-bot-architecture.md). Services are Telegram-independent and reusable by a later admin interface.

## 4. Technology decisions

All are Proposed in ADRs 0009 to 0012 and none is claimed as approved.

- Python standard library and the same SQLite file as Phase 3 (TA-2), because ADR 0004 and 0006 are unanswered. No second database.
- Long polling instead of webhooks (TA-4, ADR 0012).
- Publication rule for tools (TA-1, ADR 0009).
- Three content tables for workflows, resources and previews (TA-3, ADR 0009), empty.
- Premium access abstraction with a no-entitlement default (ADR 0010).
- User data minimisation and salted-hash analytics (ADR 0011).
- Plain text messages, in-memory navigation state, private chats only, plain text treated as search (documented in 02 and 08).

## 5. Commands implemented

/start, /help, /search, /categories, /workflows, /free, /premium, /membership, /account, /support, /terms. All 11 respond and are registered from one table. No others are registered. See [02](02-command-and-navigation-spec.md).

## 6. Navigation flows

Home with 8 entries; Discover (featured, recently verified, free, free plan, open source, recommended, popular categories, by use case); Categories with pricing filters; Workflows; Free resources; Premium preview; Membership; Account with preferences and delete; Help and Support. Back, Home, pagination, invalid and expired callback handling. A test walks every reachable screen.

## 7. User features

Onboarding without a questionnaire, search by typing, category preferences and pricing preference, recommendations from preferences, data deletion, support and policy text.

## 8. Research Engine integration

The bot imports the engine package and opens the same SQLite file. It reads `tool` and `claim` only. A tool is public only under the rule in [04](04-tool-discovery-and-search.md): approved, not illustrative, verified status, and VERIFIED unexpired description and pricing claims. Facts shown are claim statements in VERIFIED state. A static test forbids bot code from writing content tables. Drafts, evidence and research notes are never read.

## 9. Content access rules

PUBLIC and PREMIUM. Premium steps are withheld inside `ContentService.get_workflow` unless the entitlement provider says yes. Phase 4 provider says no for everyone. A development-only fixture exists and is refused in production. Details in [06](06-content-access-control.md).

## 10. Security results

Tested: forged and malformed callbacks (rejected by a strict grammar), callbacks from another chat, hand-made premium callbacks, invalid user ids, SQL injection strings in search (tables intact), oversized and control-character input, non-text and non-private updates, token redaction in errors, logs and repr, configuration refusal of the dev fixture in production, repository scan for token-shaped strings and `.env` files. No finding open. Not tested: real Telegram behaviour, denial of service at scale, dependency risks (there are no dependencies).

## 11. Automated test results

Bot: 88 tests, OK. Engine: 84 run, OK, 13 skipped as before. Command: `cd telegram-bot && python3 -m unittest discover -s tests`. Table of coverage in [11](11-testing-and-validation.md).

## 12. Manual integration test results

Date: 2026-12-01 (EET). Bot: @M4vxIT_Bot (development bot, fixture database, AIH_ENV=development, token passed by environment only). One tester (the owner), one private chat. Evidence: owner's confirmation relayed in chat plus the bot's own analytics rows (no message text stored). Results are limited to what was observed.

| Item | Result | Note |
|---|---|---|
| Bot starts, getMe, long polling | PASS | Started against real Telegram, replied to the owner |
| /start and onboarding | PASS | bot_started, onboarding_completed recorded |
| Categories / category page | PASS | category_opened recorded |
| Tool page from category/search | PASS | tool_viewed recorded (Fixture Coder) |
| Search | PASS | search_performed, 1 result per query |
| Support screen | PASS | support_opened recorded; /help separately NOT VERIFIED |
| Back / Home | PASS (owner report) | Owner used them; no analytics event exists to confirm |
| Delete my data, then /start again | NOT VERIFIED (partial evidence) | Owner interaction reported; bot_started recorded afterwards, but deletion was not checked before re-start. No second onboarding_completed row seen. |
| Discover, premium workflow, Account preferences | NOT VERIFIED | Not seen in the analytics or reported |
| Stale button after restart | NOT VERIFIED | Not performed |

Observed: the fixture catalog has few fake tools, which confused the owner. They are test-only and must not be used with a production bot. No error was seen in the runtime log during this limited session. This does not establish that every checklist item passed. The development process was stopped after testing.

## 13. Known limitations

- Tested against real Telegram only partially (section 12). Request shapes follow the official Bot API pages listed in [08](08-message-design-and-ux.md); editMessageText and answerCallbackQuery details were not re-read this phase.
- Empty catalog. Featured needs an editor flag that nobody has set. "Popular categories" means most publishable tools, not most visited.
- Search is simple word scoring over names, aliases, tags, descriptions and features. Not tuned on real content.
- Every screen reloads all eligible tools. Fine for hundreds of tools, not thousands.
- Single process: rate limiter and navigation state are in memory and reset on restart.
- Subcategory filtering and webhooks not implemented.
- Plain text only, so no bold or inline formatting.
- The three new content tables have no tooling to fill them.

## 14. Deferred decisions (owner)

1. ADR 0004 PostgreSQL versus ADR 0006 Python and SQLite. Everything here follows 0006 provisionally.
2. How a tool becomes APPROVED. The Phase 3 CLI cannot set `editorial_status`. Phase 2 describes the editorial workflow but no tool implements it. Without it the bot stays empty. Options: add an approve step to the operator CLI (small), or build it with the admin interface (later phase).
3. ADR 0002 (Design and Education categories). The bot lists all 11 categories because the engine and Phase 2 doc 04 do.
4. Whether `featured` should be an editor flag (assumed) or something else.
5. Support contact, billing support destination, terms and privacy publication, analytics retention.
6. Hosting for the bot and webhook versus polling.
7. Whether to show the $4.99 hypothesis in the membership text. Currently hidden.
8. Whether workflow, resource and preview tables should live in this file or move with the PostgreSQL decision.

## 15. Acceptance criteria results

23 of 23 mandatory PASS (limits stated), advisory items NOT VERIFIED or NOT IMPLEMENTED. Table in [13](13-phase-4-acceptance-criteria.md).

## 16. Deployment instructions

[12](12-deployment-and-operations.md). Short form: set `AIH_BOT_TOKEN` in the environment, `python3 -m aihbot check`, `python3 -m aihbot run`. Use a development bot first.

## 17. Phase 5 readiness

Ready: `EntitlementProvider` interface, access enforced centrally, user table keyed by Telegram id, no payment code to remove. Needs from the owner first: payment mechanism confirmation (Phase 1 names Telegram Stars, final pricing not set), refund and cancellation policy, premium channel design, ADR 0004 outcome for durable storage of payments.

## 18. Recommended next steps

1. Owner answers ADR 0002 to 0012 and the open decisions above.
2. Create a development bot and run the manual checklist, then record results here.
3. Decide and build the approval step so at least a few tools can be human-verified and approved.
4. Human-verify claims for a first small set of tools (Phase 3 CLI `verify`), then re-run `python3 -m aihbot check`.
5. Only then authorize Phase 5.
