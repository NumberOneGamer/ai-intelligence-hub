# 02 - Command and Navigation Specification

Status: Phase 4 | Code: `handlers.py`, `screens.py`, `callbacks.py`, `ui.py`

## 1. Commands (all implemented, all registered with setMyCommands)

| Command | Reply |
| --- | --- |
| /start | Welcome, free versus premium, buttons: Start exploring, Discover tools, Search |
| /help | Command list and the tip to type a search |
| /search `<text>` | Results for the text. Without text, asks what to look for |
| /categories | The 11 Phase 2 categories with counts of publishable tools |
| /workflows | Paginated workflow list |
| /free | Free resources menu |
| /premium | Premium previews |
| /membership | Membership information, no price, no purchase |
| /account | Stored data, preferences, delete button |
| /support | Support contact (configurable), how to report errors, billing placeholder |
| /terms | Plain summary of how the service works and what is stored. Not a legal document |

Plain text (not a command) is treated as a search. Unknown commands get a short message and the help list. A command addressed to another bot (`/help@otherbot`) is ignored. Only registered commands exist: `bot_commands()` is built from the same table the router uses.

## 2. Main menu

Discover Tools, Browse Categories, Practical Workflows, Free Resources, Premium Preview, Membership, Account, Help and Support (brief section 7). Inline keyboards, two buttons per row at most.

## 3. Callback grammar

`callback_data` is at most 64 bytes (Bot API limit). Format `verb:arg:arg`, validated by `callbacks.parse` before anything else runs.

| Verb | Arguments | Meaning |
| --- | --- | --- |
| h | none | Home |
| x | none | No-op (page indicator) |
| m | menu name | Open a menu screen |
| d | kind, page | Discovery list: featured, recent, free, freemium, oss, recommended, popular, usecase |
| u | use-case tag, page | Tools for a use case |
| c | category, pricing filter, page | Category list. Filters: all, free, freemium, trial, oss |
| t | tool slug | Tool detail |
| wl | category or all, page | Workflow list |
| w | workflow slug | Workflow detail |
| r | resource kind or all, page | Free resource list |
| pl, pv | page, preview id | Premium preview list and item |
| s | page | Next page of the user's last search |
| a | action, argument | Account actions: cats, price, tc, sp, del, delok, main |

Tools and workflows are addressed by slug, never by an internal database id.

## 4. Navigation rules

- Every screen has Home. Detail screens have Back, which goes to the list the user came from (`NavState.back`).
- Lists show 5 items per page with Prev, page indicator and Next. A page number outside the range is clamped.
- Useful content is at most three taps from Home: Home, Discover or Categories, tool.
- Invalid callback: "That button is no longer valid" plus Home. Expired search: "This search has expired". Missing item: "not available any more" plus Back.
- Repeating a tap is safe: lists are read only, preference toggles are idempotent in effect, delete asks for confirmation.
- Callbacks are answered immediately (answerCallbackQuery) so the client spinner stops. The message is edited in place. If editing fails because the message is gone, a new message is sent. "message is not modified" is ignored.

## 5. Input limits

Private chats only. Text only. Messages over 500 characters are refused. Search text is normalised and cut to 80 characters and 8 words ([04](04-tool-discovery-and-search.md)).
