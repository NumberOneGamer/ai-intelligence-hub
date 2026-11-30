# 08 - Message Design and UX

Status: Phase 4 | Code: `ui.py`, `screens.py`, `policies.py`

## Rules applied

- English, short sentences, consistent terms: "tool", "workflow", "verified", "preview".
- Plain text only, no parse_mode. Content text cannot break formatting, and truncation cannot cut a tag. Structure comes from line breaks, numbered lists and short labels.
- No hype words, no urgency, no scarcity, no superlatives without evidence, no promotion inside tool facts.
- Few emojis: none in the current build.
- Every reply offers a next step: Back, Home, or a pagination row. Empty states explain why and what to try.
- Mobile: at most two buttons per row (three for short filter labels), button labels cut at 60 characters, lists of 5 items.

## Telegram limits (official Bot API pages, fetched 2026-11-30)

| Limit | Value | Source |
| --- | --- | --- |
| sendMessage text | 1-4096 characters after entities parsing | https://core.telegram.org/bots/api/methods/sendmessage |
| callback_data | 1-64 bytes | https://core.telegram.org/bots/api/types/inlinekeyboardbutton |
| setMyCommands | at most 100 commands | https://core.telegram.org/bots/api/methods/setmycommands |
| getUpdates | limit 1-100, timeout seconds for long polling, allowed_updates | https://core.telegram.org/bots/api/methods/getupdates |
| flood control | error carries `retry_after` seconds | https://core.telegram.org/bots/api/types/responseparameters |
| broadcast | by default up to 30 messages per second | https://core.telegram.org/bots/api/ |

Handling: `fit()` shortens to 4000 characters with a visible note. Lists are paginated so normal screens stay far under the limit. A test walks every reachable screen and checks text length and every button's callback length and grammar.

Not re-read from the official docs in this phase, used from the API description in the brief and common practice: behaviour of editMessageText and answerCallbackQuery error texts (for example "message is not modified"). They are covered by mocked tests only.

## Key texts

The welcome, membership, support, terms and privacy texts are in `policies.py`. Membership text shows no price and says paid membership cannot be bought yet. Phase 1 lists $4.99 per month as a hypothesis that is not a final Telegram Stars price, so the bot does not repeat it.
