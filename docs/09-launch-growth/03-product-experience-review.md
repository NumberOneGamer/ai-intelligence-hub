# 03 Product experience review

Method: code and text review of `telegram-bot/aihbot/screens.py`, `policies.py`, `handlers.py`, plus the 159 mocked tests (re-run, OK). **No real user ran the bot against real Telegram.** Test class for everything below: MOCKED or MANUAL REVIEW, never Live.

## Free user journey

| Step | Result | Notes |
| --- | --- | --- |
| 1 Discover public channel | NOT TESTED | Channel `@ai_intelligence_hub` exists; no posts, description not confirmed set |
| 2 Open bot | NOT TESTED live | Bot `@AI_lntelligence_Bot` (capital I then lowercase L in "lntelligence", verified in repo doc 17). Confusable with "Intelligence". See finding F-1 |
| 3 /start | Reviewed, mocked test passes | Shows brand, tagline, about text, free versus premium text, buttons Start exploring, Discover tools, Search |
| 4 Understands offer | Reviewed | Honest: says unchecked facts are not shown as facts |
| 5 Tools and workflows | Reviewed | **Empty library**: with 0 verified claims the bot shows an empty-library message. This is correct behaviour and the biggest product gap |
| 6 Free content | Reviewed | Free resources menu exists; resources list says none published yet |
| 7 Premium value | Reviewed | Premium preview list empty until previews are published |
| 8 Support and terms | Reviewed | `/terms` shows draft text; `/support` shows "not configured yet" and a bracket placeholder |

## Premium user journey

| Step | Result |
| --- | --- |
| 1 to 3 Discover offer, price, initiate purchase | **Not implemented in the bot.** `/membership` says paid membership cannot be bought yet and lists no price |
| 4 to 7 Pay, validate, activate, provision | Offline services only, MOCKED. Not wired. L-01 open |
| 8 Confirmation | Message templates exist offline; never sent |
| 9 Status | `/account` says "Free Explorer (no paid membership exists yet)" |
| 10 Support | `/paysupport` text exists; contact unset |
| 11 to 12 Expiry, renewal, refund | Offline logic with mocks; expiry worker not deployed |

No mocked step is presented here as a working purchase. **The real purchase journey is NOT VERIFIED and currently cannot run.**

## Findings

| ID | Finding | Severity | Recommended fix | Changed in Phase 9? |
| --- | --- | --- | --- | --- |
| F-1 | Bot username uses a lowercase L in place of the first I. Easy to mistype or spoof. Public copy must link, not spell it | Medium | Owner decision: ask BotFather about a clearer username before the first public post. Links and the t.me address are safe | No (external action) |
| F-2 | `/support` shows `Billing support: [placeholder...]` text and "not configured yet" | High for launch | Set `AIH_SUPPORT_CONTACT`, replace placeholder with real billing support line once billing exists | No (needs owner contact, and code change is better done with billing wiring) |
| F-3 | `/start` has no source payload, so acquisition source cannot be measured | High for growth | Accept `/start <source>` with a fixed allow-list of labels (for example `tg_pub`, `x`, `reddit`) stored as a coarse event property | No. Small and safe, but it changes event specs; deferred to owner OK to avoid unreviewed changes |
| F-4 | `/account` shows the user's own Telegram ID and plan, which is correct and private to that chat | Info | none | n/a |
| F-5 | `/membership` shows no price and no duration. Correct until OD-02 is confirmed | Info | Show price and 30-day duration once confirmed and billing is live | n/a |
| F-6 | Empty states are honest but give no next step beyond menus | Low | Add "follow the public channel" once it has posts | No |
| F-7 | Language consistency | OK in reviewed screens (English, plain, no hype) | none | n/a |
| F-8 | Mobile readability | Messages pass through `fit()` (length cap) and use short buttons. Not checked on a real phone | NOT VERIFIED | n/a |

**Code changes made in Phase 9: none.** Reason: the only findings that matter before launch need owner input (support contact, username, price) or depend on billing wiring, which is blocked.

## Required test plan for Stage A (owner and authorized testers, no payments)

1. Run the bot with a separate development token against a copy of the database.
2. Walk `/start`, `/help`, `/search`, `/categories`, `/workflows`, `/free`, `/premium`, `/membership`, `/account`, `/support`, `/terms`, `/paysupport` and record screenshots.
3. Load staging content (clearly labelled test records, never VERIFIED) and check list, detail and pagination on a real phone.
4. Delete-my-data and re-start.
Record results in a new file under docs/09-launch-growth/ when run.
