# 10 Telegram bot command reference

Source: `telegram-bot/aihbot/handlers.py` (command table at lines 16 to 18 and dispatch at lines 100 to 103), `callbacks.py`, `app.py`. Verified by reading the code and by the 159 passing mocked tests. NOT run against real Telegram in Phase 10.

All 12 commands are available to every user (no per-command permission). Free versus Premium separation applies to content, not commands. The bot has **no admin commands**. Unknown commands and malformed input get a generic error reply (`error handling`, Phase 4 doc 09).

| Command | Purpose | Arguments | Notes |
| --- | --- | --- | --- |
| `/start` | welcome and main menu, creates the minimal user record | none | onboarding, preference setup |
| `/help` | how to use the bot | none | |
| `/search` | search AI tools | query text; empty prompts with an example | only tools meeting the eligibility rule are searchable: approved, not illustrative, verified status, VERIFIED unexpired description and pricing claims. Today the library is empty. |
| `/categories` | browse categories | none | 11 primary categories (9 Phase 1 plus design and education, ADR 0002) |
| `/workflows` | practical workflows | none | |
| `/free` | free resources | none | |
| `/premium` | Premium previews | none | previews only; no checkout |
| `/membership` | membership information | none | no purchase flow exists |
| `/account` | preferences and data | none | includes delete flow (`del`, `delok` callbacks) |
| `/support` | support screen | none | shows `AIH_SUPPORT_CONTACT` if set (unset today) |
| `/terms` | how the service works | none | draft text, no legal review |
| `/paysupport` | payment help | none | guidance only; asks for no credentials |

## Callbacks

`callback_data` is parsed by a strict grammar (`callbacks.py`); anything not matching is invalid. Verbs: `h x m d u c t wl w r pl pv s a cats price del delok main tc sp`. They cover menu navigation, discovery pages, category and tag lists, tool and workflow detail, resources, premium list/preview, search paging, and account actions. Stale or forged data is rejected without touching the database.

## Update handlers

Handled: messages with commands and callback queries. **Not handled:** `pre_checkout_query`, `successful_payment`, join requests. `app.run` sets the offset before handling each update (L-01).

## Error cases

Telegram API errors are caught per update; repeated failures back off; `sendMessage` is not blindly retried (P8-F02). A cleanly stopped bot logs "shutdown requested, stopped cleanly".
